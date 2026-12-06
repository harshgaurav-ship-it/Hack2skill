from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPOSITORY = "https://github.com/pallets/click.git"
# Click 8.5.1 resolves to this full commit SHA. Tasks record the commit, not the tag.
DEFAULT_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def _load_dotenv() -> None:
    env_file = APP_ROOT / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip().strip("\"'")
        if name and name not in os.environ:
            os.environ[name] = value


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    model_api_base: str
    model_api_key: str
    model_name: str
    data_dir: Path

    @property
    def model_ready(self) -> bool:
        local_endpoint = self.model_api_base.startswith(("http://127.0.0.1", "http://localhost"))
        return bool(self.model_api_base and self.model_name and (self.model_api_key or local_endpoint))


def get_settings() -> Settings:
    _load_dotenv()
    return Settings(
        host=os.getenv("TASKFORGE_HOST", "127.0.0.1"),
        port=int(os.getenv("TASKFORGE_PORT", "8765")),
        model_api_base=os.getenv("TASKFORGE_MODEL_API_BASE", "https://api.openai.com/v1").rstrip("/"),
        model_api_key=os.getenv("TASKFORGE_MODEL_API_KEY", ""),
        model_name=os.getenv("TASKFORGE_MODEL_NAME", ""),
        data_dir=Path(os.getenv("TASKFORGE_DATA_DIR", str(APP_ROOT / "data"))).expanduser().resolve(),
    )


def runtime_status() -> dict[str, object]:
    settings = get_settings()
    git_path = shutil.which("git")
    docker_path = shutil.which("docker")
    if not docker_path and os.name == "nt":
        docker_candidates = [
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Programs"
            / "DockerDesktop"
            / "resources"
            / "bin"
            / "docker.exe",
            Path("C:/Program Files/Docker/Docker/resources/bin/docker.exe"),
        ]
        docker_path = next((str(path) for path in docker_candidates if path.is_file()), None)
    harbor_path = shutil.which("harbor")
    docker_ready = False
    if docker_path:
        try:
            docker = subprocess.run(
                [docker_path, "info"], text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4
            )
            docker_ready = docker.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            docker_ready = False
    harbor_version = ""
    if harbor_path:
        try:
            version = subprocess.run(
                [harbor_path, "--version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=4
            )
            if version.returncode == 0:
                harbor_version = (version.stdout or "").strip()
        except (OSError, subprocess.TimeoutExpired):
            harbor_version = ""
    harbor_ready = bool(re.search(r"\b0\.25\.", harbor_version))
    return {
        "model_ready": settings.model_ready,
        "model_name": settings.model_name or None,
        "git_ready": bool(git_path),
        "docker_ready": docker_ready,
        "harbor_ready": harbor_ready,
        "harbor_version": harbor_version or None,
        "generation_ready": settings.model_ready and bool(git_path),
        "validation_ready": settings.model_ready and bool(git_path) and docker_ready and harbor_ready,
        "repository": DEFAULT_REPOSITORY,
        "default_commit": DEFAULT_COMMIT,
    }

