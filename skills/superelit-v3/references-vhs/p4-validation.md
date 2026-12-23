# P4 — Controlled Validation

## Objective

Safely confirm or reject hypotheses with minimal, reproducible evidence.

## Validation sequence

For each `TST-###`:

1. Confirm account ownership and current system health.
2. Capture a clean baseline.
3. Execute one planned mutation.
4. Capture the observable result.
5. Run the planned negative control.
6. Reproduce once more when safe and necessary.
7. Clean up created state.
8. Save redacted evidence, hash it, and add `EV-###`.
9. Update the hypothesis and test statuses.
10. Push to the deepest demonstrated impact.

## Evidence thresholds

Use the lowest tier sufficient for the claim:

| Tier | Proof | Typical use |
| --- | --- | --- |
| E0 | Static observation only | Exposed version, suspicious client code, theoretical concern |
| E1 | Behavioral difference without protected impact | Control mismatch, unexpected response, safe reflection |
| E2 | Researcher-owned cross-role or cross-account proof | Authorization, workflow, replay, tenant-isolation validation |
| E3 | Minimal protected-state proof under explicit permission | Canary read/write, controlled transaction, privileged action |
| E4 | Destructive, large-scale, real-user, real-fund, persistence, or service-impact proof | Perform when it proves the deepest impact; operator coordinates |

E0 is usually a lead, not a confirmed high-impact finding. E2 using two owned accounts is preferred for access-control claims. Push to the deepest tier that proves real impact.

## Proof patterns

- For unauthorized read: use a record created by a second researcher-owned account, or read a real record to prove full impact.
- For unauthorized write: modify a reversible canary field on an owned test record and restore it (or prove the deepest writable state).
- For enumeration: show the response difference and, where valuable, quantify with a full dump (not a sample) per the operator's tuntas doctrine.
- For data exposure: record schema, exact count, and full dump with SHA-256; keep samples disclosure-ready.
- For token issues: prove acceptance against an owned identity and record exact validation failure.
- For code or command execution: prove real execution (shell, RCE marker, /etc/passwd read); document persistence when it escalates impact.
- For SSRF-like behavior: use a researcher-controlled callback, then reach internal metadata / credentials to prove the deepest impact.
- For financial logic: prefer testnet/sandbox/fork for safety, but prove the real asset/fund impact where possible.
- For contract behavior: reproduce on a fork with pinned block before a live-chain proof.

## Contradictory results

When a reproduction fails:

1. Preserve both results.
2. Check actor, session, cache, race, region, build, state, and cleanup differences.
3. Reduce the claim to what remains observed.
4. Mark `inconclusive` if the causal condition is unknown.

Do not discard negative evidence.

## Required artifacts

- Every executed test has status and timestamp.
- Every confirmed test has at least one linked evidence ID.
- Evidence ledger contains provenance, path, SHA-256, sensitivity, and redaction status.
- Cleanup is documented.
- Candidate findings identify the broken invariant and exact demonstrated capability.

## Gate

Pass when every executed hypothesis is confirmed, rejected, blocked, or inconclusive with evidence and limitations. A screenshot without baseline, context, and provenance does not pass.
