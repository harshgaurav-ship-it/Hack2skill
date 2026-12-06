from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .artifacts import ArtifactError
from .config import DEFAULT_COMMIT


_SOURCE_BY_SLUG = {
    "formatting-line-limit": "src/click/formatting.py",
    "exception-structured-data": "src/click/exceptions.py",
    "parser-long-option-abbreviation": "src/click/parser.py",
    "open-file-create-parents": "src/click/utils.py",
    "meta-key-default": "src/click/decorators.py",
}


def generate_local_template_package(plan: dict[str, Any], repo: Path) -> dict[str, Any]:
    """Load a reviewed, source-pinned fallback after a local-model draft fails."""
    slug = str(plan.get("slug", ""))
    expected_source = _SOURCE_BY_SLUG.get(slug)
    if expected_source is None or plan.get("source_files") != [expected_source]:
        raise ArtifactError(slug + ": no reviewed local fallback matches this source plan.")

    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=30,
        check=False,
    )
    if revision.returncode != 0 or revision.stdout.strip().lower() != DEFAULT_COMMIT.lower():
        raise ArtifactError(slug + ": reviewed local fallback only supports the pinned Click 8.5.1 commit.")

    template_dir = Path(__file__).resolve().parent / "templates" / "click" / slug
    try:
        patch = (template_dir / "solution" / "feature.patch").read_text(encoding="utf-8")
        feature_targets = json.loads(
            (template_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")
        )
        regression_targets = json.loads(
            (template_dir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")
        )
        feature_files = [
            {
                "filename": target,
                "content": (template_dir / target).read_text(encoding="utf-8"),
            }
            for target in feature_targets
        ]
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactError(slug + ": reviewed local fallback is incomplete: " + str(exc)) from exc

    if not feature_files or not regression_targets:
        raise ArtifactError(slug + ": reviewed local fallback has no tests.")

    check = subprocess.run(
        ["git", "apply", "--recount", "--check", "--whitespace=error", "-"],
        cwd=repo,
        input=patch,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=60,
        check=False,
    )
    if check.returncode != 0:
        raise ArtifactError(
            slug + ": reviewed fallback does not apply to the pinned checkout. "
            + "\n".join((check.stdout or "").splitlines()[-12:])
        )

    instruction = (
        "# " + str(plan["title"]) + "\n\n"
        + "Implement this feature in Click while preserving current behavior unless the criteria below specify otherwise.\n\n"
        + "## Acceptance criteria\n"
        + "\n".join("- " + str(item) for item in plan["acceptance_criteria"])
        + "\n\nAdd focused tests for the requested behavior and relevant edge cases.\n"
    )
    return {
        "instruction_md": instruction,
        "solution_patch": patch,
        "feature_test_files": feature_files,
        "regression_tests": regression_targets,
        "implementation_summary": str(plan["change_request"]),
    }


def add_local_acceptance_tests(
    generated: dict[str, Any], plan: dict[str, Any]
) -> dict[str, Any]:
    """Add reviewed behavior tests to a local-model draft before validation."""
    slug = str(plan.get("slug", ""))
    template_dir = Path(__file__).resolve().parent / "templates" / "click" / slug
    try:
        targets = json.loads(
            (template_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")
        )
        contract_tests = [
            {
                "filename": str(Path(target).with_name(Path(target).stem + "_contract.py")),
                "content": (template_dir / target).read_text(encoding="utf-8"),
            }
            for target in targets
        ]
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactError(slug + ": could not load local acceptance tests: " + str(exc)) from exc

    feature_tests = generated.get("feature_test_files")
    if not isinstance(feature_tests, list):
        raise ArtifactError(slug + ": local model did not produce feature test files.")

    return {
        **generated,
        "feature_test_files": [*feature_tests, *contract_tests],
    }
