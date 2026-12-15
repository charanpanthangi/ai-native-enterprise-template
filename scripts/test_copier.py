import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

R = pathlib.Path(__file__).resolve().parents[1]


def run(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True, timeout=120)


def commit(cwd, message):
    run(cwd, "git", "add", "-A")
    run(
        cwd,
        "git",
        "-c",
        "user.name=Template Test",
        "-c",
        "user.email=template@example.invalid",
        "commit",
        "-qm",
        message,
    )


with tempfile.TemporaryDirectory() as d:
    t = pathlib.Path(d) / "template"
    shutil.copytree(
        R,
        t,
        ignore=shutil.ignore_patterns(
            ".git",
            ".evidence",
            ".tools",
            ".venv",
            "__pycache__",
        ),
    )
    run(t, "git", "init", "-q")
    commit(t, "initial")
    run(t, "git", "tag", "v1.0.0")
    projects = []
    for profile in ["python", "javascript", "typescript", "java", "go"]:
        q = pathlib.Path(d) / profile
        run(
            t,
            "copier",
            "copy",
            "--defaults",
            "--vcs-ref",
            "v1.0.0",
            "-d",
            f"profile={profile}",
            "-d",
            "project_name=copy-test",
            str(t),
            str(q),
        )
        assert (
            json.loads((q / ".engineering/copier-selection.json").read_text())[
                "profile"
            ]
            == profile
        )
        run(q, "git", "init", "-q")
        run(q, sys.executable, "scripts/bootstrap.py", profile, "--name", "copy-test")
        assert (
            json.loads((q / ".engineering/project-profile.json").read_text())["profile"]
            == profile
        )
        assert (q / ".copier-answers.yml").is_file()
        commit(q, "generated")
        (q / "src" / "user-owned.txt").write_text("must survive update\n")
        risk = q / ".engineering/project-risk.json"
        inventory = json.loads(risk.read_text())
        inventory["categories"]["critical_business_logic"]["globs"] = ["src/orders/**"]
        risk.write_text(json.dumps(inventory, indent=2) + "\n")
        commit(q, "local business code")
        projects.append(q)
    (t / "docs/GOVERNANCE.md").open("a").write("\nTemplate upgrade fixture.\n")
    commit(t, "upgrade")
    run(t, "git", "tag", "v1.1.0")
    for q in projects:
        run(q, "copier", "update", "--defaults", "--vcs-ref", "v1.1.0")
        assert "Template upgrade fixture." in (q / "docs/GOVERNANCE.md").read_text()
        assert (q / "src/user-owned.txt").read_text() == "must survive update\n"
        inventory = json.loads((q / ".engineering/project-risk.json").read_text())
        assert inventory["categories"]["critical_business_logic"]["globs"] == [
            "src/orders/**"
        ]
        assert (
            json.loads((q / ".engineering/project-profile.json").read_text())["profile"]
            == q.name
        )
        run(q, sys.executable, "scripts/check_template.py")
        commit(q, "accept clean upgrade")
    # A competing edit to the same upstream line must surface a real conflict.
    q = projects[0]
    shared = "Template upgrade fixture."
    local = q / "docs/GOVERNANCE.md"
    local.write_text(local.read_text().replace(shared, "Local governance decision."))
    commit(q, "local governance decision")
    upstream = t / "docs/GOVERNANCE.md"
    upstream.write_text(
        upstream.read_text().replace(shared, "Upstream governance decision.")
    )
    commit(t, "conflicting upstream upgrade")
    run(t, "git", "tag", "v1.2.0")
    subprocess.run(
        [
            "copier",
            "update",
            "--defaults",
            "--conflict",
            "inline",
            "--vcs-ref",
            "v1.2.0",
        ],
        cwd=q,
        check=False,
        timeout=120,
    )
    assert (
        "<<<<<<<" in local.read_text()
        and "Local governance decision." in local.read_text()
    )
    assert "Upstream governance decision." in local.read_text()
    inventory = json.loads((q / ".engineering/project-risk.json").read_text())
    assert inventory["categories"]["critical_business_logic"]["globs"] == [
        "src/orders/**"
    ]
    print(
        "Five Copier instantiations, tagged updates, preservation and conflict detection checked"
    )
