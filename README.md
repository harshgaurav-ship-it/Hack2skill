# Innforge

Innforge is a local web dashboard and Python pipeline for the InnoData AI Hackathon's Track 1. It starts from the approved `pallets/click` repository, pins an immutable commit, checks the baseline, proposes five distinct feature tasks, screens them against latest upstream, writes Harbor task folders, and runs the required no-op and Oracle checks when Docker and Harbor are available.

The dashboard is a demo and run-control surface. The competition artifact is the generated pipeline and the five Harbor task packages.

## Start the dashboard

On Windows, open PowerShell in this folder and prepare the Python environment once:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
Copy-Item .env.example .env
```

Set `TASKFORGE_MODEL_NAME` in `.env` and, for a hosted model, set `TASKFORGE_MODEL_API_KEY`. The endpoint defaults to `https://api.openai.com/v1`; change `TASKFORGE_MODEL_API_BASE` for another OpenAI-compatible chat-completions provider. A local OpenAI-compatible endpoint on localhost can run without a key. Keep `.env` private and out of submissions.

Start the dashboard with `.\.venv\Scripts\python.exe run.py` and open `http://127.0.0.1:8765`.

The model key stays in the local `.env` file. Innforge does not return it to the browser or pass it into generated task containers.

### Run with the installed local model

Start Ollama Desktop (or run `ollama serve`), download the model once with `ollama pull qwen2.5-coder:3b`, then create Innforge's 12K-context profile from this folder with `ollama create taskforge-qwen2.5-coder:3b -f ollama/Modelfile`. Start Innforge with `.\run-local-model.ps1` from PowerShell. This script selects Ollama for that Innforge process only and leaves any Gemini key in `.env` unchanged. Ollama must be listening on `127.0.0.1:11434`.

The low-memory local path checks a reviewed catalog of five feature concepts from separate Click subsystems against both the pinned commit and latest upstream, then verifies that targets and workflows are distinct. It asks the local model to draft each reference patch and feature tests, then adds reviewed acceptance tests for the requested behavior. Every package must pass an isolated no-op and reference-patch pytest gate. A failed draft gets one feedback-driven correction pass; if it still fails, the pipeline uses a reviewed, source-pinned fallback for the supported Click 8.5.1 commit and runs the same gate. Other configured model endpoints use the model-driven planner and adversarial novelty reviewer.

## Validation runtime

The pipeline uses Git, Docker Desktop, and Harbor 0.25.x. Before Harbor, Innforge runs each selected regression suite on the base checkout, proves every feature test fails on a clean base checkout, applies the reference patch in a separate Git worktree, then requires all feature and regression tests to pass. It writes per-task evidence to `data/runs/<run-id>/local-validation/`. This host-side gate is a preflight; it does not replace Harbor. A run remains **Awaiting validation** until Harbor and Docker pass their official checks.

In the app's task containers, an offline Git bundle checks out the exact recorded commit and the feature tests are included. Agent execution uses Harbor's no-network policy. The task tests compare the generated feature tests and selected baseline regression tests, writing the reward expected by Harbor.

## Pinned starter repository

- Repository: `https://github.com/pallets/click`
- Release: `8.5.1`
- Starting commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Task language and test runner: Python and pytest

Innforge only accepts a full 40-character commit SHA and clones the approved Click repository. It checks out the selected commit detached and refuses a dirty or failing baseline.

## What each generated task contains

- `instruction.md` — the agent-facing feature request
- `solution/feature.patch` and `solution/solve.sh` — reference implementation
- `tests/fail_to_pass.json` — new feature test targets
- `tests/pass_to_pass.json` — existing Click regression targets
- `tests/test.sh` and `tests/verify.py` — Harbor verifier and reward calculation
- `environment/Dockerfile` and `environment/repository.bundle` — offline Git bundle pinned to the recorded base commit
- `task.toml` — task metadata, repository URL, base commit, upstream commit, and runtime settings

For each task, the local gate records expected no-op reward `0.0` and reference reward `1.0` only after the corresponding tests pass. The five committed sample packages were also evaluated with Harbor CLI 0.25.0; the results are summarized in [`docs/validation-evidence.md`](docs/validation-evidence.md). A failed local gate blocks that package and triggers the configured recovery path.

## Run data

Run state, logs, packages, and local preflight evidence are stored under `data/runs/`. Use the dashboard's Download packages button to export the task folders and their available evidence.

The technical explanation, demo outline, and submission checklist are in `docs/`.


## Sample task packages

The five ready-to-inspect Harbor-format examples are in `samples/tasks/`:

- `formatting-line-limit`
- `exception-structured-data`
- `parser-long-option-abbreviation`
- `open-file-create-parents`
- `meta-key-default`

The host pytest, offline Docker preflight, and Harbor CLI results are summarized in [`docs/validation-evidence.md`](docs/validation-evidence.md). The local pytest and Docker preflight results remain distinct from the Harbor CLI evaluation.

## Public sample explorer

A static sample explorer is published at https://harshgaurav-ship-it.github.io/Hack2skill/. It lets visitors inspect the five example tasks and download their packages. This public page does not run the generator or execute visitor code; run the full pipeline locally with the setup instructions above.

## Vercel deployment

The root `vercel.json` publishes the static sample explorer from `site/` and adds browser security headers. Import this repository into Vercel with the repository root as the project root. This deploys the public sample explorer only, not the Python generator or its Docker/Harbor worker. The generator still runs locally using the setup instructions above. A public generator deployment needs a separate authenticated job service, per-user model credentials, rate limits, and isolated execution.
