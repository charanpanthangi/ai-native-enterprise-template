"""V4 risk onboarding and trusted remote-gate regression tests (no network)."""

import copy
import datetime
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import configure_risk
import risk_approval
import risk_policy
import setup
import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]


def inventory():
    return {
        "version": 1,
        "scope": "project",
        "status": "reviewed",
        "reviewed_by": "sec-user",
        "reviewed_on": datetime.date.today().isoformat(),
        "categories": {
            name: {"globs": [], "rationale": "Synthetic test category"}
            for name in risk_policy.CATEGORIES
        },
    }


class InventoryTests(unittest.TestCase):
    def test_new_probe_paths(self):
        paths = [
            "middleware/jwt.py",
            "lib/passwords.py",
            "handlers/transfer_funds.py",
            "api/admin.py",
            "services/user_roles.py",
            "webhooks/stripe.py",
            "export/user_data.py",
            "utils/hash.py",
            "UserAuthFilter.java",
            "requirements/prod.txt",
        ]
        fixture = json.loads(
            (ROOT / "evals/fixtures/neutral-starter-risk.json").read_text()
        )
        with patch.object(risk_policy, "read_inventory", return_value=fixture):
            for path in paths:
                with self.subTest(path=path):
                    self.assertEqual(risk_policy.classify([path]), "high-risk")
            self.assertEqual(risk_policy.classify(["docs/authors.md"]), "trivial")
            self.assertEqual(risk_policy.classify(["author_list.py"]), "standard")

    def test_additive_project_paths_and_codeowners(self):
        data = inventory()
        data["categories"]["critical_business_logic"]["globs"] = ["src/orders/**"]
        with patch.object(risk_policy, "read_inventory", return_value=inventory()):
            self.assertEqual(
                risk_policy.classify(["src/orders/compute.py"]), "standard"
            )
        with patch.object(risk_policy, "read_inventory", return_value=data):
            self.assertEqual(
                risk_policy.classify(["src/orders/compute.py"]), "high-risk"
            )
            self.assertEqual(risk_policy.classify(["src/login.py"]), "high-risk")
            owners = {
                "engineering_codeowners": ["eng-user"],
                "security_reviewers": ["sec-user"],
            }
            self.assertIn(
                "src/orders/** @sec-user", risk_approval.codeowners_text(owners)
            )

    def test_invalid_inventory_rejected(self):
        for invalid in ("../src/**", "/src/**", "src/[ab].py", "src/ /bad"):
            data = inventory()
            data["categories"]["identity_access"]["globs"] = [invalid]
            with self.subTest(glob=invalid), self.assertRaises(ValueError):
                risk_policy.validate_inventory(data, require_reviewed=True)
        data = inventory()
        data["categories"].pop("identity_access")
        with self.assertRaises(ValueError):
            risk_policy.validate_inventory(data, require_reviewed=True)
        data = inventory()
        data["categories"]["identity_access"]["rationale"] = ""
        with self.assertRaises(ValueError):
            risk_policy.validate_inventory(data, require_reviewed=True)

    def test_pending_blocks_configured_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / ".engineering").mkdir()
            profile = root / ".engineering/project-profile.json"
            profile.write_text('{"profile":"python"}')
            data = inventory()
            data["status"] = "pending"
            target = root / risk_policy.INVENTORY
            target.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "pending"):
                risk_policy.require_project_inventory(root)
            profile.write_text('{"profile":"unconfigured"}')
            risk_policy.require_project_inventory(root)

    def test_explicit_install_and_fixture_separation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / ".engineering").mkdir()
            (root / ".engineering/project-profile.json").write_text('{"profile":"go"}')
            (root / ".engineering/review-owners.json").write_text(
                json.dumps({"security_reviewers": ["sec-user"]})
            )
            source = root / "review.json"
            source.write_text(json.dumps(inventory()))
            configure_risk.configure(source, root)
            risk_policy.require_project_inventory(root)
            data = inventory()
            data["scope"] = "template-test"
            source.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "Synthetic"):
                configure_risk.configure(source, root)
            configure_risk.configure(source, root, allow_fixture=True)
            with self.assertRaisesRegex(ValueError, "Synthetic"):
                risk_policy.require_project_inventory(root)
            risk_policy.require_project_inventory(root, allow_fixture=True)

    def test_invalid_review_date_or_reviewer(self):
        for field, value in (("reviewed_by", ""), ("reviewed_on", "2099-01-01")):
            data = inventory()
            data[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                risk_policy.validate_inventory(data, require_reviewed=True)


class RemoteGateTests(unittest.TestCase):
    def setUp(self):
        self.head = "a" * 40
        self.base = "b" * 40
        self.config = {
            "engineering_codeowners": ["eng-user"],
            "security_reviewers": ["sec-user"],
        }
        self.pr = {
            "head": {"sha": self.head},
            "base": {"sha": self.base},
            "user": {"login": "author-user"},
            "changed_files": 1,
            "labels": [{"name": "high-risk"}],
            "body": "Semantic risk: standard\nSemantic rationale: Synthetic fixture for approval tests.",
        }
        self.files = [{"filename": "src/login.py", "status": "modified"}]
        self.reviews = [
            {
                "id": 1,
                "submitted_at": "2026-01-01T00:00:00Z",
                "state": "APPROVED",
                "commit_id": self.head,
                "user": {"login": "sec-user", "type": "User"},
            }
        ]

    def run_gate(self, *, permission="write", changed=False, review_changed=False):
        current = copy.deepcopy(self.pr)
        if changed:
            current["head"]["sha"] = "c" * 40
        new_reviews = [] if review_changed else self.reviews
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / ".github").mkdir()
            (root / ".github/CODEOWNERS").write_text(
                risk_approval.codeowners_text(self.config)
            )
            responses = [
                json.dumps(self.pr),
                json.dumps({"permission": permission}),
                json.dumps(current),
            ]
            with (
                patch.object(risk_approval, "ROOT", root),
                patch.object(risk_approval, "require_project_inventory"),
                patch.object(risk_approval, "gh", side_effect=responses),
                patch.object(
                    risk_approval,
                    "paginated",
                    side_effect=[self.files, self.reviews, new_reviews],
                ),
                patch.object(
                    risk_approval.subprocess, "check_output", return_value=self.base
                ),
                patch.object(risk_approval, "post_status") as status,
            ):
                error = None
                try:
                    risk_approval.check_remote("owner/repo", 1, self.config)
                except ValueError as exc:
                    error = exc
                return error, [call.args[2] for call in status.call_args_list]

    def test_remote_success(self):
        error, states = self.run_gate()
        self.assertIsNone(error)
        self.assertEqual(states, ["pending", "success"])

    def test_remote_low_permission(self):
        error, states = self.run_gate(permission="read")
        self.assertIn("write access", str(error))
        self.assertEqual(states, ["pending", "failure"])

    def test_remote_head_changed(self):
        error, states = self.run_gate(changed=True)
        self.assertIn("PR changed", str(error))
        self.assertEqual(states, ["pending", "failure"])

    def test_remote_review_changed(self):
        error, states = self.run_gate(review_changed=True)
        self.assertIn("Reviews changed", str(error))
        self.assertEqual(states, ["pending", "failure"])


class FullGateTests(unittest.TestCase):
    def test_pending_inventory_stops_full_validation_and_fixture_is_not_release(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            engineering = root / ".engineering"
            (engineering / "profiles").mkdir(parents=True)
            (engineering / "project-profile.json").write_text('{"profile":"go"}')
            (engineering / "starter-initialized").write_text("go\n")
            (engineering / "quality-policy.json").write_text(
                json.dumps(
                    {"required": list(validate.GATES), "command_timeout_seconds": 5}
                )
            )
            commands = [[sys.executable, "-c", "pass"]]
            (engineering / "profiles/go.json").write_text(
                json.dumps({name: commands for name in validate.GATES})
            )
            data = inventory()
            data["status"] = "pending"
            target = root / risk_policy.INVENTORY
            target.write_text(json.dumps(data))
            with (
                patch.object(validate, "ROOT", root),
                patch.object(sys, "argv", ["validate", "all"]),
                patch.object(validate, "run") as run,
            ):
                with self.assertRaises(SystemExit):
                    validate.main()
                run.assert_not_called()
            data["status"] = "reviewed"
            data["scope"] = "template-test"
            target.write_text(json.dumps(data))
            with (
                patch.object(validate, "ROOT", root),
                patch.object(sys, "argv", ["validate", "all", "--template-test"]),
                patch.object(validate, "fingerprint", return_value="synthetic"),
                patch.object(validate, "run", return_value={"status": "passed"}),
            ):
                self.assertEqual(validate.main(), 0)
            evidence = json.loads(next((root / ".evidence").glob("*.json")).read_text())
            self.assertTrue(evidence["synthetic_template_test"])
            self.assertFalse(evidence["all_required_gates_passed"])


class SignatureTests(unittest.TestCase):
    def test_signature_failure_propagates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            cert, sig = root / "cert", root / "sig"
            cert.touch()
            sig.touch()
            with patch.object(
                setup, "run", side_effect=subprocess.CalledProcessError(1, "cosign")
            ) as run:
                with self.assertRaises(subprocess.CalledProcessError):
                    setup.verify_trivy_signature(b"fixture", cert, sig)
                args = run.call_args.args
                self.assertEqual(args[:2], ("cosign", "verify-blob"))
                self.assertIn(setup.TRIVY_IDENTITY, args)
                self.assertIn("https://token.actions.githubusercontent.com", args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
