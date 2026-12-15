# Documentation checklist

- Identify changed user-facing commands, public interfaces, prerequisites, configuration, security controls and operational procedures.
- Read actual code/config before documenting behavior. Update relevant README, requirements, runbook, architecture, ADR links and examples rather than adding duplicates.
- Check command syntax and execute where possible; clearly label examples, external dependencies and unverified claims. Keep secrets, internal credentials and proprietary data out.
- Mark project context reviewed only after substantive review. Validate `./scripts/validate docs` and check links.
- Distinguish a shipped feature from a scaffold, test from live deployment, and repository configuration from organization-level enforcement.
