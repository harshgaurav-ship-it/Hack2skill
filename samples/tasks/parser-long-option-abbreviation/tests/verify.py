from __future__ import annotations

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

    (LOG_ROOT / "reward.txt").write_text(f"{reward:.3f}\n", encoding="utf-8")
    print(f"Reward: {reward:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
