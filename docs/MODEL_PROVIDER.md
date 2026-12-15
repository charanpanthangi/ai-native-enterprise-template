# Model provider and source-code egress

The independent reviewer and live skill regression use the same tool-free structured-response client. Provider settings come only from the trusted environment, not from PR files or model output.

| Variable | Purpose |
| --- | --- |
| REVIEW_PROVIDER | `openai-responses` (default) or `openai-compatible` |
| REVIEW_ENDPOINT | For compatible providers: exact approved HTTPS URL ending in `/chat/completions` |
| REVIEW_MODEL | Approved model/version identifier |
| REVIEW_API_KEY | Protected secret for the selected provider; never commit it |
| AI_DATA_EGRESS_APPROVED | Explicit `true` only after authorization |

Legacy `OPENAI_API_KEY` is accepted for the default Responses endpoint only. Compatible endpoints must use their own `REVIEW_API_KEY`; no redirects, tools or silent fallback are allowed. The compatible endpoint must support strict JSON-schema response formatting. Unsupported providers, refusal, incomplete responses, incorrect schemas and network errors block the check. This is a protocol adapter, not certification of every provider.

PR patches, skill instructions, and synthetic evaluation inputs leave the runner's network boundary for the approved endpoint. Code comments may contain proprietary or sensitive data. Before activation, obtain data owner and security approval, classify allowed data, choose a provider/region/retention policy and restrict outbound network access to that destination. OpenAI `store: false` alone does not guarantee zero retention. An internal approved gateway can be used if it implements the compatible API. Use the protected `ai-review` environment for secrets and variables. No actual endpoint or credentials are included.

For a synthetic local evaluation, export the approved variables through your secret manager and run:

```sh
python3 evals/run_all.py --live --out .evidence/skill-eval.json
```

For a test PR, verify the posted `independent-ai-review` result and inspect the artifact against the exact head. A human review is still required. Do not treat a clean AI result as proof of correctness or a replacement for security review.
