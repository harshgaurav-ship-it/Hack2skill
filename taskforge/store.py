from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


class RunStore:
    def __init__(self, data_dir: Path) -> None:
        self.root = data_dir / "runs"
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()

    def run_dir(self, run_id: str) -> Path:
        if not run_id or any(character not in "0123456789abcdef-" for character in run_id.lower()):
            raise ValueError("Invalid run identifier.")
        return self.root / run_id

    def create(self, commit: str) -> dict[str, Any]:
        run_id = str(uuid4())
        directory = self.run_dir(run_id)
        directory.mkdir(parents=True, exist_ok=False)
        job = {
            "id": run_id,
            "status": "queued",
            "phase": "Queued",
            "progress": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "base_commit": commit,
            "repository": "pallets/click",
            "tasks": [],
            "logs": [],
            "error": None,
        }
        self.save(job)
        return job

    def save(self, job: dict[str, Any]) -> None:
        with self.lock:
            path = self.run_dir(str(job["id"])) / "run.json"
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(job, indent=2), encoding="utf-8")
            temporary.replace(path)

    def load(self, run_id: str) -> dict[str, Any] | None:
        try:
            return json.loads((self.run_dir(run_id) / "run.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None

    def update(self, run_id: str, **changes: Any) -> dict[str, Any]:
        with self.lock:
            job = self.load(run_id)
            if job is None:
                raise ValueError("Run was not found.")
            job.update(changes)
            self.save(job)
            return job

    def log(self, run_id: str, message: str) -> None:
        with self.lock:
            job = self.load(run_id)
            if job is None:
                return
            job.setdefault("logs", []).append(message)
            job["logs"] = job["logs"][-240:]
            self.save(job)

    def list(self, limit: int = 20) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for path in self.root.glob("*/run.json"):
            try:
                results.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        results.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return results[:limit]

