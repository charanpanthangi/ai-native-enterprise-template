# Review checklist

Review the change rather than rewriting it. Use a fresh, tool-free context in CI, or inspect trusted files locally under read-only permissions.

- Correctness: verify business rules, invariants, state transitions, error propagation, data precision, boundaries and empty cases.
- Compatibility: verify callers, public API, schema changes, serialization, dependency versions and migrations. Check old and new behavior.
- Reliability: check timeouts, retries, idempotency, resource cleanup, cancellation and concurrent mutations.
- Security: check trust boundaries, authorization, tenant isolation, injection, credentials, external requests, logs and unsafe defaults. Escalate to security review if material.
- Maintainability: look for unnecessary complexity, duplication, confusing contracts and hidden side effects. Avoid purely stylistic findings handled by automated checks.
- Tests: verify acceptance criteria, negative cases, regression coverage and assertions. Missing context or incomplete diff is a limitation, not proof of safety.
- Provide file/line, triggering condition, actual impact and actionable remedy. Use severity guide. Do not reveal sensitive code or credentials in output.
- Clean changes should receive no invented findings. Uncertainty alone is a coverage limitation; never fabricate a defect.
