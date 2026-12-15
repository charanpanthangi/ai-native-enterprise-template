# PR checklist

- Read final diff, requirement and risk policy. Ensure PR title follows Conventional Commit syntax and cites a valid REQ identifier for material changes.
- Include sanitized iteration record, acceptance criteria, test evidence, risks and rollback plan for high-risk changes.
- Identify old and new paths for renames; complete exactly one `Semantic risk:` and `Semantic rationale:` field, and set the high-risk label for path or semantic risk. Obtain independent review and required security owner approval tied to current head.
- Verify machine evidence matches the proposed commit. No invented approvals, copied status, or raw conversation records.
- Do not push, merge, release or weaken policies without authorization. Note external checks and unresolved blockers clearly.
