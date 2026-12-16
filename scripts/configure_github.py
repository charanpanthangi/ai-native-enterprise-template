"""Print or explicitly apply GitHub branch protection. Never grants bypass."""

import argparse
import json
import re
import subprocess

from risk_approval import codeowners_text
from risk_policy import ROOT, require_project_inventory

p = argparse.ArgumentParser()
p.add_argument("--repo", required=True)
p.add_argument("--branch", default="main")
p.add_argument("--approvals", type=int, default=2)
p.add_argument("--apply", action="store_true")
a = p.parse_args()
if (
    not re.fullmatch(
        "[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
        a.repo,
    )
    or not re.fullmatch("[A-Za-z0-9_.-]+", a.branch)
    or (not 1 <= a.approvals <= 6)
):
    p.error("Invalid repository, branch or approval count")
policy = {
    "required_status_checks": {
        "strict": True,
        "contexts": [
            "required",
            "independent-ai-review",
            "risk-approval",
            "skill-regression",
        ],
    },
    "enforce_admins": True,
    "required_pull_request_reviews": {
        "dismiss_stale_reviews": True,
        "require_code_owner_reviews": True,
        "required_approving_review_count": a.approvals,
        "require_last_push_approval": True,
    },
    "restrictions": None,
    "required_linear_history": True,
    "allow_force_pushes": False,
    "allow_deletions": False,
    "required_conversation_resolution": True,
}
print(json.dumps(policy, indent=2))
if a.apply:
    require_project_inventory()
    owners = json.loads((ROOT / ".engineering/review-owners.json").read_text())
    codeowners = ROOT / ".github/CODEOWNERS"
    if not codeowners.is_file() or codeowners.read_text() != codeowners_text(owners):
        raise ValueError(
            "Configure owners and regenerate trusted CODEOWNERS before activation"
        )
    endpoint = f"repos/{a.repo}/branches/{a.branch}/protection"
    subprocess.run(
        ["gh", "api", "--method", "PUT", endpoint, "--input", "-"],
        input=json.dumps(policy),
        text=True,
        check=True,
    )
    subprocess.run(
        ["gh", "api", "--method", "POST", endpoint + "/required_signatures"],
        check=True,
    )
    print(
        "Protection requested. Verify rules, actual CODEOWNERS, environments and trusted required workflows in GitHub."
    )
