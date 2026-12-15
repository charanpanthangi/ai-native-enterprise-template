# AI-Native Enterprise Repository

Reusable engineering and AI-agent template, independent of application language. This repository contains no business application. It provides five neutral starters, twelve portable skills, risk-based development, Git-backed project memory, deterministic quality gates, independent AI review, template updates and controlled releases.

## Quick start (from this ZIP)

Use Linux x86_64, or the supplied devcontainer on a supported Docker host. Install Git, Python 3.12 (required tooling runtime for every language profile), and the selected runtime: Node 22+, JDK 21/Maven 3.9+, or Go 1.23+. Network access to approved registries and scanner databases is required. Tool installation is explicit; review the version manifest and scripts before running them.

```sh
git init -b main
# The template maintainer must commit resolved dependency locks first.
python3 scripts/lock_dependencies.py
./scripts/setup --profile python --name my-service
# Configure real security owners in .engineering/review-owners.json first.
# A security owner reviews the project-risk.json mapping and signs off.
python3 scripts/configure_risk.py
git add .
git commit -m "chore: initialize project"
./scripts/validate all
.venv/bin/pre-commit install
```

Choose `python`, `javascript`, `typescript`, `java` or `go`; add `--containerized` to include a Dockerfile and require image scanning. The neutral starter contains a tiny identity function and test, not business logic. `setup` generates starter files only once, refuses cross-profile overwrites, provisions tool dependencies and downloads scanner binaries verified against committed archive hashes. It does not install your selected language runtime, activate credentials, or change GitHub settings. `bootstrap.py` generates files without downloading tools; `setup --core-only` is a development-only subset and cannot produce a full passing security gate. Re-run setup after changes to dependency manifests. Containerized starters are examples, not production deployment definitions. Verify the published base-image digest references by pulling and scanning them; set app entrypoints and runtime configuration before deployment.

If you are maintaining the reusable template itself, keep the project profile unconfigured and commit the template before publishing it as a tagged Git repository. The quality workflow tests the five profiles on separate clean checkouts.

## Copier: new projects and updates

Install Copier from the template's reviewed `common-core-copier.txt` hash lock in a separate virtual environment. Publish the trusted template Git repository and a version tag using the protected template-release workflow. Then:

```sh
copier copy --vcs-ref v1.0.0 <template-git-url> my-project
cd my-project
git init -b main
./scripts/setup
# Configure real security owners in .engineering/review-owners.json first.
# A security owner reviews the project-risk.json mapping and signs off.
python3 scripts/configure_risk.py
git add .
git commit -m "chore: initialize project"
./scripts/validate all
```

Copier prompts for name, language and containerization; `setup` uses the generated selection. On a clean update branch, run `copier update --vcs-ref <new-version-tag>`. Inspect every change, resolve conflicts, re-run setup and full CI, then open a PR. Keep `.copier-answers.yml` in Git. Bootstrap-created source is not overwritten on subsequent setup. `scripts/test_copier.py` exercises copy/update from a temporary tagged repository for all five profiles in network-enabled CI. Do not run Copier with unsafe execution on an untrusted template.

## One workflow

1. Read AGENTS.md, context, requirements and risk policy. Classify the change.
2. Use relevant skills; standard/high-risk changes need planning and independent review. High-risk changes also need prior owner approval and security review.
3. Implement the smallest change and tests; run `./scripts/validate <gate>` as needed.
4. Record a sanitized checkpoint and update context/ADRs where relevant.
5. Run full validation. Create a Conventional Commit PR with requirement IDs and evidence links.
6. Protected CI and independent review verify the exact change; human owners approve. Release is separate and authorized.

| Command | Purpose |
| --- | --- |
| `./scripts/setup` | Provision a configured project |
| `./scripts/validate all` | All eight mandatory gates; machine evidence in `.evidence/` |
| `./scripts/validate core` | All except security; explicitly not a release result |
| `./scripts/validate lint` | Single named gate; format, typecheck, test, coverage, build, security and docs are also available |
| `python3 scripts/check_template.py` | Skill/profile/policy structure and action pin syntax |
| `python3 scripts/check_config.py` | YAML/JSON/TOML/XML syntax (PyYAML required) |
| `python3 scripts/test_controls.py` | Original control regression suite |
| `python3 scripts/test_review_fixes.py` | Risk, approval, hash and egress regression suite |
| `python3 scripts/test_v4.py` | Inventory and trusted API regression suite |
| `python3 scripts/test_v5.py` | Semantic triage, provider, pin and diff regression suite |
| `python3 scripts/test_v6.py` | Lock preparation, setup failure and image verification regression suite |
| `python3 scripts/verify_image_pins.py` | Verify exact registry manifests and Linux/amd64 pulls (Docker and network required) |
| `python3 scripts/lock_dependencies.py` | Check committed dependency locks and container pin structure |
| `./scripts/format-tooling` | Explicit Ruff fix/format for repository tooling (review changes before committing) |
| `python3 scripts/test_instantiation.py` | Selected local acceptance gates; `--full` installs tools and runs all gates |
| `python3 scripts/test_copier.py` | Tagged copy/update integration (Copier required) |
| `python3 scripts/sync_skills.py --check` | Ensure canonical and Claude skill directories match |
| `python3 scripts/iteration.py dashboard` | Generate checkpoint and Git counts |
| `python3 evals/run_all.py` | Synthetic fixture/scorer self-tests; `--live` for actual model calls |

## GitHub activation and production

See [Governance](docs/GOVERNANCE.md), [security policy](.engineering/agent-security.md), [architecture](docs/ARCHITECTURE.md), [release checklist](docs/RELEASE_CHECKLIST.md) and [operations runbook](docs/runbooks/OPERATIONS.md). Set required branch checks, real CODEOWNERS, signed commits, protected environments and approved AI credentials. `scripts/configure_github.py` prints an example branch protection payload and can apply it only with explicit `--apply` and admin credentials. GitHub Actions is the supplied CI provider; no other CI is silently configured. No repository configuration can replace external permissions or a real security review.

The independent review workflow uses only the trusted base branch and PR diffs as untrusted data. A separate tool-free request to an approved OpenAI Responses or compatible HTTPS Chat Completions endpoint emits structured findings; blocking findings, incomplete review or errors fail the check. A human must still approve. Codex and Claude Code use shared skills and local lifecycle hooks (trust and version support required). Reviewers need organization approval before source code is sent to a model.

Release workflows package built artifacts, validate source fingerprints, generate and verify signed GitHub attestations, and publish versioned artifacts after human approval. Template releases require a successful full quality workflow on the exact commit. Actual deployment and rollback execution are service-specific and not automated blindly; use the verified previous release and the application runbook.

## Verification and limits

No generated project inherits a claim that validation passed. Run all mandatory checks against that project's exact commit. The template maintainer must first resolve the dependency lock inputs using `python3 scripts/lock_dependencies.py --generate` on an authorized Linux x86_64 host with Python 3.12, UV 0.10.0 and Node 22; review and commit the resulting hash locks. Normal setup never resolves new versions or silently substitutes dependencies. See [dependency locks](docs/DEPENDENCY_LOCKS.md), [model configuration](docs/MODEL_PROVIDER.md), and [hosted acceptance](docs/HOSTED_ACCEPTANCE.md).


## References

- https://agentskills.io/specification
- https://agents.md/
- https://learn.chatgpt.com/docs/hooks
- https://code.claude.com/docs/en/settings
- https://copier.readthedocs.io/en/stable/configuring/
- https://google.github.io/eng-practices/
- https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- https://slsa.dev/

