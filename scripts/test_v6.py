"""Regression tests for lock preparation and image pin verification."""

import hashlib
import json
import runpy
import tempfile
import sys
import unittest
from unittest.mock import patch

import lock_dependencies as locks
import verify_image_pins as images


class LockPreparationTests(unittest.TestCase):
    def test_exact_uv_version(self):
        with patch.object(locks.subprocess, "run") as run:
            run.return_value.stdout = "uv 0.10.0 (build metadata)\n"
            locks.require_uv_version()
            run.return_value.stdout = "uv 0.11.32\n"
            with self.assertRaisesRegex(ValueError, "requires uv 0.10.0"):
                locks.require_uv_version()
            run.return_value.stdout = "uv 0.10.01\n"
            with self.assertRaises(ValueError):
                locks.require_uv_version()

    def test_wrong_version_stops_before_resolution(self):
        with (
            patch.object(locks.sys, "version_info", (3, 12)),
            patch.object(locks.platform, "system", return_value="Linux"),
            patch.object(locks.platform, "machine", return_value="x86_64"),
            patch.object(locks.subprocess, "run") as run,
        ):
            run.return_value.stdout = "uv 0.11.32\n"
            with self.assertRaises(ValueError):
                locks.generate()
            run.assert_called_once()

    def test_cli_missing_lock_has_no_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = locks.Path(directory) / "common-core.txt"
            with self.assertRaisesRegex(ValueError, "review and commit the locks"):
                locks.require_python_lock(missing)

    def test_setup_reports_expected_failure_without_traceback(self):
        # Run the CLI entry point with a simulated supported runtime, but never
        # allow actual setup or package installation.
        with (
            patch.object(sys, "version_info", (3, 12)),
            patch.object(sys, "argv", ["setup.py", "--profile", "python"]),
            patch.object(
                locks,
                "require_python_lock",
                side_effect=ValueError("Missing reviewed locks"),
            ),
        ):
            with self.assertRaisesRegex(
                SystemExit, "Setup failed: Missing reviewed locks"
            ):
                runpy.run_path(
                    str(locks.ROOT / "scripts/setup.py"), run_name="__main__"
                )


class ImagePinTests(unittest.TestCase):
    def test_manifest_and_pull(self):
        raw = b'{"schemaVersion":2,"manifests":[{"platform":{"os":"linux","architecture":"amd64"}}]}'
        reference = "example.invalid/image@sha256:" + hashlib.sha256(raw).hexdigest()
        image = json.dumps([{"Os": "linux", "Architecture": "amd64", "Id": "fixture"}])
        with patch.object(images, "docker", side_effect=[raw, b"", image.encode()]):
            result = images.verify(reference)
        self.assertEqual(result["manifest_kind"], "index")

    def test_digest_mismatch_prevents_pull(self):
        with patch.object(images, "docker", return_value=b"{}") as run:
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                images.verify("example.invalid/image@sha256:" + "0" * 64)
            run.assert_called_once()

    def test_wrong_platform_rejected(self):
        raw = b'{"manifests":[{"platform":{"os":"linux","architecture":"arm64"}}]}'
        reference = "example.invalid/image@sha256:" + hashlib.sha256(raw).hexdigest()
        with patch.object(images, "docker", return_value=raw) as run:
            with self.assertRaisesRegex(ValueError, "No Linux/amd64"):
                images.verify(reference)
            run.assert_called_once()

    def test_all_template_images_declared(self):
        self.assertEqual(len(images.references(images.ROOT)), 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
