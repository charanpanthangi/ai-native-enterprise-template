# Implementation checklist

- Inspect existing code, tests and conventions before edits. Work within approved plan; stop and replan if scope or risk changes.
- Keep functions cohesive, names descriptive, error handling explicit, and dependencies justified. Avoid unrelated cleanup and duplicated logic.
- Validate external inputs, enforce authorization at trusted boundaries, avoid secret logging and preserve tenant/data constraints.
- Preserve API and storage contracts; make migration paths reversible or document forward recovery. Add negative tests and boundary cases.
- Run `./scripts/validate lint`, `format`, `typecheck`, `test` and applicable gates. Report exact evidence and failures. Never rewrite tests or policy to manufacture green checks.
- Request independent review for material work; the author cannot approve their own change.
