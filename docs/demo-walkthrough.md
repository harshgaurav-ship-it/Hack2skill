# Walkthrough Demo — Innforge

Use this outline for the end-to-end recording. Keep local preflight results separate from Harbor CLI results. The five current samples have Harbor 0.25.0 results recorded in `docs/validation-evidence.md`.

1. **State the problem.** “Innforge creates realistic feature-development tasks from a clean Click commit, then verifies every package with Harbor.”
2. **Show readiness.** Point to the pinned Click SHA and the model, Git, Docker, and Harbor indicators. If Harbor is unavailable, state that clearly.
3. **Start one run.** Click Start generation and show the baseline test, upstream source audit (or model novelty review for a configured cloud provider), five-task plan, and package progress in the live log.
4. **Show task variation.** Open the five result cards and explain how their behavior areas differ.
5. **Open a package.** Show `instruction.md`, the reference patch, new feature tests, regression tests, Docker environment, and `task.toml` with the recorded base commit.
6. **Show validation evidence.** Show a task's local base-fails/reference-passes evidence JSON, then show the Harbor 0.25.0 CLI summary: no-op reward 0.0 and Oracle reward 1.0 for each of the five samples. Keep local preflight results labeled separately from Harbor results.
7. **Export the submission.** Download task packages and evidence, then point judges to the README and technical explanation.

Keep the recording focused on the actual run output. If a local model draft misses the gate, show the automatic reviewed-template recovery and disclose it. Do not present the sample Harbor results as proof that the model generated those sample tasks.

