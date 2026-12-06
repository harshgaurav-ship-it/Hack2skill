from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Callable


class HarborError(RuntimeError):
    pass


def _run_agent(task_dir: Path, agent: str, output_dir: Path, log: Callable[[str], None]) -> float:
    output_dir.mkdir(parents=True, exist_ok=True)
    command = [
        "harbor",
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(output_dir),
        "--no-delete",
        "-y",
    ]
    try:
        completed = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=1800,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise HarborError(agent + " validation exceeded 30 minutes.") from exc
    except OSError as exc:
        raise HarborError("Harbor could not start: " + str(exc)) from exc
    output = completed.stdout or ""
    for line in output.splitlines()[-80:]:
        log(line)
    if completed.returncode != 0:
        raise HarborError(agent + " run failed with exit code " + str(completed.returncode) + ". " + output[-2400:])
    values = re.findall(r"Mean\s*:\s*([0-9]+(?:\.[0-9]+)?)", output, flags=re.IGNORECASE)
    if values:
        return float(values[-1])
    values = re.findall(r"reward\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", output, flags=re.IGNORECASE)
    if values:
        return float(values[-1])
    raise HarborError(agent + " run completed, but Harbor did not print a parseable reward.")


def validate_task(task_dir: Path, output_root: Path, log: Callable[[str], None]) -> dict[str, float | bool]:
    if not shutil.which("docker"):
        raise HarborError("Docker CLI is missing. Install and start Docker Desktop before Harbor validation.")
    if not shutil.which("harbor"):
        raise HarborError("Harbor CLI is missing. Install harbor==0.25.x before validation.")
    try:
        version = subprocess.run(["harbor", "--version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HarborError("Could not read the Harbor CLI version: " + str(exc)) from exc
    version_text = (version.stdout or "").strip()
    if not re.search(r"\b0\.25\.", version_text):
        raise HarborError("This project is pinned to Harbor 0.25.x. Detected: " + (version_text or "unknown version"))
    docker = subprocess.run(["docker", "info"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
    if docker.returncode != 0:
        raise HarborError("Docker is installed but its engine is not running.")

    output_root.mkdir(parents=True, exist_ok=True)
    log("Harbor version: " + version_text)
    log("Running the no-op check; expected reward 0.0…")
    nop = _run_agent(task_dir, "nop", output_root / "nop", log)
    log("No-op reward: " + f"{nop:.3f}")
    log("Running the reference solution; expected reward 1.0…")
    oracle = _run_agent(task_dir, "oracle", output_root / "oracle", log)
    log("Oracle reward: " + f"{oracle:.3f}")
    return {"nop_reward": nop, "oracle_reward": oracle, "passed": abs(nop) < 1e-9 and abs(oracle - 1.0) < 1e-9}

