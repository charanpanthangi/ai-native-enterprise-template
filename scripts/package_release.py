"""Package already-built outputs and scanner SBOM, bound to a successful full validation."""

import hashlib
import json
import subprocess
import zipfile

from validate import ROOT, fingerprint, GATES


def package():
    cfg = json.loads((ROOT / ".engineering/project-profile.json").read_text())
    profile = cfg["profile"]
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
    ).strip()
    if subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=ROOT,
        text=True,
    ).strip():
        raise ValueError("Release requires a clean source tree")
    current = fingerprint()
    candidates = []
    for f in (ROOT / ".evidence").glob("validation-*.json"):
        d = json.loads(f.read_text())
        if (
            d.get("all_required_gates_passed") is True
            and d.get("source_before") == d.get("source_after") == current
            and (d.get("profile") == profile)
            and (
                set(
                    d.get(
                        "results",
                        {},
                    )
                )
                == set(GATES)
            )
        ):
            candidates.append((f, d))
    if not candidates:
        raise ValueError("No successful full validation for this source snapshot")
    f, evidence = max(candidates, key=lambda x: x[1]["utc"])
    if any(
        (
            not evidence["results"][g]
            or any(
                (
                    c.get("status") != "passed" or c.get("exit_code") != 0
                    for c in evidence["results"][g]
                )
            )
            for g in GATES
        )
    ):
        raise ValueError("Invalid validation evidence")
    if profile == "python":
        files = list((ROOT / "dist").glob("*.whl"))
    elif profile == "java":
        files = [
            p
            for p in (ROOT / "target").glob("*.jar")
            if not p.name.endswith(
                (
                    "-sources.jar",
                    "-javadoc.jar",
                )
            )
        ]
    elif profile in ("javascript", "typescript"):
        files = [p for p in (ROOT / "dist").rglob("*.js") if p.is_file()] + [
            ROOT / "package.json",
            ROOT / "package-lock.json",
        ]
    elif profile == "go":
        files = [ROOT / "dist/starter"] if (ROOT / "dist/starter").is_file() else []
    else:
        raise ValueError("Configure release profile")
    if not files or not any(
        (
            p.is_file()
            for p in files
            if p.name
            not in (
                "package.json",
                "package-lock.json",
            )
        )
    ):
        raise ValueError("Build output missing")
    sbom = ROOT / ".evidence/sbom.json"
    s = json.loads(sbom.read_text())
    if s.get("bomFormat") != "CycloneDX":
        raise ValueError("Missing CycloneDX SBOM")
    out = ROOT / ".evidence/release"
    out.mkdir(exist_ok=True)
    artifact = out / "application.zip"
    with zipfile.ZipFile(artifact, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(files):
            if path.is_symlink():
                raise ValueError("Symlink build output")
            info = zipfile.ZipInfo(
                str(path.relative_to(ROOT)),
                date_time=(1980, 1, 1, 0, 0, 0),
            )
            info.external_attr = (path.stat().st_mode & 65535) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, path.read_bytes())
    (out / "sbom.json").write_bytes(sbom.read_bytes())
    (out / "validation.json").write_bytes(f.read_bytes())
    manifest = {
        "commit": commit,
        "source_fingerprint": current,
        "profile": profile,
        "sha256": {
            n: hashlib.sha256((out / n).read_bytes()).hexdigest()
            for n in (
                "application.zip",
                "sbom.json",
                "validation.json",
            )
        },
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Release bundle:", out)


if __name__ == "__main__":
    package()
