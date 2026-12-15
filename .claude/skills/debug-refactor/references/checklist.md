# Debugging checklist

- Establish observable failure, expected behavior and minimal reproducible input. Gather logs without secrets and verify environment/commit versions.
- Form hypotheses and disprove them with small experiments; do not claim a root cause until evidence supports it.
- Add a regression test that fails for the observed defect. Isolate the change to the cause; preserve compatibility for refactoring.
- Check adjacent callers, failure paths, concurrency, resource use and affected tests. Avoid broad unrelated rewrites and blanket exception suppression.
- Rerun test, lint and typecheck gates; record evidence, unresolved limitations and any needed follow-up. Do not delete or weaken a failing test.
