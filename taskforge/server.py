from __future__ import annotations

import json
import mimetypes
import os
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .config import APP_ROOT, get_settings, runtime_status
from .pipeline import SetupError, start_run
from .store import RunStore


SETTINGS = get_settings()
STORE = RunStore(SETTINGS.data_dir)
STATIC = APP_ROOT / "taskforge" / "static"


class Handler(BaseHTTPRequestHandler):
    server_version = "TaskForge/0.1"

    def log_message(self, format: str, *args: object) -> None:
        print("[taskforge] " + (format % args))

    def _json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        data = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript",):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = unquote(parsed.path)
        if route == "/api/status":
            self._json(200, runtime_status())
            return
        if route == "/api/runs":
            self._json(200, {"runs": STORE.list()})
            return
        if route.startswith("/api/runs/"):
            parts = route.strip("/").split("/")
            if len(parts) == 4 and parts[3] == "download":
                self._download(parts[2])
                return
            if len(parts) == 3:
                try:
                    job = STORE.load(parts[2])
                except ValueError:
                    job = None
                if job is None:
                    self._json(404, {"error": "Run not found."})
                else:
                    self._json(200, job)
                return
        static_files = {
            "/": STATIC / "index.html",
            "/index.html": STATIC / "index.html",
            "/app.js": STATIC / "app.js",
            "/styles.css": STATIC / "styles.css",
        }
        if route in static_files:
            self._file(static_files[route])
            return
        self.send_error(404)

    def _download(self, run_id: str) -> None:
        try:
            job = STORE.load(run_id)
            run_dir = STORE.run_dir(run_id)
        except ValueError:
            job = None
            run_dir = Path(".")
        if not job or not job.get("output_dir"):
            self._json(404, {"error": "Generated task packages are not available for this run."})
            return
        task_root = Path(job["output_dir"]).resolve()
        if not task_root.is_relative_to(run_dir.resolve()):
            self._json(400, {"error": "Run output path is invalid."})
            return
        archive_path = run_dir / "taskforge-packages.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(task_root.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(task_root.parent))
            safe_job = dict(job)
            safe_job["output_dir"] = "tasks"
            safe_tasks = []
            for task in job.get("tasks", []):
                safe_task = dict(task)
                safe_task["path"] = "tasks/" + str(safe_task.get("slug", ""))
                safe_tasks.append(safe_task)
            safe_job["tasks"] = safe_tasks
            archive.writestr("evidence/run.json", json.dumps(safe_job, indent=2, ensure_ascii=False))
            archive.writestr("evidence/pipeline.log", "\n".join(job.get("logs", [])) + "\n")
            harbor_root = run_dir / "harbor"
            if harbor_root.is_dir():
                for path in sorted(harbor_root.rglob("*")):
                    if path.is_file():
                        archive.write(path, Path("evidence/harbor") / path.relative_to(harbor_root))
            local_validation_root = run_dir / "local-validation"
            if local_validation_root.is_dir():
                for path in sorted(local_validation_root.rglob("*")):
                    if path.is_file():
                        archive.write(path, Path("evidence/local-validation") / path.relative_to(local_validation_root))
            docker_preflight_root = run_dir / "local-docker-preflight"
            if docker_preflight_root.is_dir():
                for path in sorted(docker_preflight_root.rglob("*")):
                    if path.is_file() and not path.name.startswith("attempt-"):
                        archive.write(path, Path("evidence/docker-preflight") / path.relative_to(docker_preflight_root))
            validation_summary = run_dir / "validation-evidence.md"
            if validation_summary.is_file():
                archive.write(validation_summary, "evidence/validation-evidence.md")
        data = archive_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", 'attachment; filename="taskforge-' + run_id[:8] + '.zip"')
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/runs":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 16_384:
                self._json(400, {"error": "Request body must be between 1 byte and 16 KB."})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            commit = str(payload.get("commit", "")).strip()
            job = start_run(STORE, commit)
            self._json(202, job)
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError) as exc:
            self._json(400, {"error": "Invalid JSON request: " + str(exc)})
        except SetupError as exc:
            self._json(409, {"error": str(exc), "status": runtime_status()})
        except ValueError as exc:
            self._json(400, {"error": str(exc)})


def main() -> None:
    settings = get_settings()
    server = ThreadingHTTPServer((settings.host, settings.port), Handler)
    server.daemon_threads = True
    print("TaskForge is available at http://" + settings.host + ":" + str(settings.port))
    print("Model credentials are read from the local .env file and are never sent to the browser.")
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        print("\nStopping TaskForge.")
    finally:
        server.server_close()

