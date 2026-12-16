"""Regression cases for V2 review defects. No network calls or live model claims."""

import hashlib
import json
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import review_diff
import risk_approval
import risk_policy
import setup


class BaselineCase(unittest.TestCase):
    def setUp(self):
        path = risk_policy.ROOT / "evals/fixtures/neutral-starter-risk.json"
        fixture = json.loads(path.read_text())
        patcher = patch.object(risk_policy, "read_inventory", return_value=fixture)
        patcher.start()
        self.addCleanup(patcher.stop)


class RiskCases(BaselineCase):
    def test_reported_high_risk_paths(self):
        paths = [
            "src/login.py",
            "src/session/token.py",
            "src/iam/roles.py",
            "src/crypto/keys.py",
            "db/schema.sql",
            "src/billing/payment.py",
            "src/tenant/isolation.py",
            "package.json",
            "requirements.txt",
            "poetry.lock",
            "pnpm-lock.yaml",
            "go.sum",
            "build.gradle",
            "infra/main.tf",
            "k8s/deploy.yaml",
            "Makefile",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(risk_policy.classify([path]), "high-risk")

    def test_false_positive_and_mixed_paths(self):
        self.assertEqual(risk_policy.classify(["authors.md"]), "trivial")
        self.assertEqual(risk_policy.classify(["src/author_list.py"]), "standard")
        self.assertEqual(
            risk_policy.classify(["README.md", "src/login.py"]),
            "high-risk",
        )
        self.assertEqual(risk_policy.classify(["src/AUTH.py"]), "high-risk")
        self.assertEqual(risk_policy.classify(["docs/REQUIREMENTS.md"]), "high-risk")
        self.assertEqual(risk_policy.classify(["nested/package.json"]), "high-risk")
        self.assertEqual(risk_policy.classify(["src/authors.py"]), "standard")
        self.assertEqual(risk_policy.classify([]), "high-risk")
        self.assertEqual(risk_policy.classify(["../README.md"]), "high-risk")


class ApprovalCases(BaselineCase):
    def setUp(self):
        super().setUp()
        self.head = "a" * 40
        self.config = {
            "engineering_codeowners": ["eng-user"],
            "security_reviewers": ["sec-user"],
            "high_risk_label": "high-risk",
        }
        self.codeowners = risk_approval.codeowners_text(self.config)
        self.pr = {
            "head": {"sha": self.head},
            "user": {"login": "author-user"},
            "changed_files": 1,
            "labels": [{"name": "high-risk"}],
            "body": "Semantic risk: standard\nSemantic rationale: Synthetic fixture for approval tests.",
        }
        self.files = [{"filename": "src/login.py", "status": "modified"}]
        self.approval = {
            "id": 1,
            "submitted_at": "2026-01-01T00:00:00Z",
            "state": "APPROVED",
            "commit_id": self.head,
            "user": {"login": "sec-user", "type": "User"},
        }

    def evaluate(self, reviews):
        return risk_approval.evaluate(
            self.pr,
            self.files,
            reviews,
            self.config,
            self.codeowners,
        )

    def test_current_security_owner_passes(self):
        self.assertEqual(self.evaluate([self.approval]), ("high-risk", ["sec-user"]))

    def test_requires_label(self):
        self.pr["labels"] = []
        with self.assertRaisesRegex(ValueError, "label"):
            self.evaluate([self.approval])

    def test_missing_stale_or_non_security_approval(self):
        for reviews in (
            [],
            [{**self.approval, "commit_id": "b" * 40}],
            [{**self.approval, "user": {"login": "eng-user", "type": "User"}}],
        ):
            with (
                self.subTest(reviews=reviews),
                self.assertRaisesRegex(
                    ValueError,
                    "security CODEOWNER",
                ),
            ):
                self.evaluate(reviews)

    def test_rejection_and_dismissal_override_approval(self):
        for state in ("CHANGES_REQUESTED", "DISMISSED"):
            newer = {
                **self.approval,
                "id": 2,
                "state": state,
                "submitted_at": "2026-01-02T00:00:00Z",
            }
            with self.subTest(state=state), self.assertRaises(ValueError):
                self.evaluate([newer, self.approval])

    def test_comment_does_not_dismiss_approval(self):
        newer = {
            **self.approval,
            "id": 2,
            "state": "COMMENTED",
            "submitted_at": "2026-01-02T00:00:00Z",
        }
        self.assertEqual(self.evaluate([self.approval, newer])[0], "high-risk")

    def test_self_approval_and_bot_are_rejected(self):
        self.pr["user"]["login"] = "sec-user"
        with self.assertRaises(ValueError):
            self.evaluate([self.approval])
        self.pr["user"]["login"] = "author-user"
        with self.assertRaises(ValueError):
            self.evaluate(
                [
                    {
                        **self.approval,
                        "user": {"login": "sec-user", "type": "Bot"},
                    }
                ]
            )

    def test_rename_and_missing_metadata(self):
        self.files = [
            {
                "filename": "docs/README.md",
                "previous_filename": "src/login.py",
                "status": "renamed",
            }
        ]
        self.assertEqual(self.evaluate([self.approval])[0], "high-risk")
        self.files[0].pop("previous_filename")
        with self.assertRaisesRegex(ValueError, "rename"):
            self.evaluate([self.approval])

    def test_codeowners_must_be_generated_and_configured(self):
        self.codeowners = "* @eng-user\n"
        with self.assertRaisesRegex(ValueError, "CODEOWNERS"):
            self.evaluate([self.approval])
        self.config["security_reviewers"] = []
        with self.assertRaisesRegex(ValueError, "Configure"):
            self.evaluate([self.approval])

    def test_manual_semantic_escalation_and_standard(self):
        self.files = [{"filename": "src/service.py"}]
        self.assertEqual(self.evaluate([self.approval])[0], "high-risk")
        self.pr["labels"] = []
        self.assertEqual(self.evaluate([]), ("standard", []))

    def test_incomplete_file_list(self):
        self.pr["changed_files"] = 2
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.evaluate([self.approval])


class ProvenanceCases(unittest.TestCase):
    def test_pin_is_checked_before_extraction(self):
        payload = b"synthetic archive bytes"
        spec = {"asset": "test.tar.gz", "sha256": hashlib.sha256(payload).hexdigest()}
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            file = root / spec["asset"]
            file.write_bytes(payload)
            self.assertEqual(setup.verified_archive("test", spec, root), payload)
            file.write_bytes(b"tampered")
            with self.assertRaisesRegex(RuntimeError, "committed SHA-256"):
                setup.verified_archive("test", spec, root)
            with self.assertRaisesRegex(RuntimeError, "missing"):
                setup.verified_archive("test", {**spec, "sha256": ""}, root)

    def test_all_pins_are_present(self):
        specs = json.loads(
            (risk_policy.ROOT / ".engineering/tool-versions.json").read_text()
        )["binaries"]
        for spec in specs.values():
            self.assertRegex(spec["sha256"], "^[0-9a-f]{64}$")
            self.assertTrue(spec["pin_source"].startswith("https://"))

    def test_egress_requires_explicit_approval(self):
        with (
            patch.dict(
                os.environ,
                {
                    "AI_DATA_EGRESS_APPROVED": "false",
                    "OPENAI_API_KEY": "synthetic",
                    "REVIEW_MODEL": "synthetic",
                },
            ),
            patch.object(review_diff.urllib.request, "urlopen") as request,
        ):
            with self.assertRaisesRegex(RuntimeError, "egress"):
                review_diff.request_model("instruction", "sensitive diff", {})
            request.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
