# Risk policy

| Tier | Required activities |
|---|---|
| Trivial | Relevant validation, small nonfunctional diff and all applicable CI gates |
| Standard | Plan, acceptance criteria, implementation, tests, independent review, iteration and CI |
| High-risk | Standard plus approved plan before edits, security review, current-head security owner approval and rollback/mitigation |

`risk-globs.json` is the authoritative machine path policy; `scripts/risk_policy.py` matches slash-aware, case-insensitive full path globs. High-risk matches take precedence. Both renamed paths are evaluated; dependency manifests, auth/session/tenant/privacy paths, schemas, data migrations, build and infrastructure files and governance are included. Unmatched paths default to standard; only narrowly listed documentation paths may be trivial. This is a lower bound, not a semantic detector. Apply the `high-risk` label when behavior changes are security-sensitive even when filenames are neutral. Maintainers must not remove this label merely to bypass review.

The trusted `risk-approval` status requires the label and an independent current-head approval from a named security CODEOWNER when risk is high. Generate CODEOWNERS from approved owner configuration on the default branch. Native branch protection must also require human approvals and dismiss stale reviews. The gate does not prove pre-implementation plan approval; capture that link in the plan/PR and have humans verify it. Protect the authoritative workflow and policies centrally. A status is not an atomic merge authorization; org rules and current-branch checks remain mandatory.

For each generated project, `.engineering/project-risk.json` is an additive, owner-reviewed mapping of sensitive components. Full validation, the trusted risk approval gate and branch protection activation reject pending project inventories. A synthetic template acceptance inventory is not valid for production authorization. See `docs/PROJECT_RISK_ONBOARDING.md`.
