from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .artifacts import ArtifactError


def _run_pytest(
    python: Path,
    repo: Path,
    env: dict[str, str],
    targets: list[str],
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [
                str(python),
                "-m",
                "pytest",
                "-q",
                "--disable-warnings",
                "--tb=short",
                "-p",
                "no:cacheprovider",
                *targets,
            ],
            cwd=repo,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=600,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ArtifactError("Could not execute local package validation: " + str(exc)) from exc


def _tail(result: subprocess.CompletedProcess[str]) -> str:
    return "\n".join((result.stdout or "").splitlines()[-18:])


def validate_task_package(
    *,
    task_dir: Path,
    repo: Path,
    run_dir: Path,
    python: Path,
    base_commit: str,
    log: Callable[[str], None],
) -> dict[str, Any]:
    """Prove each feature test is red on base and green with the reference patch."""
    try:
        feature_targets = json.loads(
            (task_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")
        )
        regression_targets = json.loads(
            (task_dir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactError(task_dir.name + ": could not read packaged test manifests: " + str(exc)) from exc

    if not feature_targets or not all(isinstance(item, str) for item in feature_targets):
        raise ArtifactError(task_dir.name + ": feature test manifest must contain file paths.")
    if not regression_targets or not all(isinstance(item, str) for item in regression_targets):
        raise ArtifactError(task_dir.name + ": regression test manifest must contain test targets.")

    tests = [task_dir / target for target in feature_targets]
    if any(not path.is_file() for path in tests):
        raise ArtifactError(task_dir.name + ": a packaged feature test file is missing.")
    patch = task_dir / "solution" / "feature.patch"
    if not patch.is_file():
        raise ArtifactError(task_dir.name + ": the reference feature patch is missing.")

    no_op_results: list[dict[str, Any]] = []
    oracle_results: list[dict[str, Any]] = []
    base_regression_seconds = 0.0
    patched_regression_seconds = 0.0
    validation_started = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="taskforge-check-", dir=run_dir) as temp_name:
        worktree = Path(temp_name) / "repo"
        added = subprocess.run(
            ["git", "worktree", "add", "--detach", str(worktree), base_commit],
            cwd=repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=180,
            check=False,
        )
        if added.returncode != 0:
            raise ArtifactError(
                task_dir.name + ": could not create isolated validation checkout. " + _tail(added)
            )

        env = os.environ.copy()
        env["PYTHONPATH"] = str(worktree / "src") + os.pathsep + env.get("PYTHONPATH", "")
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        try:
            revision = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=worktree,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=30,
                check=False,
            )
            if revision.returncode != 0 or revision.stdout.strip().lower() != base_commit.lower():
                raise ArtifactError(task_dir.name + ": validation checkout is not at the recorded base commit.")

            started = time.perf_counter()
            baseline = _run_pytest(python, worktree, env, regression_targets)
            base_regression_seconds = round(time.perf_counter() - started, 3)
            if baseline.returncode != 0:
                raise ArtifactError(
                    task_dir.name + ": selected regression tests failed on the base checkout.\n" + _tail(baseline)
                )

            for target, test_path in zip(feature_targets, tests, strict=True):
                started = time.perf_counter()
                red = _run_pytest(python, worktree, env, [str(test_path)])
                duration = round(time.perf_counter() - started, 3)
                output = (red.stdout or "").lower()
                if red.returncode != 1 or not re.search(r"\b\d+ failed\b", output):
                    raise ArtifactError(
                        task_dir.name + ": no-op feature test did not produce ordinary test failures: " + target + "\n" + _tail(red)
                    )
                if "error collecting" in output or "errors during collection" in output or "no tests ran" in output:
                    raise ArtifactError(
                        task_dir.name + ": no-op feature test could not be collected: " + target + "\n" + _tail(red)
                    )
                no_op_results.append(
                    {
                        "test_file": target,
                        "pytest_exit_code": red.returncode,
                        "duration_seconds": duration,
                        "result": "failed_as_expected",
                        "output_tail": _tail(red),
                    }
                )
                log(task_dir.name + ": no-op confirmed red for " + target)

            applied = subprocess.run(
                ["git", "apply", "--recount", "--whitespace=error", str(patch)],
                cwd=worktree,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=60,
                check=False,
            )
            if applied.returncode != 0:
                raise ArtifactError(
                    task_dir.name + ": reference patch failed to apply in the validation checkout. " + _tail(applied)
                )

            started = time.perf_counter()
            patched_regressions = _run_pytest(python, worktree, env, regression_targets)
            patched_regression_seconds = round(time.perf_counter() - started, 3)
            if patched_regressions.returncode != 0:
                raise ArtifactError(
                    task_dir.name + ": reference patch broke selected regression tests.\n" + _tail(patched_regressions)
                )

            for target, test_path in zip(feature_targets, tests, strict=True):
                started = time.perf_counter()
                green = _run_pytest(python, worktree, env, [str(test_path)])
                duration = round(time.perf_counter() - started, 3)
                if green.returncode != 0:
                    raise ArtifactError(
                        task_dir.name + ": reference implementation failed feature test " + target + ".\n" + _tail(green)
                    )
                oracle_results.append(
                    {
                        "test_file": target,
                        "pytest_exit_code": green.returncode,
                        "duration_seconds": duration,
                        "result": "passed",
                        "output_tail": _tail(green),
                    }
                )
                log(task_dir.name + ": reference implementation passed " + target)
        finally:
            removed = subprocess.run(
                ["git", "worktree", "remove", "--force", str(worktree)],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=60,
                check=False,
            )
            if removed.returncode != 0:
                subprocess.run(
                    ["git", "worktree", "prune"],
                    cwd=repo,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=60,
                    check=False,
                )

    evidence = {
        "task": task_dir.name,
        "status": "passed",
        "method": "pytest in an isolated Git worktree",
        "base_commit": base_commit,
        "regression_tests_passed_on_base": regression_targets,
        "regression_tests_passed_with_reference_patch": regression_targets,
        "base_regression_seconds": base_regression_seconds,
        "reference_regression_seconds": patched_regression_seconds,
        "no_op_feature_tests": no_op_results,
        "reference_feature_tests": oracle_results,
        "total_seconds": round(time.perf_counter() - validation_started, 3),
        "expected_no_op_reward": 0.0,
        "expected_reference_reward": 1.0,
        "harbor_status": "pending",
        "validated_at": datetime.now(timezone.utc).isoformat(),
    }
    evidence_dir = run_dir / "local-validation"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    evidence_file = evidence_dir / (task_dir.name + ".json")
    temporary = evidence_file.with_suffix(".tmp")
    temporary.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    temporary.replace(evidence_file)
    return evidence
