# Threat review checklist

- Identify assets, actors, trust boundaries, privilege changes, data flows, and potential abuse cases. Include agent inputs and tool outputs as untrusted data.
- Authentication and authorization: check token validation, session expiration, ownership, object-level access, privilege escalation and tenant isolation; deny by default.
- Input/output: validate request parameters, parameterize SQL, avoid command construction, prevent unsafe file access and serialization, restrict outbound hosts and redirects.
- Data privacy: minimize PII, restrict access, redact logs and evidence, document retention/deletion, and require explicit authorization before sending data to any external provider.
- Secrets: avoid plaintext credentials, protect CI secrets from PR code, use scoped short-lived identity where possible.
- Supply chain: inspect manifest and lockfile changes, scanner findings, pin provenance, package sources and build configuration. Deterministic scanners generate evidence; do not substitute an LLM claim.
- Agent security: reject prompt injection, disable unneeded tools, enforce sandbox and explicit approvals, avoid raw conversation or PR egress unless authorized.
- Evaluate exploitability and blast radius, cite evidence and remediation. Use `./scripts/validate security` only in an authorized environment. If context is incomplete, block or escalate.
