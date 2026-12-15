"""Validate or explicitly install a human-reviewed project risk inventory."""

import argparse
import json
from pathlib import Path

from risk_policy import (
    INVENTORY,
    ROOT,
    read_inventory,
    require_named_reviewer,
    validate_inventory,
)


def configure(source, root=ROOT, *, allow_fixture=False):
    inventory = json.loads(source.read_text())
    validate_inventory(inventory, require_reviewed=True, allow_fixture=allow_fixture)
    require_named_reviewer(inventory, root)
    destination = root / INVENTORY
    if destination.is_symlink():
        raise ValueError("Project risk inventory must not be a symlink")
    destination.write_text(json.dumps(inventory, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-file", type=Path, help="Human-reviewed JSON inventory")
    parser.add_argument(
        "--template-test", action="store_true", help="Synthetic acceptance fixture only"
    )
    args = parser.parse_args()
    if args.from_file:
        configure(args.from_file, allow_fixture=args.template_test)
    patterns = validate_inventory(
        read_inventory(), require_reviewed=True, allow_fixture=args.template_test
    )
    require_named_reviewer(read_inventory(), ROOT)
    if args.template_test:
        print("Synthetic template risk fixture accepted; not production approval.")
    else:
        print(
            f"Project risk inventory reviewed; {len(patterns)} project-specific globs"
        )
        print(
            "Regenerate CODEOWNERS and obtain human approval before committing policy."
        )


if __name__ == "__main__":
    main()
