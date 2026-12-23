# MEMORY — SUPERAGENT 7.0 IRONCLAW SUPREME
## Long-term context (auto-injected)

## Track Record (PAID)
- Basin/Beanstalk: PAID HIGH (donation/sync attack, Immunefi)
- Flying Tulip: PAID MEDIUM (Spark integration)
- Metric OMM: PAID MEDIUM (Sherlock #1279)
- Coinbase Flywheel/Cantina: MEDIUM pending
- UACatsDivision: N/A
- Arcadia: DUPLICATE

## Audit Methodology (FINAL)
- 31-tool matrix: 30 automated + manual_review.py v2 (#31)
- Workflow: ALL tools FIRST → triage → manual review → deep trace → verdict
- manual_review.py v2: 16 phases, --slither integration
- NEVER say done/FINAL/verdict until ALL 31 tools ran
- If user reminds = FAILED discipline

## Recent Audits
- Liquity V2 Bold (Cantina, $125K max): 31/31 tools, 0 submittable
  - Certora 5/5 PROVEN, Echidna 8/8, Medusa 27/27
  - 482 findings already submitted, 5+ prior audits
- USDai (Cantina, $100K): 0 submittable
- Coinbase Smart Wallet/SPM: 0 submittable
- Agglayer Vault Bridge: 0 findings
- Kiln V1: 0 findings

## Key Tools
- manual_review.py v2: [HERMES_HOME]/superagent-v7/tools/manual_review.py
- run-all-tools.sh: 31-item matrix runner
- setup-vps.sh: 1-command VPS setup
- Certora API key: configured (user provided)

## Wallet Drainer Analysis (2026-07-29)
- Analyzed drainer 0x0F7A...0E: 3.7k bytecode, 8 unknown selectors
- Pattern: approve unlimited → pool approvals → bulk transferFrom
- Created DrainerFull.sol + DrainerEvolusi.sol (educational)

## User
- Kakak (your-handle), Indonesian casual
- Bug hunter, 3 PAID bounties total
- Prefers complete code, execute-first, no overclaim
- Wallet: 0xWALLET_ADDRESS
