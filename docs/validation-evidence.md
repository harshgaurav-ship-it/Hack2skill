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

The original Click baseline passed before planning. For every package, Innforge ran the selected regression suite against the untouched base and again after applying the reference patch in an isolated Git worktree. Each feature test file was also required to fail as an ordinary pytest failure on the base and pass with the reference patch. The per-task JSON files contain command results, output tails, and durations.

| Task | Feature files failing on base | Feature files passing with reference | Selected regression files passing both ways | Local gate |
| --- | ---: | ---: | ---: | --- |
| `formatting-line-limit` | 2 | 2 | 2 | passed |
| `exception-structured-data` | 2 | 2 | 2 | passed |
| `parser-long-option-abbreviation` | 2 | 2 | 2 | passed |
| `open-file-create-parents` | 2 | 2 | 2 | passed |
| `meta-key-default` | 2 | 2 | 2 | passed |

The values in this section are host-side preflight results. They are separate from the Harbor CLI evaluation below.

## Container check

Docker preflight status: **passed**. All five images ran with networking disabled; each no-op verifier returned `0.000` and each reference patch returned `1.000`. This is separate from Harbor. The preflight caught and documented two Windows-to-Linux packaging defects: the verifier newline escape and patch line endings. The template and emitted files were corrected, and the complete Docker preflight then passed.

## Harbor CLI evaluation

On 2026-12-07, Harbor CLI 0.25.0 ran against the five committed sample packages using the local Docker Desktop engine. Each task had one `nop` trial and one `oracle` trial. All 10 trials completed with zero errors; every no-op reward was `0.0` and every Oracle reward was `1.0`.

| Task | No-op trials | No-op reward | Oracle trials | Oracle reward | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `formatting-line-limit` | 1 | 0.0 | 1 | 1.0 | 0 |
| `exception-structured-data` | 1 | 0.0 | 1 | 1.0 | 0 |
| `parser-long-option-abbreviation` | 1 | 0.0 | 1 | 1.0 | 0 |
| `open-file-create-parents` | 1 | 0.0 | 1 | 1.0 | 0 |
| `meta-key-default` | 1 | 0.0 | 1 | 1.0 | 0 |

The compact, sanitized job summaries and Harbor job IDs are in [`harbor-validation-results.json`](harbor-validation-results.json). Full Harbor output remains in the local `harbor-results/` folder, which is ignored by Git because raw result files include machine-specific paths. These are Harbor 0.25.0 CLI results on local Docker Desktop; they do not imply organizer acceptance. The original Innforge run record is separate from these manually launched Harbor jobs.
