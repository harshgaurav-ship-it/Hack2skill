# Walkthrough Demo — TaskForge

Use this outline for the end-to-end recording. The local preflight can be shown without Harbor; show official rewards only after Harbor 0.25.x has run them.

1. **State the problem.** “TaskForge creates realistic feature-development tasks from a clean Click commit, then verifies every package with Harbor.”
2. **Show readiness.** Point to the pinned Click SHA and the model, Git, Docker, and Harbor indicators. If Harbor is unavailable, state that clearly.
3. **Start one run.** Click Start generation and show the baseline test, upstream source audit (or model novelty review for a configured cloud provider), five-task plan, and package progress in the live log.
4. **Show task variation.** Open the five result cards and explain how their behavior areas differ.
5. **Open a package.** Show `instruction.md`, the reference patch, new feature tests, regression tests, Docker environment, and `task.toml` with the recorded base commit.
6. **Show validation evidence.** Show a task's local base-fails/reference-passes evidence JSON. If Harbor has run, also show its official no-op reward of 0.0 and Oracle reward of 1.0 for all five tasks. Keep local preflight results labeled separately from Harbor rewards.
7. **Export the submission.** Download task packages and evidence, then point judges to the README and technical explanation.

Keep the recording focused on the actual run output. If a local model draft misses the gate, show the automatic reviewed-template recovery and the passing preflight. If Harbor is still pending, leave it pending in the recording and submission.

