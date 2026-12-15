# Disposable GitHub acceptance checklist

These checks are intentionally not marked passed. They require an authorized disposable repository, a network-enabled runner, two distinct human accounts with the appropriate access, and an approved AI environment. Do not put proprietary code or real secrets in the fixture. Use the organization-approved plan and permissions.

## 1. Tooling and scanner baseline

In a fresh extracted template on supported Linux x86_64 (or an approved devcontainer), install pinned Ruff with `python3.12 -m venv .venv` and `.venv/bin/pip install --require-hashes --only-binary=:all: -r .engineering/locks/ruff-only.txt`. Run `./scripts/format-tooling`, inspect and commit the resulting diff. Run `./scripts/format-tooling --check` and all four control suites. Resolve and commit the dependency locks before full setup (see DEPENDENCY_LOCKS.md). Do not relax the format gate to ship the repository.

Create a disposable Python project using the documented setup. Complete a real, human-reviewed project inventory even for the disposable project. If Trivy's release asset returns 404, obtain exact pinned archives from an approved mirror; do not substitute versions or hashes ad hoc. Follow `TOOL_PROVENANCE.md` for optional publisher-signature verification. Run `./scripts/validate all` and inspect machine evidence. Run the same fresh-project matrix with all five profiles and test Copier copy/update before tagging the template.

## 2. Trusted GitHub approval workflow

Configure real owners and generate CODEOWNERS, create the high-risk label, and enable protection with required checks per `GOVERNANCE.md`. Ensure the normal reviewer and security reviewer are different from the PR author and have the required access. Verify the platform's exact status names, required status source, approval count and ruleset scope. Test on the default branch only.

| Test | Expected outcome |
|---|---|
| Open a PR adding/modifying a fixture `middleware/jwt.py` or a mapped business path without the label | risk-approval failure |
| Add high-risk label, no security approval | Failure |
| Normal engineering reviewer approves | Failure unless that reviewer is an authorized security owner and other human rules still pass |
| Authorized independent security owner approves current head | risk-approval success, subject to other checks |
| Dismiss the approval or request changes | Review signal triggers recheck; risk status fails |
| Push a new commit without new approval | New head risk status fails |
| Remove the high-risk label | Failure |
| Rename a protected path to an innocuous path | Still high-risk |
| Change risk mapping/owners in PR to exempt itself | Trusted base policy still applies |
| Change base/head while gate is running | Failure or recheck; no stale success may authorize merge |
| Manually dispatch trusted risk-approval for the PR | Rechecks live API without executing PR content |

Inspect Actions logs and the commit status for each event, confirm fork/review event association, and record run URLs and commit SHAs. Check actual API permission behavior for the collaborator permission lookup. If a status is not refreshed after dismissal, do not enable merges: fix event wiring or use a centrally enforced required workflow and native review dismissal controls. This gate is not an atomic merge lock.

## 3. Live agent checks

Approve the model and source/skill data egress explicitly per organizational policy before creating the `ai-review` environment secrets/variables. Use only synthetic skill fixtures first. Run `python3 evals/run_all.py --live --out .evidence/skill-eval.json` with approved credentials, then test a skill-change PR. Inspect precision, recall, false positives and missed findings. The local scorer self-test is not evidence of live model quality. Exercise clean and seeded-defect independent review PRs as well. Confirm missing credentials and unapproved egress do not yield green review status.

## 4. Record actual results

Store authorized links to hosted CI runs, exact head SHAs, scanner versions, archive digests, approved signer results, review events and evaluation reports. Keep sensitive data out of committed artifacts. Complete release, attestation, and rollback verification only after all required gates pass. A local test pass or a synthetic CI fixture is not production acceptance.

## 5. Remaining integration acceptance

- Build the devcontainer and run actual Codex and Claude Code clients; approve only trusted local hooks. Exercise session start/end, verify sanitized checkpoint generation and no transcript/secret leakage.
- For each of the 12 skills, use a representative synthetic task and inspect actual client skill discovery, selection, output contract and permitted tool behavior. Have a senior engineer review canonical checklists and output templates.
- Check GitHub hosted `quality` jobs (controls, five validation profiles, copier, required); run release-please and edit the generated PR to add the required triage and traceability before approval. Test protected release artifacts, SBOM, signing/attestation verification, and rollback in a disposable target.
- Validate Copier copy, update, intentional conflicting edits and inventory preservation. For Java, inspect Maven Checkstyle, Spotless, JUnit and JaCoCo output; for JS/TS, inspect ESLint and Prettier.
- Verify all scanner binaries against exact pins and run the optional Trivy publisher signature check; record actual results outside the generated template.
