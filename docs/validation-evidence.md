# Validation evidence

Run: `212caef5-99bd-4bb5-8ed0-244dc90122e3`  
Completed: 2026-12-06 23:08 IST  
Track: 1 — Coding Task Factory

## Pinned source and model

- Starter repository: `https://github.com/pallets/click`
- Base commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Latest upstream checked: `08b803cf32ceb2ae6a772c62d5da42757a897d44`
- Model used: Ollama local profile `taskforge-qwen2.5-coder:3b` (Qwen2.5-Coder 3B)
- Recovery: a failed local draft gets one feedback-driven correction attempt, then the source-pinned reviewed fallback if needed.
- Fallback used for: `formatting-line-limit`, `exception-structured-data`, `parser-long-option-abbreviation`, `open-file-create-parents`, `meta-key-default`

## Host-side package checks

The original Click baseline passed before planning. For every package, TaskForge ran the selected regression suite against the untouched base and again after applying the reference patch in an isolated Git worktree. Each feature test file was also required to fail as an ordinary pytest failure on the base and pass with the reference patch. The per-task JSON files contain command results, output tails, and durations.

| Task | Feature files failing on base | Feature files passing with reference | Selected regression files passing both ways | Local gate |
| --- | ---: | ---: | ---: | --- |
| `formatting-line-limit` | 2 | 2 | 2 | passed |
| `exception-structured-data` | 2 | 2 | 2 | passed |
| `parser-long-option-abbreviation` | 2 | 2 | 2 | passed |
| `open-file-create-parents` | 2 | 2 | 2 | passed |
| `meta-key-default` | 2 | 2 | 2 | passed |

The `0.0` no-op and `1.0` reference values in local evidence are **expected local preflight values**, not official Harbor rewards.

## Container check

Docker preflight status: **passed**. All five images ran with networking disabled; each no-op verifier returned `0.000` and each reference patch returned `1.000`. This is separate from Harbor. The preflight caught and documented two Windows-to-Linux packaging defects: the verifier newline escape and patch line endings. The template and emitted files were corrected, and the complete Docker preflight then passed.

## Official Harbor status

The run status is **awaiting-validation**. Docker Desktop is available on this host, but the Harbor 0.25.x CLI could not be invoked under Windows Application Control. No official Harbor rewards are recorded; they remain pending. This host-side pytest preflight does not replace Harbor.
