"""Provision exact direct tool versions; Linux x86_64 is the CI target."""

import argparse
import hashlib
import io
import json
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request

from bootstrap import bootstrap
from configure_risk import configure
from risk_policy import read_inventory, validate_inventory
from lock_dependencies import (
    lock_path,
    require_python_lock,
    require_node_lock,
    NODE_DIR,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
LOCK = json.loads((ROOT / ".engineering/tool-versions.json").read_text())
TRIVY_IDENTITY = r"^https://github\.com/aquasecurity/trivy/\.github/workflows/.+$"


def run(*cmd):
    subprocess.run(cmd, cwd=ROOT, check=True, timeout=1200)


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def verified_archive(name, spec, archive_dir=None):
    expected = spec.get("sha256", "")
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise RuntimeError(f"{name}: missing independently pinned archive SHA-256")
    asset = spec["asset"]
    if pathlib.PurePosixPath(asset).name != asset:
        raise ValueError("Invalid asset name")
    if archive_dir is not None:
        content = (archive_dir / asset).read_bytes()
    else:
        url = (
            f"https://github.com/{spec['repo']}/releases/download/"
            f"v{spec['version']}/{asset}"
        )
        try:
            content = fetch(url)
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(
                f"{name}: cannot download {url}: {exc}. Obtain the exact archive "
                "from an approved mirror and rerun with --archive-dir. "
                "No scanner is skipped."
            ) from exc
    if hashlib.sha256(content).hexdigest() != expected:
        raise RuntimeError(f"{name}: archive does not match committed SHA-256")
    return content


def verify_trivy_signature(content, certificate, signature):
    """Verify exact digest-checked bytes using the publisher's keyless identity."""
    certificate = certificate.resolve(strict=True)
    signature = signature.resolve(strict=True)
    with tempfile.TemporaryDirectory() as directory:
        archive = pathlib.Path(directory) / "trivy.tar.gz"
        archive.write_bytes(content)
        run(
            "cosign",
            "verify-blob",
            "--certificate",
            str(certificate),
            "--signature",
            str(signature),
            "--certificate-identity-regexp",
            TRIVY_IDENTITY,
            "--certificate-oidc-issuer",
            "https://token.actions.githubusercontent.com",
            str(archive),
        )


def download_binary(name, spec, archive_dir=None, *, trivy_signature=None):
    content = verified_archive(name, spec, archive_dir)
    if name == "trivy" and trivy_signature is not None:
        verify_trivy_signature(content, *trivy_signature)
    with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
        members = [
            member
            for member in archive.getmembers()
            if pathlib.PurePosixPath(member.name).name == name and member.isfile()
        ]
        if len(members) != 1:
            raise RuntimeError(f"{name}: binary not found in archive")
        with (
            archive.extractfile(members[0]) as inp,
            tempfile.NamedTemporaryFile(dir=TOOLS / "bin", delete=False) as out,
        ):
            shutil.copyfileobj(inp, out)
            temp = pathlib.Path(out.name)
    temp.chmod(0o755)
    temp.replace(TOOLS / "bin" / name)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profile", choices=["python", "javascript", "typescript", "java", "go"]
    )
    parser.add_argument("--name")
    parser.add_argument("--containerized", action="store_true")
    parser.add_argument(
        "--core-only",
        action="store_true",
        help="Do not install scanners; full validation still requires them",
    )
    parser.add_argument("--copier", action="store_true")
    parser.add_argument(
        "--risk-inventory", type=pathlib.Path, help="Human-reviewed project risk JSON"
    )
    parser.add_argument(
        "--archive-dir",
        type=pathlib.Path,
        help="Approved directory containing exact pinned scanner archives",
    )
    parser.add_argument("--trivy-certificate", type=pathlib.Path)
    parser.add_argument("--trivy-signature", type=pathlib.Path)
    args = parser.parse_args()
    if bool(args.trivy_certificate) != bool(args.trivy_signature):
        parser.error("Supply both Trivy certificate and signature")
    if args.core_only and args.trivy_signature:
        parser.error("Signature verification requires scanner installation")
    return args


def select_project(args):
    config = json.loads((ROOT / ".engineering/project-profile.json").read_text())
    selection = ROOT / ".engineering/copier-selection.json"
    if config["profile"] == "unconfigured" and selection.is_file():
        config = json.loads(selection.read_text())
    profile = args.profile or config["profile"]
    if profile == "unconfigured":
        raise SystemExit("Select --profile and --name for an unconfigured template")
    require_python_lock(lock_path(profile, args.core_only, args.copier))
    if profile in ("javascript", "typescript"):
        require_node_lock(NODE_DIR)
        require_node_lock(
            ROOT if (ROOT / "package.json").is_file() else ROOT / "starters" / profile
        )
    bootstrap(
        profile,
        args.name or config["project_name"],
        args.containerized or config["containerized"],
    )
    if args.risk_inventory:
        configure(args.risk_inventory)
    inventory = read_inventory()
    validate_inventory(inventory)
    if inventory["status"] != "reviewed":
        print(
            "ACTION REQUIRED: complete .engineering/project-risk.json and run "
            "python3 scripts/configure_risk.py before full validation or GitHub activation."
        )
    return profile


def install_toolchain(profile, args):
    (TOOLS / "bin").mkdir(parents=True, exist_ok=True)
    python = ROOT / ".venv/bin/python"
    if not python.exists():
        run(sys.executable, "-m", "venv", str(ROOT / ".venv"))
    locked = require_python_lock(lock_path(profile, args.core_only, args.copier))
    run(
        str(python),
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--require-hashes",
        "--only-binary=:all:",
        "-r",
        str(locked),
    )
    run(str(python), "-m", "pip", "check")
    if profile in ("javascript", "typescript"):
        require_node_lock(NODE_DIR)
        require_node_lock(ROOT)
        target = TOOLS / "node"
        target.mkdir(parents=True, exist_ok=True)
        for name in ("package.json", "package-lock.json"):
            shutil.copy2(NODE_DIR / name, target / name)
        run(
            "npm",
            "ci",
            "--prefix",
            str(target),
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
        )
        run("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund")
    if profile == "java":
        run("mvn", "-version")
    if profile == "go":
        run("go", "version")


def install_scanners(args):
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise SystemExit(
            "Binary provisioning targets Linux x86_64; use the devcontainer."
        )
    signature = None
    if args.trivy_signature:
        signature = (args.trivy_certificate, args.trivy_signature)
    for name, spec in LOCK["binaries"].items():
        download_binary(name, spec, args.archive_dir, trivy_signature=signature)


def main():
    if sys.version_info[:2] != (3, 12):
        raise SystemExit(
            "Setup lock target is Python 3.12; use the documented devcontainer"
        )
    args = parse_args()
    profile = select_project(args)
    install_toolchain(profile, args)
    if not args.core_only:
        install_scanners(args)
    print(
        "Setup finished. Run ./scripts/validate all; setup is not a validation result."
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Setup failed: {exc}") from None
