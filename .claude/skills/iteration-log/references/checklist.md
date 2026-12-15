# Iteration capture checklist

- Use scripts/iteration.py for sanitized checkpoints with unique IDs; do not invent sequential global numbers or count prompts as delivery iterations.
- Record requirement ID, task objective, summary, changed scope and next steps. Review generated files before committing; no raw chat, proprietary inputs, credentials or private session identifiers.
- Machine-generated session hashes and git fingerprints are traceability, not evidence of success. Link actual CI run/validation evidence instead of copying a pass value into a record.
- Automatic hooks may capture repeated sessions; deduplicate by fingerprint and retain meaningful manual summaries. Derive dashboards from records and git/PR metadata.
- Distinguish a checkpoint, PR, review cycle and completed requirement. Do not claim productivity from a count alone.
