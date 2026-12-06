from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
import venv
from pathlib import Path
from typing import Callable

from .config import DEFAULT_REPOSITORY


class RepositoryError(RuntimeError):
    pass


def _run(
    command: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 600,
    on_output: Callable[[str], None] | None = None,
) -> str:
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RepositoryError("Command could not complete: " + " ".join(command[:3]) + " — " + str(exc)) from exc
    output = completed.stdout or ""
    if on_output:
        for line in output.splitlines():
            on_output(line)
    if completed.returncode != 0:
        tail = "\n".join(output.splitlines()[-50:])
        raise RepositoryError("Command failed (" + str(completed.returncode) + "): " + " ".join(command[:4]) + "\n" + tail)
    return output


def clone_at_commit(commit: str, destination: Path, log: Callable[[str], None]) -> Path:
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise RepositoryError("Starting commit must be a full 40-character Git SHA.")
    if destination.exists():
        raise RepositoryError("Run workspace already exists; refusing to overwrite it.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    log("Cloning the allowed starter repository…")
    clone_error = ""
    cache = _find_verified_cache(destination, commit)
    if cache is not None:
        try:
            log("Seeding an isolated checkout from a verified local clone; latest upstream is still fetched from GitHub.")
            _run(["git", "clone", "--no-checkout", "--local", str(cache), str(destination)], timeout=120, on_output=log)
            _run(["git", "remote", "set-url", "origin", DEFAULT_REPOSITORY], cwd=destination, timeout=30)
        except RepositoryError as exc:
            clone_error = str(exc)
            if destination.exists():
                shutil.rmtree(destination)
            log("Local clone cache was unavailable; using the public repository directly.")
    for attempt in range(1, 4):
        if destination.exists():
            break
        try:
            _run(["git", "clone", "--no-checkout", DEFAULT_REPOSITORY, str(destination)], timeout=120, on_output=log)
            clone_error = ""
            break
        except RepositoryError as exc:
            clone_error = str(exc)
            if destination.exists():
                shutil.rmtree(destination)
            if attempt == 3:
                raise RepositoryError("Could not clone the approved starter repository after three attempts. " + clone_error) from exc
            log("GitHub connection interrupted; retrying the clean clone (" + str(attempt + 1) + "/3)…")
            time.sleep(attempt * 2)
    _run(["git", "checkout", "--detach", commit], cwd=destination, timeout=120, on_output=log)
    actual = _run(["git", "rev-parse", "HEAD"], cwd=destination).strip()
    if actual.lower() != commit.lower():
        raise RepositoryError("Git checked out a different commit than requested.")
    status = _run(["git", "status", "--porcelain"], cwd=destination).strip()
    if status:
        raise RepositoryError("Starting repository is not clean after checkout.")
    return destination


def _find_verified_cache(destination: Path, commit: str) -> Path | None:
    runs_root = destination.parent.parent
    candidates = sorted(runs_root.glob("*/source"), key=lambda item: item.stat().st_mtime, reverse=True)
    for candidate in candidates:
        try:
            if candidate.resolve() == destination.resolve() or not (candidate / ".git").exists():
                continue
            origin = _run(["git", "remote", "get-url", "origin"], cwd=candidate, timeout=15).strip().rstrip("/")
            if origin.removesuffix(".git") != DEFAULT_REPOSITORY.removesuffix(".git"):
                continue
            present = subprocess.run(
                ["git", "cat-file", "-e", commit + "^{commit}"],
                cwd=candidate,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                check=False,
            )
            if present.returncode != 0:
                continue
            if _run(["git", "status", "--porcelain"], cwd=candidate, timeout=15).strip():
                continue
            return candidate
        except (RepositoryError, OSError, subprocess.TimeoutExpired):
            continue
    return None


def baseline_tests(repo: Path, run_root: Path, log: Callable[[str], None]) -> Path:
    env_dir = run_root / "baseline-venv"
    log("Preparing an isolated Python environment for the baseline suite…")
    venv.EnvBuilder(with_pip=True, clear=False).create(env_dir)
    python = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    _run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "pytest"], timeout=600, on_output=log)
    _run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "-e", str(repo)], timeout=600, on_output=log)
    log("Running the original test suite at the selected commit…")
    _run([str(python), "-m", "pytest", "-q", "--disable-warnings"], cwd=repo, timeout=900, on_output=log)
    if _run(["git", "status", "--porcelain"], cwd=repo).strip():
        raise RepositoryError("Baseline test run modified tracked or untracked repository files.")
    return env_dir


def repo_context(repo: Path, *, compact: bool = False) -> str:
    files = _run(["git", "ls-files"], cwd=repo).splitlines()
    source = [path for path in files if path.startswith("src/click/") and path.endswith(".py")]
    tests = [path for path in files if path.startswith("tests/") and path.endswith(".py")]
    if compact:
        source = [path for path in source if (repo / path).stat().st_size <= 23_000]
    history = _run(["git", "log", "-8", "--oneline"], cwd=repo)
    sections = [
        "Repository: pallets/click, Python CLI toolkit.",
        "The repository is checked out at the requested immutable commit and its baseline pytest suite passed.",
        "Recent history:\n" + history[:1000 if compact else 2500],
        "Python source files:\n" + "\n".join(source[:80 if compact else 180]),
        "Existing test files:\n" + "\n".join(tests[:100 if compact else 180]),
    ]
    if compact:
        sections.append("Repository source and test listings above are authoritative; focus plans on small, independently testable source areas.")
        excerpts = ["src/click/formatting.py", "src/click/exceptions.py", "src/click/parser.py", "src/click/utils.py", "src/click/decorators.py", "src/click/_textwrap.py"]
        for path in excerpts:
            candidate = repo / path
            try:
                sections.append(path + " opening excerpt:\n" + candidate.read_text(encoding="utf-8", errors="replace")[:700])
            except OSError:
                continue
        return "\n\n".join(sections)[:13500]
    for path in ["README.md", "pyproject.toml"]:
        candidate = repo / path
        if candidate.is_file():
            sections.append(path + " excerpt:\n" + candidate.read_text(encoding="utf-8", errors="replace")[:7000])
    for path in source[:10]:
        candidate = repo / path
        try:
            sections.append(path + " excerpt:\n" + candidate.read_text(encoding="utf-8", errors="replace")[:5000])
        except OSError:
            continue
    for path in tests[:14]:
        candidate = repo / path
        try:
            sections.append(path + " test names and context:\n" + candidate.read_text(encoding="utf-8", errors="replace")[:2200])
        except OSError:
            continue
    context = "\n\n".join(sections)
    return context[:76000]


def fetch_upstream(repo: Path) -> tuple[str, str]:
    remote_head = subprocess.run(
        ["git", "symbolic-ref", "refs/remotes/origin/HEAD", "--short"],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    candidates = []
    if remote_head.returncode == 0:
        candidates.append(remote_head.stdout.strip().split("/", 1)[-1])
    candidates.extend(["main", "master"])
    for branch in dict.fromkeys(candidate for candidate in candidates if candidate):
        fetched = subprocess.run(
            ["git", "fetch", "--no-tags", "origin", branch],
            cwd=repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=600,
            check=False,
        )
        if fetched.returncode == 0:
            commit = _run(["git", "rev-parse", "FETCH_HEAD"], cwd=repo).strip()
            return commit, "FETCH_HEAD"
    raise RepositoryError("Could not fetch the starter repository's latest upstream branch for novelty screening.")


def upstream_overview(repo: Path, base_commit: str, upstream_ref: str) -> str:
    changed = _run(["git", "log", "--oneline", "-25", base_commit + ".." + upstream_ref, "--", "src/click"], cwd=repo)
    stat = _run(["git", "diff", "--stat", base_commit, upstream_ref, "--", "src/click"], cwd=repo)
    upstream_sha = _run(["git", "rev-parse", upstream_ref], cwd=repo).strip()
    return "Latest upstream commit: " + upstream_sha + "\nChanges after the task base, limited to Click source:\n" + (changed or "No later commits in this range.")[:5500] + "\nDiff summary:\n" + (stat or "No source diff.")[:3500]


def files_at_ref(
    repo: Path,
    ref: str,
    paths: list[str],
    *,
    include_latest: bool = True,
    max_chars: int | None = 9500,
) -> str:
    sections: list[str] = []
    for path in paths:
        if not path.startswith("src/click/") or ".." in Path(path).parts:
            raise RepositoryError("Model selected a source path outside Click's source tree.")
        revisions = [("pinned base", "HEAD")]
        if include_latest:
            revisions.append(("latest upstream", ref))
        for label, revision in revisions:
            result = subprocess.run(
                ["git", "show", revision + ":" + path],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            if result.returncode == 0:
                source = result.stdout if max_chars is None else result.stdout[:max_chars]
                sections.append(label + " " + path + ":\n" + source)
            else:
                sections.append(label + " " + path + ": not present")
    return "\n\n".join(sections)

