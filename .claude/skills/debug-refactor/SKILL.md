---
name: debug-refactor
description: Diagnose defects or refactor with behavioral contracts preserved.
---
# debug-refactor

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Reproduce using a minimal case, isolate root cause with observations, add a failing regression test, change only the affected path, and rerun relevant tests. For refactors verify behavior and compatibility before and after; record unresolved debt.

## Output
Reproduction, root cause and evidence, patch summary, regression test, validation artifact, residual risks.

## Guardrails
No speculative broad rewrite or test deletion to make a failure disappear.
