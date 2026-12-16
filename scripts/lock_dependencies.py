"""Generate dependency locks explicitly; normal setup consumes committed locks."""

import argparse
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK_DIR = ROOT / ".engineering/locks"
NODE_DIR = ROOT / ".engineering/node-tools"
UV_VERSION = "0.10.0"
LOCK_REFRESH = "python3.12 scripts/lock_dependencies.py --generate"


def require_python_lock(path):
    if not path.is_file():
        raise ValueError(
            f"Missing resolved dependency lock: {path.name}. "
            f"Ask the template maintainer to run {LOCK_REFRESH}, review and commit the locks."
        )
    text = path.read_text()
    # pip --require-hashes enforces complete pins and artifact hashes at installation.
    if not re.search(r"--hash=sha256:[a-f0-9]{64}", text):
        raise ValueError(f"No artifact hashes in {path.name}")
    return path


def require_node_lock(folder):
    path = folder / "package-lock.json"
    if not path.is_file():
        raise ValueError(
            f"Missing npm lock: {path}. Ask the template maintainer to run "
            f"{LOCK_REFRESH}, review and commit the locks."
        )
    package = json.loads((folder / "package.json").read_text())
    lock = json.loads(path.read_text())
    packages = lock.get("packages", {})
    if lock.get("lockfileVersion") != 3 or "" not in packages:
        raise ValueError("Expected npm lockfile version 3")
    for group in ("dependencies", "devDependencies", "optionalDependencies"):
        if package.get(group, {}) != packages[""].get(group, {}):
            raise ValueError(f"npm manifest/lock mismatch: {group}")
    for name, spec in packages.items():
        if name and not (
            spec.get("version")
            and spec.get("resolved", "").startswith("https://")
            and re.fullmatch(r"sha512-[A-Za-z0-9+/]+={0,2}", spec.get("integrity", ""))
        ):
            raise ValueError(f"Missing immutable npm artifact integrity: {name}")
    for name in package.get("devDependencies", {}):
        if f"node_modules/{name}" not in packages:
            raise ValueError(f"Missing direct npm dependency in lock: {name}")
    return path


def lock_path(profile, core_only, copier):
    group = "python" if profile == "python" else "common"
    mode = "core" if core_only else "full"
    suffix = "-copier" if copier else ""
    return LOCK_DIR / f"{group}-{mode}{suffix}.txt"


def check_all():
    tools = json.loads((ROOT / ".engineering/tool-versions.json").read_text())
    for profile in ("common", "python"):
        for mode in ("core", "full"):
            for copier in (False, True):
                path = lock_path(profile, mode == "core", copier)
                expected = list(tools["python_common"])
                if profile == "python":
                    expected += tools["python_profile"]
                if mode == "full":
                    expected += tools["security_python"]
                if copier:
                    expected += tools["template_python"]
                expected = list(dict.fromkeys(expected))
                if path.with_suffix(".in").read_text().splitlines() != expected:
                    raise ValueError(f"Lock input drift: {path.name}")
                require_python_lock(path)
    node_manifest = json.loads((NODE_DIR / "package.json").read_text())
    if node_manifest.get("devDependencies") != dict(
        p.rsplit("@", 1) for p in tools["node"]
    ):
        raise ValueError("Node tool manifest drift")
    require_node_lock(NODE_DIR)
    for name in ("javascript", "typescript"):
        require_node_lock(ROOT / "starters" / name)
    for path in [*ROOT.glob("starters/*/Dockerfile"), ROOT / "Dockerfile"]:
        if path.is_file():
            for line in path.read_text().splitlines():
                if line.startswith("FROM ") and not re.search(
                    r"@sha256:[a-f0-9]{64}(?:\s|$)", line
                ):
                    raise ValueError(f"Mutable base image in {path}")
    dev = json.loads((ROOT / ".devcontainer/devcontainer.json").read_text())
    if not re.search(r"@sha256:[a-f0-9]{64}$", dev["image"]):
        raise ValueError("Devcontainer base must be digest-pinned")


def require_uv_version():
    """Check the executable on PATH before any lock files are changed."""
    result = subprocess.run(
        ["uv", "--version"],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    parts = result.stdout.split()
    if parts[:2] != ["uv", UV_VERSION]:
        raise ValueError(
            f"Lock generation requires uv {UV_VERSION}; found {result.stdout.strip()!r}."
        )


def generate():
    """Resolve in an approved Linux x86_64 Python 3.12 environment; review the diff."""
    if sys.version_info[:2] != (3, 12):
        raise ValueError("Generate locks using Python 3.12 on Linux x86_64")
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("Generate locks on Linux x86_64")
    require_uv_version()
    for source in sorted(LOCK_DIR.glob("*.in")):
        subprocess.run(
            [
                "uv",
                "pip",
                "compile",
                str(source),
                "--python-version",
                "3.12",
                "--python-platform",
                "x86_64-unknown-linux-gnu",
                "--generate-hashes",
                "--only-binary",
                ":all:",
                "--output-file",
                str(source.with_suffix(".txt")),
            ],
            cwd=ROOT,
            check=True,
            timeout=1200,
        )
    subprocess.run(
        [
            "npm",
            "install",
            "--package-lock-only",
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
        ],
        cwd=NODE_DIR,
        check=True,
        timeout=1200,
    )
    check_all()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    if args.generate:
        generate()
    else:
        check_all()
    print(
        "Dependency and image pin structure checked; package installation verifies artifact hashes."
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Dependency locks: {exc}") from None
