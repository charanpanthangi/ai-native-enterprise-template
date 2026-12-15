# Handoff checklist

- Read current repository state, recent commits, requirements, ADRs and sanitized checkpoints. Compare actual code against the existing context before editing.
- Maintain concise objective, architecture, constraints, current state, open blockers, ownership and next steps. Link supporting documents rather than copying their content.
- State exact commit and evidence where available; distinguish planned, implemented, tested and deployed. Do not manufacture freshness dates or success claims.
- Do not store raw chat, sensitive data or secrets; respect context size and freshness limits. Run `./scripts/validate docs` after substantive update.
- The next agent must be able to identify the next safe task and the reason behind earlier decisions without reconstructing the entire conversation.
