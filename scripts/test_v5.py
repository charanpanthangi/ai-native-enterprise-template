"""Regression tests for explicit triage, provider boundaries and dependency pins."""

import io
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import lock_dependencies as locks
import pr_review_ci as pr_review
import review_diff
import risk_approval
import risk_policy
from test_v4 import inventory

ROOT = pathlib.Path(__file__).resolve().parents[1]


class RiskTests(unittest.TestCase):
    def test_encryption_variants(self):
        for path in (
            "src/encrypt.py",
            "src/decrypt.py",
            "lib/cipher/a.py",
            "src/hmac.py",
            "src/request_signing.py",
            "src/api-signature.js",
        ):
            with self.subTest(path=path):
                self.assertEqual(risk_policy.classify([path]), "high-risk")
        self.assertEqual(risk_policy.classify(["docs/authors.md"]), "trivial")

    def test_inventory_reviewer_allowlist(self):
        data = inventory()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / ".engineering").mkdir()
            owners = root / ".engineering/review-owners.json"
            owners.write_text(json.dumps({"security_reviewers": ["other-user"]}))
            with self.assertRaisesRegex(ValueError, "configured security owner"):
                risk_policy.require_named_reviewer(data, root)
            owners.write_text(json.dumps({"security_reviewers": ["SEC-USER"]}))
            risk_policy.require_named_reviewer(data, root)
            owners.write_text('{"security_reviewers": []}')
            with self.assertRaises(ValueError):
                risk_policy.require_named_reviewer(data, root)

    def test_semantic_escalation_without_keyword(self):
        pr = {
            "head": {"sha": "a" * 40},
            "user": {"login": "author-user"},
            "changed_files": 1,
            "labels": [],
            "body": "Semantic risk: high-risk\nSemantic rationale: A critical business rule changed.",
        }
        config = {
            "security_reviewers": ["sec-user"],
            "engineering_codeowners": ["eng-user"],
        }
        files = [{"filename": "src/calculation.py"}]
        owners = risk_approval.codeowners_text(config)
        with self.assertRaisesRegex(ValueError, "label"):
            risk_approval.evaluate(pr, files, [], config, owners)
        pr["labels"] = [{"name": "high-risk"}]
        with self.assertRaisesRegex(ValueError, "approval"):
            risk_approval.evaluate(pr, files, [], config, owners)

    def test_triage_missing_placeholder_and_duplicate(self):
        for body in (
            "",
            "Semantic risk: <high-risk|standard|trivial>",
            "Semantic risk: standard\nSemantic rationale: <fill this in>",
            "Semantic risk: standard\nSemantic risk: high-risk\nSemantic rationale: A lengthy synthetic rationale.",
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                risk_approval.semantic_triage(body)


class ProviderTests(unittest.TestCase):
    def config(self, **values):
        return {
            "AI_DATA_EGRESS_APPROVED": "true",
            "REVIEW_PROVIDER": "openai-compatible",
            "REVIEW_ENDPOINT": "https://approved.example.invalid/v1/chat/completions",
            "REVIEW_API_KEY": "synthetic",
            "REVIEW_MODEL": "test-model",
            **values,
        }

    def test_configured_provider_uses_exact_endpoint(self):
        payload = {
            "id": "synthetic-response",
            "choices": [
                {"finish_reason": "stop", "message": {"content": '{"findings": []}'}}
            ],
        }
        with (
            patch.dict(review_diff.os.environ, self.config(), clear=True),
            patch.object(review_diff.urllib.request, "build_opener") as builder,
        ):
            builder.return_value.open.return_value = io.BytesIO(
                json.dumps(payload).encode()
            )
            result, rid = review_diff.request_model(
                "instructions", "synthetic diff", {}
            )
            self.assertEqual(result, {"findings": []})
            self.assertEqual(rid, "synthetic-response")
            req = builder.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, self.config()["REVIEW_ENDPOINT"])
            body = json.loads(req.data)
            self.assertNotIn("tools", body)
            self.assertEqual(body["messages"][1]["content"], "synthetic diff")

    def test_egress_and_invalid_endpoint_reject_before_request(self):
        for values in (
            self.config(AI_DATA_EGRESS_APPROVED="false"),
            self.config(REVIEW_ENDPOINT="http://example.invalid/chat/completions"),
            self.config(REVIEW_PROVIDER="unknown"),
            self.config(
                REVIEW_ENDPOINT="https://user:password@example.invalid/chat/completions"
            ),
        ):
            with (
                patch.dict(review_diff.os.environ, values, clear=True),
                patch.object(review_diff.urllib.request, "build_opener") as builder,
            ):
                with self.assertRaises((ValueError, RuntimeError)):
                    review_diff.request_model("i", "p", {})
                builder.assert_not_called()

    def test_redirect_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "redirects"):
            review_diff.NoRedirect().redirect_request(
                None, None, 302, "", {}, "https://other.invalid"
            )

    def test_response_truncation_and_refusal(self):
        for choice in (
            {"finish_reason": "length", "message": {"content": "{}"}},
            {"finish_reason": "stop", "message": {"refusal": "no"}},
        ):
            with (
                patch.dict(review_diff.os.environ, self.config(), clear=True),
                patch.object(review_diff.urllib.request, "build_opener") as builder,
            ):
                builder.return_value.open.return_value = io.BytesIO(
                    json.dumps({"choices": [choice]}).encode()
                )
                with self.assertRaises(RuntimeError):
                    review_diff.request_model("i", "p", {})


class DiffTests(unittest.TestCase):
    def fixture(self):
        return {
            "filename": "src/a.py",
            "status": "modified",
            "additions": 1,
            "deletions": 1,
            "patch": "@@ -1,2 +1,2 @@\n context\n-old\n+new",
        }

    def test_complete_patch(self):
        data = json.loads(pr_review.complete_review_input([self.fixture()], 1))
        self.assertEqual(data[0]["file"], "src/a.py")

    def test_truncated_hunk_and_missing_file(self):
        item = self.fixture()
        item["patch"] = "@@ -1,2 +1,2 @@\n-old\n+new"
        with self.assertRaises(ValueError):
            pr_review.complete_review_input([item], 1)
        with self.assertRaises(ValueError):
            pr_review.complete_review_input([self.fixture()], 2)

    def test_wrong_totals_and_oversized(self):
        item = self.fixture()
        item["additions"] = 2
        with self.assertRaises(ValueError):
            pr_review.complete_review_input([item], 1)
        item = self.fixture()
        item["patch"] += "x" * 100000
        with self.assertRaisesRegex(ValueError, "Oversized"):
            pr_review.complete_review_input([item], 1)


class LockTests(unittest.TestCase):
    def test_missing_hash_lock_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "lock.txt"
            with self.assertRaises(ValueError):
                locks.require_python_lock(path)
            path.write_text("foo==1.0\n")
            with self.assertRaises(ValueError):
                locks.require_python_lock(path)

    def test_starter_npm_lock_structures(self):
        for profile in ("javascript", "typescript"):
            self.assertTrue(
                locks.require_node_lock(ROOT / "starters" / profile).is_file()
            )

    def test_image_digest_reference_syntax(self):
        import re

        for path in ROOT.glob("starters/*/Dockerfile"):
            for line in path.read_text().splitlines():
                if line.startswith("FROM "):
                    self.assertRegex(line, r"@sha256:[a-f0-9]{64}(?:\s|$)")
        pins = json.loads((ROOT / ".engineering/image-pins.json").read_text())
        for spec in pins.values():
            self.assertIsNotNone(re.fullmatch(r"sha256:[a-f0-9]{64}", spec["digest"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
