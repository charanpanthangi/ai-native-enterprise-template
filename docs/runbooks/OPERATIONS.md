# Production operations and rollback

Fill this runbook with the real service owner, on-call contact, service level objectives, metrics/dashboards, alert thresholds, environment IDs, dependencies, data recovery point and recovery time objectives, and deployment commands before production. No application-specific infrastructure is assumed.

## Release

- Confirm the exact protected main commit, acceptance criteria, all required CI gates, owner approvals, incident readiness and migration/rollback assessment.
- Dispatch `protected-release` with a new semantic version. Build, test, scan and package outputs; the protected environment approves attestation and publication. Verify the artifact, SBOM and manifest using `scripts/verify_release.py <bundle-dir> --repo ORG/REPO --commit <full-sha>` on an approved runner.
- Deploy the immutable approved artifact using the service-specific deployment pipeline with least privilege. Monitor error rate, latency, saturation, business correctness and security signals. Stop rollout on defined failure thresholds.

## Rollback

1. Stop the rollout and page the accountable on-call owner. Capture release/version identifiers, symptoms and time window without sensitive data.
2. Select the last known-good version and download its original release bundle; do not rebuild mutable source for rollback. Verify signed provenance, SHA and expected commit using the verification script. Confirm database schema and data compatibility; if rollback is unsafe, use an approved forward-fix or restore plan.
3. Use the approved service deployment workflow to restore the prior artifact. Do not automate destructive migration reversal. Monitor health and verify business acceptance checks; escalate if recovery fails.
4. Record incident timeline, impact, rollback version, post-recovery tests and follow-up requirements/ADRs. Test restore and rollback in nonproduction before releasing.
