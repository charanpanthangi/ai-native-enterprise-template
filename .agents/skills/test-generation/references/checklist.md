# Test design checklist

- Map acceptance criteria to observable behavior; tests should fail before the fix when reproducing a defect.
- Cover happy path, boundaries, null/empty values, invalid inputs, permission denials, isolation, error and recovery paths as applicable.
- Select unit tests for pure logic, integration tests for contracts and dependencies, and end-to-end tests for critical user journeys. Avoid external services in deterministic unit tests.
- Control clock, randomness, network and fixtures. Avoid order dependence and brittle implementation assertions. Add regression tests for discovered bugs.
- Inspect coverage gaps in changed behavior rather than chasing a number; no useless tests just to meet a threshold.
- Run `./scripts/validate test` and `./scripts/validate coverage`; preserve real evidence. Report missing test infrastructure explicitly.
