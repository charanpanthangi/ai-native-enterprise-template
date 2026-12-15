---
name: iteration-log
description: Record a sanitized development checkpoint and inspect Git-derived counts.
---
# iteration-log

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Run python3 scripts/iteration.py record --task ID --summary "sanitized change" --next "next action"; optionally add --pr or --session. Hook checkpoints record only changed-source digest and hashed session. Manual task summary is mandatory for material PRs. Generate dashboard with python3 scripts/iteration.py dashboard.

## Output
Unique iteration ID, sanitized objective/summary, next steps and PR link; separate CI evidence link.

## Guardrails
Never store raw prompt/transcript or type validation pass/fail into a record.
