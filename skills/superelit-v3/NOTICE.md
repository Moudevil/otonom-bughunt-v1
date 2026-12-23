# NOTICE — SuperElit V3.2 (public build)

## Authorship & copyright

| Component | Author |
|---|---|
| VulnHunter-Superworkflow (VHS) P0–P6 execution spine | **tomzsh** — `github.com/tomzsh/Vulnhunter-Superworkflow` (MIT) |
| SuperElit V2.2 attack brain (doctrine, 37 bibles, batteries, toolchain) | **Dendy RO** |
| V3.x fusion (VHS spine + SuperElit backing + fintech-recon methodology) | **Dendy RO** |
| Fintech-recon methodology module | **Dendy RO** |

This build is a **fusion work**: the VHS spine (MIT, tomzsh) is redistributed under its
original licence, and the SuperElit V2.2 / V3.x layers are the work of **Dendy RO**.

Credit and copyright footprint `Dendy RO` is intentionally retained throughout
(`SKILL.md`, `README.md`, `MASTER-WORKFLOW.md`, `references/P8.md`, this file).

## Attribution requirement

If you redistribute or fork this kit, keep the `Dendy RO` attribution and this NOTICE.
External-facing disclosure artifacts produced with this kit are signed `Dendy RO`.

## What was removed from this public build

This is the **public** build. Engagement-derived material — per-target recon notes,
worked recipes for specific named companies, live third-party credentials, and
third-party PII observed during assessments — has been **stripped**.

Removed:

- `fintech-recon/references/` — 22 per-target recon recipes (named companies, live
  findings, observed credentials, and PII samples).
- The engagement listing in `state/STATE.md`.
- Named-target references in `README.md`, `SKILL.md`, `MASTER-WORKFLOW.md`.

Nothing else was altered. The methodology, tooling, bibles, batteries, taxonomy,
tests, and toolchain installers are complete and unmodified.

## Operator responsibility

`state/engagement_auth.json` configures the pipeline's authorization posture. It is a
**local configuration stub**, not a grant of authority over any third party. Authorization
for any target is the sole responsibility of the operator running the kit, and must be
obtained from the target owner before any active testing. See `references/P0 Lock.md`
and `references-vhs/p0-authorization.md`.

## No warranty

Provided as-is for authorized security testing, research, and education. The authors
accept no liability for misuse or for any damage arising from use of this software.
