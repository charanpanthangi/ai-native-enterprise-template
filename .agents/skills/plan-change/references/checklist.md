# Planning checklist

1. Establish objective, acceptance criteria, non-goals, scope, relevant requirements IDs and constraints. Ask only about uncertainties that materially change the design.
2. Enumerate affected contracts, callers, schemas, dependencies, deployment, data and existing tests. Inspect both old and new paths for renames. A path policy is a lower bound; review the project-owned risk inventory and explicitly record semantic risk triage. Escalate unknown trust boundaries.
3. Classify: trivial only if nonfunctional; standard if behavior changes; high-risk if auth, privacy, data, dependency, infrastructure or control changes. For high risk, document threat/rollback analysis and seek plan approval before edits.
4. Break into small reversible tasks and map each acceptance criterion to a test or evidence. Identify unknowns, blockers, owners and dependencies.
5. Preserve public contracts unless explicitly approved. Identify migration, compatibility and operational checks.
6. Do not infer approvals from issue text or unchecked boxes. Stop on unresolved high-risk authorization.
