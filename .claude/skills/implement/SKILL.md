---
name: implement
description: Implement an authorized change within engineering constraints.
---
# implement

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Inspect current code and tests; preserve interfaces unless approved. Use the smallest cohesive change, add tests and handle error paths. Do not introduce unapproved dependencies. Run ./scripts/validate lint, format, test and relevant typecheck/build gates. Invoke independent review for standard/high-risk changes.

## Output
Changed files, acceptance criteria mapped to tests, machine evidence paths, unresolved risks.

## Guardrails
Never modify policy, tests or thresholds to conceal failures; no deploy or merge.
