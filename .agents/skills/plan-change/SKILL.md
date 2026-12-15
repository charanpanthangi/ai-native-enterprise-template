---
name: plan-change
description: Plan standard/high-risk changes from requirements, impacts and acceptance criteria.
---
# plan-change

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Read context, requirements, relevant code and ADRs. Identify assumptions and dependencies. Classify risk using policy; elevate ambiguity. Map requirement IDs to measurable acceptance criteria, affected interfaces, tests, rollback and open questions. For high-risk changes request human approval before edits.

## Output
Plan: requirement IDs, scope/non-goals, risk and rationale, implementation sequence, validation commands, rollback, unknowns and approval state.

## Guardrails
Do not edit before required approval; a typo does not need a full plan.
