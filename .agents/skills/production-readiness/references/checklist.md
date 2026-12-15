# Release readiness checklist

- Verify exact commit, all mandatory gates, artifact build, dependency inventory/SBOM, provenance and independent approvals. Any missing required check blocks readiness.
- Check service-specific reliability, timeouts, retries, health probes, capacity, performance and availability targets. Review operational logging, monitoring, alerts, incident response and data recovery.
- Review migration order, backward compatibility, rollout strategy, environment config, secret storage, least privilege and rollback. Document who can authorize deployment and where to find runbooks.
- Confirm artifact immutability and attestation, not merely the existence of a release YAML. Validate rollback on an appropriate environment before claiming recovery.
- Report pass/fail/not verified per requirement, with evidence and owner. No weighted score or automatic deployment, no certification claims.
