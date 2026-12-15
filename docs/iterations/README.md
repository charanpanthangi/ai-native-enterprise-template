# Development checkpoints

Use `python3 scripts/iteration.py record --task REQ-... --summary "sanitized summary" --next "next action"` for each material task. Add `--pr` when known and `--session` only when appropriate; raw session IDs are hashed. Codex and Claude lifecycle hooks record a deduplicated changed-source checkpoint on Stop after a SessionStart snapshot; approve hooks in trusted repositories. No raw transcripts or assistant messages are collected. Read-only conversations do not create development records.

Run `python3 scripts/iteration.py dashboard` for recorded checkpoint, linked PR, observed session and Git commit counts. PR workflow records authoritative head/base and PR number in `.evidence/pr-metadata.json`. Validation and review results live in CI artifacts. Counts are lower bounds, not measures of productivity or total AI turns. If the client does not support or permit hooks, use the manual command; the PR gate requires a manual task summary for material changes.
