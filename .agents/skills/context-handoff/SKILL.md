---
name: context-handoff
description: Maintain concise repository-backed context and handoff.
---
# context-handoff

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Read context, recent Git changes, requirements, ADRs and sanitized iterations. Update PROJECT_CONTEXT.md only when material state changes or substantive review occurs. State open blockers, ownership and next actions; run ./scripts/validate docs.

## Output
Updated context link, latest commit, verified state, unresolved work and next steps.

## Guardrails
Do not copy raw chats, secrets, tokens or unsupported success claims; respect size/freshness policy.
