from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


class ArtifactError(RuntimeError):
    pass


VERIFY_PY = '''from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


REPO = Path("/workspace/repo")
TEST_ROOT = Path("/tests")
LOG_ROOT = Path("/logs/verifier")
LOG_ROOT.mkdir(parents=True, exist_ok=True)
env = os.environ.copy()
env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")


def load_targets(name: str) -> list[str]:
    values = json.loads((TEST_ROOT / name).read_text(encoding="utf-8"))
    if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
        raise ValueError(name + " must contain a JSON array of pytest targets")
    return values


def run(targets: list[str]) -> int:
    if not targets:
        return 0
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--disable-warnings", *targets],
        cwd=REPO,
        env=env,
        check=False,
    )
    return result.returncode


def main() -> int:
    regressions = load_targets("pass_to_pass.json")
    features = load_targets("fail_to_pass.json")
    if not features:
        raise ValueError("No feature tests were provided")

    if run(regressions) != 0:
        reward = 0.0
        print("Regression tests failed; reward is 0.0")
    else:
        feature_targets = [str(TEST_ROOT / Path(target).name) for target in features]
        passed = sum(1 for target in feature_targets if run([target]) == 0)
        reward = passed / len(features)
        print("Feature tests passed: " + str(passed) + "/" + str(len(features)))

    (LOG_ROOT / "reward.txt").write_text(f"{reward:.3f}\\n", encoding="utf-8")
    print(f"Reward: {reward:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _slug(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not value or len(value) > 48:
        raise ArtifactError("Task slug must contain 1–48 lowercase letters, digits, or hyphens.")
    return value


def _safe_relative(path: str, *, prefix: str | None = None) -> str:
    normalized = path.replace("\\", "/").strip("/")
    pieces = normalized.split("/")
    if not normalized or any(piece in ("", ".", "..") for piece in pieces):
        raise ArtifactError("Generated package contains an unsafe path: " + path)
    if prefix and not normalized.startswith(prefix):
        raise ArtifactError("Generated file must be inside " + prefix + ": " + path)
    return normalized


def _patch_paths(patch: str) -> set[str]:
    paths: set[str] = set()
    for match in re.finditer(r"^diff --git a/(.+?) b/(.+?)$", patch, flags=re.MULTILINE):
        before, after = match.groups()
        if before != after:
            raise ArtifactError("Reference patch renames a file; keep each feature patch focused.")
        path = _safe_relative(after)
        if not path.startswith("src/click/"):
            raise ArtifactError("Reference patches may only change Click source files; found " + path)
        paths.add(path)
    if not paths:
        raise ArtifactError("Model did not return a unified Git diff with diff --git headers.")
    return paths


def _quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def create_repository_archive(repo: Path, commit: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    update = subprocess.run(
        ["git", "update-ref", "refs/heads/taskforge-base", commit],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if update.returncode != 0:
        raise ArtifactError("Could not pin the starter revision for the task bundle: " + update.stderr.decode("utf-8", "replace"))
    result = subprocess.run(
        ["git", "bundle", "create", str(target), "refs/heads/taskforge-base"],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise ArtifactError("Could not bundle the pinned starter repository: " + result.stderr.decode("utf-8", "replace"))


def write_task_package(
    *,
    task: dict[str, Any],
    plan: dict[str, Any],
    package_root: Path,
    repo: Path,
    base_commit: str,
    upstream_commit: str,
    archive: Path,
) -> dict[str, Any]:
    slug = _slug(str(plan.get("slug", "")))
    title = str(plan.get("title", "")).strip()
    primary_area = str(plan.get("primary_area", "")).strip()
    if not title or not primary_area:
        raise ArtifactError("Task plan is missing a title or primary area.")

    instruction = task.get("instruction_md")
    patch = task.get("solution_patch")
    feature_tests = task.get("feature_test_files")
    regression_tests = task.get("regression_tests")
    if not isinstance(instruction, str) or len(instruction.strip()) < 80:
        raise ArtifactError(slug + ": task instructions are missing or too short.")
    if not isinstance(patch, str) or len(patch.strip()) < 40:
        raise ArtifactError(slug + ": reference implementation patch is missing or too short.")
    if not isinstance(feature_tests, list) or not feature_tests:
        raise ArtifactError(slug + ": at least one feature test file is required.")
    if not isinstance(regression_tests, list) or not regression_tests:
        raise ArtifactError(slug + ": at least one existing regression test is required.")

    patch_files = _patch_paths(patch)
    planned_files = {_safe_relative(str(path)) for path in plan.get("source_files", [])}
    if not patch_files.issubset(planned_files):
        raise ArtifactError(slug + ": reference patch changed files outside its declared scope.")
    patch_file = package_root / (slug + ".patch")
    patch_file.parent.mkdir(parents=True, exist_ok=True)
    patch_file.write_text(patch.rstrip() + "\n", encoding="utf-8", newline="\n")
    checked = subprocess.run(
        ["git", "apply", "--recount", "--check", "--whitespace=error", str(patch_file)],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if checked.returncode != 0:
        raise ArtifactError(slug + ": generated patch does not apply to the pinned commit. " + (checked.stdout or "")[-1800:])

    known_test_files = {
        line.strip()
        for line in subprocess.run(
            ["git", "ls-files", "tests"], cwd=repo, text=True, stdout=subprocess.PIPE, check=True
        ).stdout.splitlines()
        if line.strip()
    }
    regression_targets: list[str] = []
    for value in regression_tests:
        target = _safe_relative(str(value), prefix="tests/")
        file_path = target.split("::", 1)[0]
        if file_path not in known_test_files:
            raise ArtifactError(slug + ": regression test is not present at the base commit: " + target)
        regression_targets.append(target)
    if len(set(regression_targets)) != len(regression_targets):
        raise ArtifactError(slug + ": duplicate regression test targets were generated.")

    task_dir = package_root / slug
    task_dir.mkdir(parents=True, exist_ok=False)
    (task_dir / "environment").mkdir()
    (task_dir / "solution").mkdir()
    (task_dir / "tests").mkdir()
    (task_dir / "instruction.md").write_text(instruction.strip() + "\n", encoding="utf-8")
    shutil.copy2(archive, task_dir / "environment" / "repository.bundle")

    feature_targets: list[str] = []
    for index, test_file in enumerate(feature_tests, start=1):
        if not isinstance(test_file, dict):
            raise ArtifactError(slug + ": feature test entry must be an object.")
        filename = _safe_relative(str(test_file.get("filename", "")), prefix="tests/")
        basename = Path(filename).name
        if not re.fullmatch(r"test_[a-zA-Z0-9_]+\.py", basename):
            raise ArtifactError(slug + ": feature test filenames must use test_<name>.py.")
        content = test_file.get("content")
        if not isinstance(content, str) or len(content.strip()) < 40:
            raise ArtifactError(slug + ": feature test file is empty or too short.")
        relative_name = "tests/" + basename
        if relative_name in feature_targets:
            raise ArtifactError(slug + ": duplicate feature test filenames were generated.")
        (task_dir / relative_name).write_text(content.rstrip() + "\n", encoding="utf-8")
        feature_targets.append(relative_name)
    if len(feature_targets) < 2:
        raise ArtifactError(slug + ": provide at least two feature test files for meaningful partial reward.")

    (task_dir / "tests" / "fail_to_pass.json").write_text(
        json.dumps(feature_targets, indent=2) + "\n", encoding="utf-8"
    )
    (task_dir / "tests" / "pass_to_pass.json").write_text(
        json.dumps(regression_targets, indent=2) + "\n", encoding="utf-8"
    )
    (task_dir / "tests" / "verify.py").write_text(VERIFY_PY, encoding="utf-8")
    test_script = "#!/usr/bin/env bash\nset -euo pipefail\npython /tests/verify.py\n"
    script_path = task_dir / "tests" / "test.sh"
    script_path.write_text(test_script, encoding="utf-8", newline="\n")
    script_path.chmod(0o755)

    solution = "#!/usr/bin/env bash\nset -euo pipefail\ncd /workspace/repo\ngit apply --recount /solution/feature.patch\n"
    solve_path = task_dir / "solution" / "solve.sh"
    solve_path.write_text(solution, encoding="utf-8", newline="\n")
    solve_path.chmod(0o755)
    shutil.copy2(patch_file, task_dir / "solution" / "feature.patch")
    patch_file.unlink()

    dockerfile = """FROM python:3.12-slim
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update \\
    && apt-get install -y --no-install-recommends git ca-certificates \\
    && rm -rf /var/lib/apt/lists/*
COPY repository.bundle /tmp/repository.bundle
RUN git clone /tmp/repository.bundle /workspace/repo \\
    && cd /workspace/repo \\
    && git checkout --detach """ + base_commit + """ \\
    && python -m pip install --no-cache-dir pytest \\
    && python -m pip install --no-cache-dir -e .
WORKDIR /workspace/repo
CMD ["bash"]
"""
    (task_dir / "environment" / "Dockerfile").write_text(dockerfile, encoding="utf-8", newline="\n")

    keywords = ["python", "click", "feature-development", _slug(primary_area).replace("-", " ")]
    toml = "\n".join(
        [
            'schema_version = "1.0"',
            "",
            "[task]",
            "name = " + _quote("taskforge/click__" + slug),
            "description = " + _quote(title),
            "keywords = [" + ", ".join(_quote(value) for value in keywords) + "]",
            "",
            "[metadata]",
            'difficulty = "medium"',
            'category = "programming"',
            "repository_url = " + _quote("https://github.com/pallets/click"),
            "base_commit = " + _quote(base_commit),
            "upstream_commit = " + _quote(upstream_commit),
            'license = "BSD-3-Clause"',
            "primary_area = " + _quote(primary_area),
            "",
            "[agent]",
            "timeout_sec = 900.0",
            "",
            "[verifier]",
            "timeout_sec = 600.0",
            "",
            "[environment]",
            "build_timeout_sec = 900.0",
            "cpus = 2",
            "memory_mb = 4096",
            "storage_mb = 10240",
            'network_mode = "no-network"',
            "",
        ]
    )
    (task_dir / "task.toml").write_text(toml, encoding="utf-8")
    return {
        "slug": slug,
        "title": title,
        "primary_area": primary_area,
        "path": str(task_dir),
        "status": "created",
        "feature_test_count": len(feature_targets),
        "regression_test_count": len(regression_targets),
        "summary": str(plan.get("change_request", "")),
    }

