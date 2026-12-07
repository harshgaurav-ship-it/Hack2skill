# Innforge — Technical Explanation

## Objective

Innforge turns one pinned commit from the approved Click repository into five materially different feature-development tasks. It automates planning, package creation, and Harbor validation so the submitted tasks can be reproduced and inspected.

## Design

The app has a small local web dashboard backed by a Python standard-library HTTP server. The server starts a background pipeline and stores run state, logs, generated packages, and validation outputs locally. Model calls use an OpenAI-compatible chat-completions endpoint configured through environment variables; credentials never enter the browser or the task containers.

The pipeline checks out the selected full Git SHA in a detached state, creates an isolated Python environment, installs pytest and the pinned Click checkout, and runs the original test suite. When a verified clean Click clone is already cached locally, it seeds a new isolated checkout from that object store; it still resets the remote to the approved GitHub repository and fetches latest upstream before planning. Standard model endpoints generate plans dynamically and use an adversarial model review against the pinned and latest source. The low-memory local profile uses a reviewed catalog of five Click feature concepts, checks each target against pinned and latest source signatures, and verifies distinct source targets and workflows. This catalog is limited to the Click 8.5.1 starter commit.

For each accepted plan, Innforge renders the agent-facing instruction and selects relevant existing regression test files. Standard model endpoints produce the patch, feature tests, and regression selections in one response; the low-memory local profile asks for focused source replacements and feature test files in separate requests, then appends reviewed acceptance tests for the requested behavior. Innforge parses replacement Python and constructs a unified diff. It then checks patch scope and applicability, verifies test paths, runs regressions on the base, confirms each feature test fails on the base, applies the reference patch in a separate worktree, and requires all feature and regression tests to pass. When a local draft fails, Innforge sends the validation feedback through one correction attempt; if that still fails, it uses a reviewed fallback template for the exact pinned commit. The fallback passes the same gate before a package is accepted.

## Harbor package

Every task includes the five required components: `instruction.md`, `solution/`, `tests/`, `environment/`, and `task.toml`. The environment carries a Git bundle so Docker can check out the exact recorded base commit without cloning source at task runtime. The task image installs Git and pytest, and Harbor runs the agent with a no-network policy.

The verifier first runs selected existing regression tests. If any regressions fail, reward is 0.0. Otherwise it runs each new feature test file and computes the passing share. The no-op run should score 0.0; the reference patch should score 1.0. Innforge records its host-side preflight results separately from Harbor. The five committed sample packages were subsequently evaluated with Harbor CLI 0.25.0: one no-op and one Oracle trial per task, all with the expected rewards and no trial errors. The results are summarized in `docs/validation-evidence.md`.

## Reused components and model choice

- Starter code: `pallets/click`, release 8.5.1, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.
- Test runner: pytest, matching Click's project test setup.
- Task harness: Harbor 0.25.x, as required by the participant guide.
- Local model option: Ollama with `qwen2.5-coder:3b`, exposed through Ollama's OpenAI-compatible chat-completions endpoint. The Innforge Modelfile sets a 12,288-token context. The `run-local-model.ps1` launcher selects this profile for that process without changing `.env` or replacing a cloud API key.
- The final submission should record the exact model identifier actually used for the successful run, along with the upstream commit and run date.

## Assumptions and limits

The build environment needs network access to clone Click, fetch latest upstream, and install build/test dependencies. Generated task containers use a no-network runtime policy and contain their own pinned repository bundle. The local demo environment must have Docker Desktop running and Harbor 0.25.x installed before official validation can complete. Innforge marks a generated run as awaiting validation when either dependency is unavailable; a host-side preflight is never presented as a Harbor result.

