import argparse
import datetime
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROFILES = ("python", "javascript", "typescript", "java", "go")


def bootstrap(profile, name, containerized=False):
    config_path = ROOT / ".engineering/project-profile.json"
    old = json.loads(config_path.read_text())
    if old.get("profile") not in ("unconfigured", profile):
        raise ValueError("Refusing to replace a different configured profile")
    if not name.strip() or len(name) > 120:
        raise ValueError("Project name must contain 1–120 characters")
    source = ROOT / "starters" / profile
    marker = ROOT / ".engineering/starter-initialized"
    if not marker.exists():
        files = [
            (
                f,
                ROOT / f.relative_to(source),
            )
            for f in source.rglob("*")
            if f.is_file() and (containerized or f.name != "Dockerfile")
        ]
        collisions = [str(dst) for _, dst in files if dst.exists()]
        if collisions:
            raise ValueError(
                "Existing files would be overwritten: " + ", ".join(collisions)
            )
        for f, dst in files:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
        marker.write_text(profile + "\n")
    elif marker.read_text().strip() != profile:
        raise ValueError("Starter marker does not match profile")
    if containerized and (not (ROOT / "Dockerfile").exists()):
        shutil.copy2(source / "Dockerfile", ROOT / "Dockerfile")
    config_path.write_text(
        json.dumps(
            {"profile": profile, "project_name": name, "containerized": containerized},
            indent=2,
        )
        + "\n"
    )
    context = ROOT / "docs/PROJECT_CONTEXT.md"
    if "Current state: unconfigured application profile." in context.read_text():
        context.write_text(
            f"# Project context\nReviewed: {datetime.date.today().isoformat()}\nObjective: {name}\nArchitecture: {profile} starter; no business functionality yet.\nConstraints: least privilege and independent review.\nCurrent state: starter generated.\nNext: define requirements and application behavior.\n"
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("profile", choices=PROFILES)
    p.add_argument("--name", required=True)
    p.add_argument("--containerized", action="store_true")
    a = p.parse_args()
    bootstrap(a.profile, a.name, a.containerized)
