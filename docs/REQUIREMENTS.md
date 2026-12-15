# Requirements and traceability

| ID | Acceptance criterion | Evidence |
| --- | --- | --- |
| REQ-TEMPLATE-001 | Five selectable profiles can instantiate fresh projects without overwriting user source. | quality workflow and Copier integration test |
| REQ-TEMPLATE-002 | Required quality gates fail on missing, failed or changed-source checks. | validate and test_controls |
| REQ-TEMPLATE-003 | Independent review cannot execute PR code or approve blocking findings. | review workflow and tests |
| REQ-TEMPLATE-004 | Checkpoints are unique and sanitized; requirement IDs trace to PRs. | iteration and check_pr |
| REQ-TEMPLATE-005 | Releases package tested outputs with SBOM and verified signed provenance. | protected-release workflow |
| REQ-TEMPLATE-006 | Skill evaluations include all twelve canonical skills. | evals/run_all.py |

Add project-specific requirements with unique REQ identifiers, measurable acceptance criteria, test paths and relevant PRs. These criteria describe the intended controls; consult actual CI evidence for verified status.
