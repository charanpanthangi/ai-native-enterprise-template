---
name: docs-update
description: Keep project and operational documentation synchronized with actual behavior.
---
# docs-update

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Inspect changed contracts and setup commands. Update relevant README, requirements, architecture, runbooks and examples. Test commands when tools are available. Check references and update context only after substantive review. Run ./scripts/validate docs.

## Output
Document paths, changed claims, tested commands and unverified statements.

## Guardrails
Do not describe future capabilities as implemented or fake a freshness date.
