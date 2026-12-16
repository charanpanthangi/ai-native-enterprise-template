"""Conservative path classification and project-owned risk inventory."""

import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ".engineering/project-risk.json"
CATEGORIES = (
    "identity_access",
    "personal_sensitive_data",
    "financial_operations",
    "data_schema_storage",
    "dependencies_build",
    "infrastructure_deployment",
    "critical_business_logic",
)


def glob_regex(pattern):
    """Translate slash-aware globs; **/ may match zero directories."""
    parts = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            parts.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            parts.append(".*")
            i += 2
        elif pattern[i] == "*":
            parts.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(parts), re.IGNORECASE)


def valid_glob(value):
    # A conservative subset also usable in generated CODEOWNERS.
    return (
        isinstance(value, str)
        and bool(re.fullmatch(r"[A-Za-z0-9_.*/?-]+", value))
        and not any(part in ("", ".", "..") for part in value.split("/"))
    )


def validate_inventory(inventory, *, require_reviewed=False, allow_fixture=False):
    if not isinstance(inventory, dict) or inventory.get("version") != 1:
        raise ValueError("Unsupported project risk inventory")
    scope = inventory.get("scope")
    if scope not in ("project", "template-test"):
        raise ValueError("Invalid risk inventory scope")
    if require_reviewed and scope == "template-test" and not allow_fixture:
        raise ValueError(
            "Synthetic template risk fixture cannot authorize a real project"
        )
    status = inventory.get("status")
    if status not in ("pending", "reviewed"):
        raise ValueError("Invalid project risk inventory status")
    categories = inventory.get("categories")
    if not isinstance(categories, dict) or set(categories) != set(CATEGORIES):
        raise ValueError("Review every required project risk category")
    globs = []
    for name in CATEGORIES:
        entry = categories[name]
        if not isinstance(entry, dict):
            raise ValueError(f"Invalid risk category: {name}")
        paths = entry.get("globs")
        rationale = entry.get("rationale")
        if not isinstance(paths, list) or not all(map(valid_glob, paths)):
            raise ValueError(f"Invalid project risk globs: {name}")
        if not isinstance(rationale, str):
            raise ValueError(f"Invalid rationale: {name}")
        if status == "reviewed" and not rationale.strip():
            raise ValueError(f"Document mapped paths or why not applicable: {name}")
        globs.extend(paths)
    if require_reviewed and status != "reviewed":
        raise ValueError(
            "Project risk inventory pending; run scripts/configure_risk.py"
        )
    if status == "reviewed":
        reviewer = inventory.get("reviewed_by")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("Record the accountable human reviewer")
        try:
            reviewed = datetime.date.fromisoformat(inventory.get("reviewed_on", ""))
        except (TypeError, ValueError) as exc:
            raise ValueError("Record a valid risk inventory review date") from exc
        if reviewed > datetime.date.today():
            raise ValueError("Risk inventory review date is in the future")
    return sorted(set(globs))


def read_inventory(root=None):
    root = ROOT if root is None else root
    return json.loads((root / INVENTORY).read_text())


def require_named_reviewer(inventory, root):
    """An identity allowlist is necessary but not proof of human consent."""
    if inventory["status"] != "reviewed" or inventory["scope"] == "template-test":
        return
    config = json.loads((root / ".engineering/review-owners.json").read_text())
    names = config.get("security_reviewers", [])
    valid = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
    if not isinstance(names, list) or not names:
        raise ValueError("Configure security owner logins before inventory approval")
    if not all(isinstance(name, str) and valid.fullmatch(name) for name in names):
        raise ValueError("Invalid security owner login")
    reviewer = inventory["reviewed_by"]
    if reviewer.lower() not in {name.lower() for name in names}:
        raise ValueError("Inventory reviewer must match a configured security owner")


def require_project_inventory(root=None, *, allow_fixture=False):
    """Uninstantiated templates use the baseline; real projects must map risk."""
    root = ROOT if root is None else root
    profile = json.loads((root / ".engineering/project-profile.json").read_text())
    inventory = read_inventory(root)
    validate_inventory(
        inventory,
        require_reviewed=profile["profile"] != "unconfigured",
        allow_fixture=allow_fixture,
    )
    require_named_reviewer(inventory, root)


def load_policy():
    policy = json.loads((ROOT / ".engineering/risk-globs.json").read_text())
    if policy.get("version") != 1:
        raise ValueError("Unsupported risk policy version")
    for key in ("high_risk_globs", "trivial_globs"):
        patterns = policy.get(key)
        if not isinstance(patterns, list) or not patterns:
            raise ValueError(f"Invalid path policy: {key}")
        if not all(map(valid_glob, patterns)):
            raise ValueError(f"Invalid path policy: {key}")
    project_globs = validate_inventory(read_inventory())
    policy["high_risk_globs"] = sorted(set(policy["high_risk_globs"] + project_globs))
    return policy


def valid_path(path):
    return (
        isinstance(path, str)
        and bool(path)
        and not any(part in ("", ".", "..") for part in path.split("/"))
        and not any(ord(char) < 32 for char in path)
    )


def classify(paths, policy=None):
    policy = load_policy() if policy is None else policy
    paths = list(paths)
    if not paths or not all(map(valid_path, paths)):
        return "high-risk"
    high = [glob_regex(pattern) for pattern in policy["high_risk_globs"]]
    trivial = [glob_regex(pattern) for pattern in policy["trivial_globs"]]
    if any(glob.fullmatch(path) for path in paths for glob in high):
        return "high-risk"
    if all(any(glob.fullmatch(path) for glob in trivial) for path in paths):
        return "trivial"
    return "standard"
