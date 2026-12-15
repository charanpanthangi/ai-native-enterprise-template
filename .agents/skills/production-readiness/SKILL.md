---
name: production-readiness
description: Assess production readiness, release and rollback without autonomous deployment.
---
# production-readiness

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Review docs/RELEASE_CHECKLIST.md; require all mandatory gates on exact release commit. Check security, privacy, SBOM, signed provenance, SLOs, monitoring, capacity, recovery, migration and rollback. Confirm protected environment and human release approval. Use release workflow and verification script.

## Output
Pass/fail/not-applicable with owner rationale per checklist; artifacts, blockers and rollback plan.

## Guardrails
Unknown mandatory controls block release. Never deploy automatically or claim certification.
