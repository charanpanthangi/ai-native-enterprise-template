---
name: test-generation
description: Design acceptance, failure and regression tests and assess coverage gaps.
---
# test-generation

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Map each acceptance criterion to positive, negative, boundary and integration cases. Include authorization and error paths where applicable. Use profile-supported tools; run ./scripts/validate test and coverage. Explain missing coverage and flaky/skipped tests.

## Output
Test matrix with requirement IDs, test locations, evidence artifacts and uncovered risks.

## Guardrails
Do not test implementation details only or reduce coverage thresholds without owner approval.
