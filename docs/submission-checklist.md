# Submission Checklist

- [x] Configure and document the exact model provider and model identifier.
- [x] Install Docker Desktop and Harbor 0.25.x; confirm Docker is running.
- [x] Run Innforge on the pinned Click commit and confirm the original baseline suite passes.
- [ ] Generate five tasks with distinct behavior, instructions, and test coverage.
- [ ] Confirm every generated task passes the local base-fails/reference-passes preflight and include its evidence JSON.
- [x] Check all five Harbor no-op rewards are 0.0 and Oracle rewards are 1.0; record the Harbor 0.25.0 CLI summary in `docs/validation-evidence.md`.
- [ ] Download the task packages and evidence archive.
- [ ] Include validation logs, execution metrics, failure cases, and any automatic correction history.
- [ ] Record the end-to-end walkthrough using `demo-walkthrough.md`.
- [ ] Review the final technical explanation for the exact model, base commit, upstream commit, assumptions, and declared tools.

