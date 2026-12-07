# Innforge Track 1 progress and finish guide

**Project:** Innforge (renamed from TaskForge)

**Hackathon track:** Track 1 — Coding Task Factory

**Status reviewed:** 2026-12-07

**Repository:** [harshgaurav-ship-it/Hack2skill](https://github.com/harshgaurav-ship-it/Hack2skill)

## The original Track 1 idea

The challenge was to build an automated task factory, not just write one coding exercise by hand. Starting from one approved, clean software repository at a real commit, the factory should create five useful and substantially different feature-development tasks. Each task needs a clear request for a coding agent, tests that fail before the feature exists and pass after the reference implementation, a reproducible environment, and metadata that records the source commit.

Our selected foundation was `pallets/click`, a Python command-line toolkit, with `pytest` as its test runner. The source commit recorded for the sample run is `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`; the latest upstream commit checked was `08b803cf32ceb2ae6a772c62d5da42757a897d44`. The five task ideas cover different Click behavior areas:

1. `formatting-line-limit` — configurable wrapping of formatted help text.
2. `exception-structured-data` — structured data attached to command exceptions.
3. `parser-long-option-abbreviation` — handling of abbreviated long options.
4. `open-file-create-parents` — creating missing parent directories when opening files.
5. `meta-key-default` — a default value for a command's metadata key.

The intended workflow is: check the chosen commit and its existing tests; plan five distinct features; check that they are absent from the starting commit and current upstream; create each Harbor task package; prove the feature tests fail on the untouched base and pass with the reference patch; then run Harbor's no-op and Oracle evaluations. The expected official results are 0.0 for no-op and 1.0 for the reference solution, with existing regressions passing in both cases.

The required package shape is `instruction.md`, `solution/`, `tests/`, `environment/`, and `task.toml`. The intended submissions also include runnable source/setup instructions, sample task packages, validation evidence, a technical explanation, and an end-to-end walkthrough video. Judges emphasize reliable repeatable execution, valid tests, and real task variation.

## What is in the repository now

- **Innforge application:** a local Python web dashboard and pipeline that checks out a pinned Click commit, checks the baseline, plans or selects task concepts, writes task packages, and stores run state and evidence. The dashboard is for local run control; it is not a hosted multi-user service.
- **Five sample packages:** all five listed packages are present under [`samples/tasks/`](../samples/tasks/). Each includes the Harbor-style instruction, reference implementation, tests, Docker environment, and task metadata.
- **Local validation evidence:** the recorded run passed the host-side base-fails/reference-passes gate for all five tasks. The evidence also records selected regression tests passing with and without each reference patch.
- **Offline Docker preflight:** all five packages passed the recorded offline container preflight. For this preflight, no-op scored 0.000 and the reference patch scored 1.000. These are explicitly local preflight values, not official Harbor rewards.
- **Documentation:** the README, technical explanation, demo outline, submission checklist, and validation evidence are present under [`docs/`](.).
- **Public sample explorer:** [the current GitHub Pages site](https://harshgaurav-ship-it.github.io/Hack2skill/) lets visitors inspect and download the five sample packages. It does not run task generation or execute uploaded code.
- **Vercel preparation:** [`vercel.json`](../vercel.json) is configured to publish the static `site/` explorer. Connecting the repository to a Vercel account is still a user account step. That deployment would still be the static explorer, not the Python generator.

## Honest status and remaining gaps

| Area | Status | What that means |
| --- | --- | --- |
| Track 1 app and local pipeline | Built in the repository | The source and setup instructions exist. The complete generator is intended to run locally with Git, Docker, a model endpoint, and Harbor. |
| Pinned starter commit | Recorded | The sample tasks identify the Click commit above. The technical explanation also records the latest upstream commit checked. |
| Five package folders | Present | All five have the expected package components and sample outputs. |
| Local feature and regression gate | Passed for five samples | The evidence document reports 2/2 feature files failing on base and passing with the reference patch for each task, plus selected regression files passing both ways. |
| Docker preflight | Passed for five samples | This is useful container evidence, but does not stand in for Harbor. |
| Official Harbor 0.25.x evaluation | **Pending** | The documented run is `awaiting-validation`. Harbor could not be invoked on the Windows machine because Windows Application Control blocked it. No official Harbor reward is recorded. Do not report the local preflight as an official Harbor result. |
| Model-generated task content | **Needs improvement/evidence** | The five recorded sample packages used reviewed fallback templates after the Qwen2.5-Coder 3B drafts and one correction attempt did not pass the package gate. The pipeline has a fallback path, but this run does not prove that the model independently generated five accepted tasks. The Gemini key previously configured is not evidence that Gemini generated these samples. |
| Task novelty | **Needs a final human review** | The five tasks target different areas, but review each instruction, patch, tests, and current upstream behavior before claiming novelty. Keep the pinned and upstream commit evidence with the final submission. |
| Demo video | **Not recorded** | `docs/demo-walkthrough.md` is a script/outline, not a video link or recording. |
| Solution deck PDF | **Not present in the repo** | The submission form shown earlier required a PDF. It still needs to be created and uploaded if the organizers accept a late submission. |
| Public static site | Available on GitHub Pages | People can browse/download sample tasks. They cannot use the generator through that site. |
| Vercel deployment | **Not connected** | Config is in the repo; the owner still needs to sign in to Vercel and import the GitHub repository. This only deploys the static explorer. |
| Public hosted generator | **Not built/deployed** | A public generator needs an authenticated backend worker capable of safely running Docker/Harbor, plus a job queue, durable storage, quotas/rate limits, and safe per-user model-key handling. It cannot be made safe by putting a shared Gemini key in the browser or in public static files. |

## What must happen before calling the Track 1 submission complete

### 1. Run the official Harbor checks

Use a machine where Docker and the required Harbor 0.25.x CLI can run under the machine's normal security policy. The current Windows Application Control block must not be bypassed; use an approved supported environment instead. Run both actions for **each of the five** package folders, saving the command output and Harbor result files:

```text
harbor run -p <task-folder> -a nop -k 1 -o <output-dir> --no-delete -y
harbor run -p <task-folder> -a oracle -k 1 -o <output-dir> --no-delete -y
```

Expected: no-op reward `0.0`; Oracle reward `1.0`; no existing regression failures. If any task differs, stop and investigate the task, environment, tests, or Harbor setup before presenting the scores. Add the official output and exact Harbor version to the validation evidence. Keep it clearly separate from the existing local pytest and Docker preflight results.

### 2. Make the model-generation claim match the evidence

The sample run used the reviewed fallback for all five tasks. Before describing this as a model-generated factory, configure the intended model and run the full pipeline again. Inspect the generated plan, patches, feature tests, and novelty checks; save the run log and exact provider/model identifier. If the model still fails and the fallback is used, disclose that plainly. Do not call fallback-authored samples model-generated. Keep API keys only in a local `.env` or a protected server-side secret store; never commit them or put them in browser code.

### 3. Review all five tasks for real variation and correctness

For each task, verify that it requests a distinct user-visible behavior, the feature is absent at the pinned base and latest upstream checked, the instruction is unambiguous, the tests cover normal and edge cases, the reference patch implements exactly the request, and the regression list checks relevant existing behavior. The local gate and official Harbor run should support these claims. Avoid relying on renamed or reworded tasks as variation.

### 4. Record and upload a real walkthrough

Use [`demo-walkthrough.md`](demo-walkthrough.md) to record the actual application and one complete run. Show the chosen commit, model/provider, five distinct task outputs, contents of one package, local evidence, and official Harbor evidence if available. If Harbor is still pending, say so in the recording. Upload the video somewhere the judges can open without requesting access, then use that real share link in the form.

### 5. Create the solution deck PDF

Make a short, readable deck covering: the problem; why a task factory is useful; Innforge's workflow and architecture; the pinned Click base; the five different task ideas; the local and official validation results with their labels; the model and fallback history; limitations; and a short demo link. Export a PDF under the form's 5 MB limit shown in the screenshot. Never invent Harbor results or claim that the hosted generator is public.

### 6. Connect the static explorer to Vercel (optional for the project itself)

Sign in to Vercel with an account that can access the public GitHub repository, import `harshgaurav-ship-it/Hack2skill`, and deploy from the repository root. The checked-in configuration points the static deployment at `site/`. After deployment, open the public URL in a private/incognito window and confirm the explorer and package download work. Keep the GitHub Pages URL available as the current public alternative.

This Vercel step does **not** make the full generator available online. A public generator requires a separately designed backend: authenticated users, isolated container execution on a suitable worker, a job queue, durable run/artifact storage, per-user provider keys or a budgeted server-side model service, quotas, and abuse controls. Do not add a public endpoint that spends a shared API key on anonymous requests.

### 7. Confirm whether late submission is accepted

The deadline previously discussed was December 6, and this status review is dated December 7. Ask the organizers whether late updates or a late submission can still be accepted before spending time on the submission form. The guide screenshot says finalists present on December 20, but that is not confirmation that submissions remain open.

## Your actions versus the remaining project work

The repo changes and this progress report can be handled here. The steps that need your machine, account, or real-world confirmation are:

1. Provide access to a supported environment where Harbor 0.25.x can run, then run the ten official evaluations and share/save their output.
2. Sign in and import the repo into Vercel if you want a Vercel URL for the static showcase.
3. Record the real walkthrough and upload it with public/unlisted viewing access.
4. Approve the final deck content and upload the exported PDF to the submission form.
5. Confirm with the organizers whether late submission/update is permitted.
6. If the goal is a public, fully usable generator, decide who pays for the model and backend hosting and which provider/account will own those services. Then the backend must be implemented and deployed; it is not part of the current public site.

When you have the Harbor logs, video URL, deck, and any Vercel deployment URL, bring them back here. The evidence and links can then be added to the repository without exposing secrets.

## Completion checklist

- [ ] Five tasks have passed Harbor no-op and Oracle runs with expected rewards; official evidence is saved.
- [ ] Five tasks have a documented novelty and quality review against the pinned base and latest upstream.
- [ ] Final model/provider and any fallback use are accurately disclosed.
- [ ] Repository setup and reproduction instructions are current.
- [ ] Walkthrough video exists and is accessible to judges.
- [ ] Solution deck PDF is within the form's file-size limit and contains only verified results.
- [ ] Public sample explorer URL is tested; Vercel URL is included only if the import/deployment is completed.
- [ ] Organizers have confirmed whether late submission is accepted.
- [ ] No API key, `.env` file, or private credential is included in the public repository or video.

Even after every checklist item is completed, judging results cannot be guaranteed. This checklist is the evidence needed to make the project accurate, reproducible, and ready for review.
