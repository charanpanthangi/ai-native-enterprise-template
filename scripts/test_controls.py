"""Regression tests of control logic; synthetic fixtures do not certify external services."""

import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import agent_checkpoint as ac
import check_pr as pr
import iteration as it
import review_diff as rev
import risk_policy
import validate as v

R = pathlib.Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.check_output(
        ["git", *args],
        cwd=root,
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()


def init(root):
    git(root, "init", "-q")
    git(root, "config", "user.name", "Control Tests")
    git(root, "config", "user.email", "test@example.invalid")


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-qm", "test snapshot")
    return git(root, "rev-parse", "HEAD")


class Controls(unittest.TestCase):
    def setUp(self):
        fixture = json.loads(
            (R / "evals/fixtures/neutral-starter-risk.json").read_text()
        )
        patcher = patch.object(risk_policy, "read_inventory", return_value=fixture)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_missing(self):
        self.assertEqual(v.run(["missing-tool-abcdef"], 1)["exit_code"], 127)

    def test_fail(self):
        self.assertEqual(
            v.run([sys.executable, "-c", "raise SystemExit(3)"], 2)["exit_code"],
            3,
        )

    def test_pass(self):
        self.assertEqual(v.run([sys.executable, "-c", "pass"], 2)["status"], "passed")

    def test_timeout(self):
        self.assertEqual(
            v.run(
                [sys.executable, "-c", "import time;time.sleep(2)"],
                0.1,
            )["exit_code"],
            124,
        )

    def test_invalid_commands(self):
        for x in (None, [], [[]], "true", [[""]], [[42]]):
            self.assertFalse(v.valid_commands(x))
        self.assertTrue(v.valid_commands([["echo", "ok"]]))

    def test_fingerprint_mutation_and_deletion(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            init(root)
            f = root / "code"
            f.write_text("a")
            commit(root)
            with patch.object(v, "ROOT", root):
                old = v.fingerprint()
                f.write_text("b")
                self.assertNotEqual(old, v.fingerprint())
                f.unlink()
                self.assertNotEqual(old, v.fingerprint())

    def test_review_blocking_and_incomplete(self):
        good = {"findings": [], "coverage_complete": True, "limitations": []}
        self.assertTrue(rev.gate(good))
        self.assertFalse(rev.gate({**good, "coverage_complete": False}))
        self.assertFalse(rev.gate({**good, "limitations": ["missing context"]}))
        self.assertFalse(
            rev.gate(
                {
                    **good,
                    "findings": [
                        {
                            "severity": "high",
                            "file": "x",
                            "line": 1,
                            "message": "bug",
                            "recommendation": "fix",
                        }
                    ],
                }
            )
        )
        self.assertFalse(rev.gate({**good, "findings": [{}]}))

    def test_risk_classifier(self):
        self.assertEqual(pr.classify(["README.md"]), "trivial")
        self.assertEqual(pr.classify(["src/a.py"]), "standard")
        self.assertEqual(pr.classify(["AGENTS.md"]), "high-risk")
        self.assertEqual(pr.classify(["src/auth.py"]), "high-risk")

    def test_pr_traceability(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            init(root)
            (root / "docs/iterations").mkdir(parents=True)
            (root / "docs/REQUIREMENTS.md").write_text("REQ-X")
            (root / "code.py").write_text("a")
            base = commit(root)
            (root / "code.py").write_text("b")
            (root / "docs/iterations/abc.json").write_text(
                json.dumps({"kind": "manual"})
            )
            head = commit(root)
            event = {
                "pull_request": {
                    "number": 1,
                    "base": {"sha": base},
                    "head": {"sha": head},
                    "title": "fix: change behavior",
                    "body": "REQ-X\nSemantic risk: standard\nSemantic rationale: No trust boundary changes in this fixture.",
                }
            }
            with patch.object(pr, "R", root):
                self.assertEqual(pr.check(event)["risk"], "standard")
                event["pull_request"]["body"] = "REQ-WRONG"
                with self.assertRaises(ValueError):
                    pr.check(event)

    def test_checkpoint_no_transcript_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            init(root)
            (root / ".gitignore").write_text(".evidence/\n")
            (root / "code").write_text("a")
            commit(root)
            dest = root / "docs/iterations"
            payload = {
                "session_id": "sensitive-session-id",
                "hook_event_name": "SessionStart",
                "transcript_path": "/must/not/read",
                "last_assistant_message": "private message",
            }
            with (
                patch.object(
                    it,
                    "R",
                    root,
                ),
                patch.object(it, "D", dest),
                patch.object(ac, "R", root),
            ):
                self.assertIsNone(ac.checkpoint(payload))
                payload["hook_event_name"] = "Stop"
                self.assertIsNone(ac.checkpoint(payload))
                (root / "code").write_text("b")
                f = ac.checkpoint(payload)
                self.assertIsNotNone(f)
                self.assertIsNone(ac.checkpoint(payload))
                data = f.read_text()
                self.assertNotIn("private message", data)
                self.assertNotIn("sensitive-session-id", data)
                self.assertIn(hashlib.sha256(b"sensitive-session-id").hexdigest(), data)

    def test_iteration_ids_unique(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            init(root)
            (root / "file").write_text("a")
            commit(root)
            with (
                patch.object(
                    it,
                    "R",
                    root,
                ),
                patch.object(it, "D", root / "docs/iterations"),
            ):
                a = it.record("REQ-X", "summary")
                b = it.record("REQ-X", "summary")
                self.assertNotEqual(a, b)

    def test_eval(self):
        subprocess.run(
            [sys.executable, str(R / "evals/run_all.py")],
            check=True,
            timeout=30,
        )

    def test_full_validator_does_not_accept_partial_or_source_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            init(root)
            (root / ".engineering/profiles").mkdir(parents=True)
            (root / ".evidence").mkdir()
            (root / ".gitignore").write_text(".evidence/\n")
            (root / ".engineering/starter-initialized").write_text("go\n")
            (root / ".engineering/project-profile.json").write_text('{"profile":"go"}')
            (root / ".engineering/quality-policy.json").write_text(
                json.dumps(
                    {
                        "required": list(v.GATES),
                        "command_timeout_seconds": 5,
                    }
                )
            )
            p = root / ".engineering/profiles/go.json"
            p.write_text(json.dumps({"lint": [[sys.executable, "-c", "pass"]]}))
            commit(root)
            with (
                patch.object(
                    v,
                    "ROOT",
                    root,
                ),
                patch.object(sys, "argv", ["validate", "lint"]),
            ):
                self.assertEqual(v.main(), 0)
            data = json.loads(
                next((root / ".evidence").glob("validation-*.json")).read_text()
            )
            self.assertFalse(data["all_required_gates_passed"])
            p.write_text(
                json.dumps(
                    {
                        "lint": [
                            [
                                sys.executable,
                                "-c",
                                'open("mutated", "w").write("x")',
                            ]
                        ]
                    }
                )
            )
            with (
                patch.object(
                    v,
                    "ROOT",
                    root,
                ),
                patch.object(sys, "argv", ["validate", "lint"]),
            ):
                self.assertEqual(v.main(), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
