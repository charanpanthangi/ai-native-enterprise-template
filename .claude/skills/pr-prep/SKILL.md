---
name: pr-prep
description: Prepare traceable PRs with review, evidence and rollback information.
---
# pr-prep

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Use .github/pull_request_template.md. Include requirement IDs, risk, scope, tests, machine evidence links, iteration, ADR and rollback. Confirm independent review for material work and requested owner approvals. Report missing checks.

## Output
PR title using Conventional Commits, body, evidence references, unresolved findings/approvals.

## Guardrails
No self-approval, automated merge, or bypass; high-risk approval must come from authorized human.
