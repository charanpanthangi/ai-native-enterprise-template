# Severity and evidence guide

- Critical: demonstrated catastrophic or widespread impact (e.g., unauthenticated privileged access or irreversible data loss). Block merge.
- High: concrete serious correctness, confidentiality, integrity or availability failure on a plausible supported path. Block merge.
- Medium: bounded defect, meaningful maintainability or operational concern with clear impact; human triage required.
- Low: minor actionable issue with limited impact; not a preference or a duplicate formatter warning.

Each finding includes a source file, relevant line, precondition, observable consequence and concrete remediation. Do not assign a high severity to speculation. If necessary evidence is unavailable, set coverage_complete=false and explain the missing context. Findings should not contain raw secrets or proprietary code excerpts. Return the machine schema defined by scripts/review_diff.py when operating in CI.
