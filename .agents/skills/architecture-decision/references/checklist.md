# Decision checklist

- Record the decision context, architectural drivers, required constraints and prior related ADRs. Distinguish a reversible local choice from a durable system decision.
- Compare status quo and at least one viable alternative where possible. Analyze reliability, scaling, latency, cost, security, data migration, operations and developer complexity. State assumptions, avoid invented benchmark numbers.
- Choose the smallest solution meeting requirements; document downsides and reversibility. Specify migration and rollback implications.
- Record owner, status (proposed/accepted/superseded), links to requirements and evidence. Acceptance must reflect actual human approval.
- Keep ADR immutable after acceptance except for corrections; create a superseding record for material changes.
