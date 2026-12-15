---
name: security-review
description: Review trust boundaries, security, privacy and dependency risk.
---
# security-review

## Inputs
Read AGENTS.md, the selected profile and relevant project context; use only authorized inputs.

## Procedure
Read `references/checklist.md` before executing; use `assets/report-template.md` for the human-readable deliverable. Use the repository validators for deterministic checks.

Trace untrusted input, auth/authz and tenant isolation, injection, credential exposure, logs, dependency changes, data retention and destructive operations. Assess prompt injection and tool permissions. Run ./scripts/validate security in authorized environment; separate manual observations from scanner evidence.

Consult `references/severity.md` for calibrated findings.

## Output
Finding severity, file/line, exploit preconditions, remediation, limitations and evidence artifact links.

## Guardrails
Do not expose real secrets, weaken scanner rules or equate missing findings with security certification.
