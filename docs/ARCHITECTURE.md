# Architecture
```mermaid
flowchart TD
 A[Requirement] --> B[Context and risk]
 B --> C[Plan or trivial change]
 C --> D[Implementation and tests]
 D --> E[Independent review when required]
 E --> F[Deterministic validation]
 F -->|Fail| D
 F -->|Pass| G[Evidence and PR approval]
 G --> H[Protected merge]
 H --> I[Authorized release]
```
Agent instructions are not security boundaries. Profiles map gate names to commands; protected CI records evidence tied to the source fingerprint. Persistent context is sanitized, Git-backed and bounded.
