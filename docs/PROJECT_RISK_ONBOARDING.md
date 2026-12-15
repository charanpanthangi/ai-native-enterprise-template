# First-run project risk inventory

A path heuristic is not semantic analysis. Before enabling protected delivery of a generated project, a human engineering/security owner must map its sensitive components. The template baseline in `.engineering/risk-globs.json` is additive and cannot be disabled by this inventory. The project-specific inventory is `.engineering/project-risk.json` and is preserved by Copier updates.

## Required onboarding

1. Configure `.engineering/review-owners.json` with real authorized security and engineering GitHub logins. Generate a starter using `./scripts/setup --profile <profile> --name <project>` (or Copier). Core-only installation and individual/core checks may be used for local development while onboarding is pending. Setup prints the pending action.
2. Review the application's architecture, requirements, data flows and dependency/build paths. Edit `.engineering/project-risk.json`. For **every** category supply slash-aware relative globs and a rationale. If a category truly does not apply, keep the list empty and explain why. Use conservative directory scopes: for example, `src/orders/**`, `middleware/**`, or `export/**`. Include business-critical files with neutral names, not just security keywords.
3. Have the accountable human owner review the mapping; record their GitHub login from the configured `security_reviewers` list in `reviewed_by`, a YYYY-MM-DD date in `reviewed_on`, and set `status` to `reviewed`. The login must match an allowed security reviewer. This is an attestation field, not authentication or evidence of human approval by itself. Before initial protected setup, obtain a named security owner's actual signed-off approval (e.g. a recorded signed commit or an approved onboarding ticket). Do not grant yourself ownership and self-attest. Subsequent inventory changes must be reviewed through the protected high-risk PR workflow. Do not let an agent invent it.
4. Run `python3 scripts/configure_risk.py` to check the edited file (or `python3 scripts/configure_risk.py --from-file /absolute/path/to/reviewed.json` to install a reviewed JSON). Check the output and commit the mapping through the authorized initial setup or a protected, high-risk PR.
5. Configure real engineering and security owner logins, regenerate CODEOWNERS using `python3 scripts/risk_approval.py --generate-codeowners`, and follow `GOVERNANCE.md`. Run `./scripts/validate all` after tool installation and complete the hosted acceptance tests.

## Enforcement

- `validate all` blocks a configured project with a pending/missing/invalid inventory. The protected GitHub risk gate and branch-protection activation script also require a reviewed project inventory. Setup does not falsely certify risk review just by installing tools.
- Classification and CODEOWNERS generation combine baseline and project globs. High-risk wins over trivial; both old and new paths of renamed files are considered by the trusted approval gate. Use the high-risk PR label for any semantic risk missed by paths.
- Protect the inventory, owners, workflows and baseline policy from unauthorized changes. A PR changing the inventory itself is high-risk. The trusted approval workflow reads only the trusted base mapping, not a proposed mapping from the PR.
- Update the inventory when features, file paths, data classification or trust boundaries change. Inspect the corresponding ADR and PR, and regenerate CODEOWNERS. Avoid broad exclusions. A genuinely unknown component should be escalated conservatively.
- Neutral template CI uses a **synthetic** inventory and explicit `--template-test`; it exercises the full command suite but marks evidence `synthetic_template_test: true` and `all_required_gates_passed: false` so it cannot authorize an application release. Never install this fixture in a real project. The normal trusted approval gate rejects the fixture scope.

## Example category

```json
"critical_business_logic": {
  "globs": ["src/orders/**", "services/eligibility.py"],
  "rationale": "Order fulfillment and eligibility decisions affect contractual obligations."
}
```

This is an example, not an approved inventory for your project. Path policy still cannot prove code semantics. Independent human review remains required.
