# IRONCLAW V7 — COMPLETE AUDIT WORKFLOW
# Top-Tier Firm Methodology: Tools First, Manual Review Second
# Last updated: 2026-08-02

---

## OVERVIEW

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   PHASE 0: RECON & SCOPE          (30 min)                     │
│       ↓                                                         │
│   PHASE 1: READ ALL CODE          (1-3 hours)                  │
│       ↓                                                         │
│   PHASE 2: 30-ITEM TOOL MATRIX    (2-4 hours)                  │
│       ↓                                                         │
│   PHASE 3: TRIAGE TOOL FINDINGS   (30 min)                     │
│       ↓                                                         │
│   PHASE 4: MANUAL REVIEW ENGINE   (1-2 hours)                  │
│       ↓                                                         │
│   PHASE 5: DEEP TRACE + PoC       (2-6 hours)                  │
│       ↓                                                         │
│   PHASE 6: VERDICT                (30 min)                     │
│                                                                 │
│   Total: 7-16 hours per audit                                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

WHY THIS ORDER:
- Tools = cheap (30 sec - 5 min each), exhaustive, no brain needed
- Manual review = expensive (brain limited), save for what tools MISS
- Tools give ENTRY POINTS → "Slither found X at line 47" → read around line 47 → find bigger bug
- Tools prove COVERAGE → "I ran 30 tools" = defensible process
- Manual review fills the GAP → logic bugs, economic attacks, cross-contract desync

---

## PHASE 0: RECON & SCOPE (30 min)

### 0.1 — Read the bounty/contest page
```
- What's in scope? (contracts, addresses, chains)
- What's OUT of scope? (admin actions, oracle data, frontend)
- Severity guidelines (what counts as HIGH vs MEDIUM vs LOW)
- Prior audits? (links to previous reports)
- Reward structure (fixed vs pool, severity multipliers)
- Submission format requirements
```

### 0.2 — Clone repos
```bash
git clone <repo1> /tmp/<project>-audit/repo1
git clone <repo2> /tmp/<project>-audit/repo2
# Count lines
find /tmp/<project>-audit -name "*.sol" | xargs wc -l | tail -1
```

### 0.3 — Identify architecture
```
- How many contracts?
- What's the core logic? (lending, DEX, vault, bridge, governance)
- What are the external dependencies? (oracles, other protocols)
- What's the trust model? (who's admin, what can they do)
- Is it upgradeable? (proxy pattern)
- Multi-chain? (LayerZero, Wormhole, CCIP)
```

### 0.4 — Check prior audits
```
- Read previous audit reports (if available)
- Note what was found before → those patterns might recur
- Note what was NOT found → that's where YOU look
- Check if fixes were actually applied
```

### 0.5 — Build the project
```bash
cd /tmp/<project>-audit/<repo>
forge build
# If fails: install deps, fix remappings, try standalone project
# MUST compile before running tools
```

---

## PHASE 1: READ ALL CODE (1-3 hours)

### RULE: LINE BY LINE. EVERY FILE. NO EXCEPTIONS.

### 1.1 — Read order (priority)
```
1. Core contracts (where money lives)
2. Entry points (external/public functions)
3. Access control (who can call what)
4. State variables (what's tracked)
5. External calls (what other contracts are called)
6. Libraries/helpers
7. Interfaces
8. Tests (understand intended behavior)
9. Config/deployment scripts
```

### 1.2 — While reading, NOTE (don't analyze yet):
```
- "This looks weird" → mark line number
- "Why is this here?" → mark
- "This could be X" → mark (hypothesis seed)
- "Where does this value come from?" → mark
- "What happens if this is 0/max/address(0)?" → mark
```

### 1.3 — Track coverage
```
File                    | Lines | Read | Notes
------------------------|-------|------|------
CoreVault.sol           | 350   | ✅   | weird rounding L142
OracleAdapter.sol       | 120   | ✅   | no staleness check
Governance.sol          | 200   | ✅   | timelock bypass?
...
TOTAL                   | 14222 | 100% |
```

### 1.4 — Draw money flow diagram
```
User ──deposit()──→ Vault ──invest()──→ Strategy
  ↑                   │                    │
  │                   │                    │
  └──withdraw()───────┘                    │
                      ↑                    │
                      └──harvest()─────────┘
                      
Admin ──setStrategy()──→ Vault (TRUST: admin honest?)
Oracle ──getPrice()──→ Vault (TRUST: oracle accurate?)
```

---

## PHASE 2: 30-ITEM TOOL MATRIX (2-4 hours)

### RUN ALL 30. NO SKIP. NO "THIS ONE ISN'T RELEVANT."
### TIMEOUT/FAIL → RETRY WITH DIFFERENT CONFIG. NEVER ABANDON.

```
┌─────────────────────────────────────────────────────────────────┐
│ #  │ TOOL                    │ TIME  │ WHAT IT CATCHES          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  1 │ Slither default         │ 30s   │ reentrancy, overflow,    │
│    │                         │       │ access control, ERC20    │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  2 │ Slither custom logic    │ 30s   │ project-specific logic   │
│    │ detectors (pip plugin)  │       │ (write if needed)        │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  3 │ Semgrep custom + auto   │ 1min  │ pattern-based: unchecked │
│    │                         │       │ return, tx.origin, etc   │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  4 │ Aderyn                  │ 1min  │ Solidity-specific:       │
│    │                         │       │ storage, visibility, etc │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  5 │ Mythril (per-contract)  │ 5-15m │ symbolic exec: overflow, │
│    │ weighted-random +       │ each  │ assertion, reentrancy    │
│    │ state-merging           │       │                          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  6 │ Custom Python scanner   │ 2min  │ project-specific regex:  │
│    │                         │       │ assembly, delegatecall,  │
│    │                         │       │ selfdestruct, etc        │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  7 │ Foundry unit tests      │ 2min  │ existing test suite:     │
│    │ (forge test)            │       │ does it even pass?       │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  8 │ Foundry fuzz 10K+ runs  │ 5min  │ property violations:     │
│    │                         │       │ invariant breaks         │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│  9 │ Foundry invariant +     │ 10min │ stateful invariants:     │
│    │ handler                 │       │ totalSupply == sum, etc  │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 10 │ Foundry fork test       │ 5min  │ real mainnet state:      │
│    │ (mainnet/relevant)      │       │ deployed vs source diff  │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 11 │ Echidna 50K+ calls      │ 15min │ property-based fuzzing:  │
│    │ assertion mode          │       │ random seq of calls      │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 12 │ Medusa 50K+ calls       │ 15min │ coverage-guided fuzzing: │
│    │ + coverage              │       │ explores more paths      │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 13 │ Halmos solver: yices    │ 5-15m │ formal verification:     │
│    │                         │       │ symbolic paths           │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 14 │ Halmos solver: z3       │ 5-15m │ cross-validate with      │
│    │                         │       │ different solver         │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 15 │ Halmos solver: bitwuzla │ 5-15m │ third solver for         │
│    │                         │       │ confidence               │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 16 │ Z3 SMT targeted proofs  │ 10min │ custom constraints:      │
│    │ (Int + BitVec)          │       │ "can X > Y ever?"        │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 17 │ Certora (if API key)    │ 30min │ CVL specs: invariants,   │
│    │                         │       │ rules, methods           │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 18 │ Bytecode disassembly    │ 5min  │ opcode scan: CEI check,  │
│    │ / opcode scan           │       │ hidden logic, proxy      │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 19 │ On-chain storage verify │ 5min  │ deployed storage slots:  │
│    │ (Blockscout/RPC)        │       │ admin, pauser, config    │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 20 │ Event analysis          │ 5min  │ emitted events: are all  │
│    │ (web3.py/ethers.js)     │       │ state changes logged?    │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 21 │ Deployed vs repo verify │ 5min  │ selector diff: is the    │
│    │                         │       │ deployed code = repo?    │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 22 │ Manual line-by-line     │ (P1)  │ 100% scope coverage      │
│    │ (done in Phase 1)       │       │ (counted in Phase 1)     │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 23 │ Economic attack enum    │ 30min │ list ALL ways to profit: │
│    │                         │       │ flash loan, sandwich,    │
│    │                         │       │ donation, governance     │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 24 │ Cross-protocol map      │ 15min │ external deps: what if   │
│    │                         │       │ oracle lies? token rebases?│
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 25 │ Docs-vs-onchain check   │ 15min │ whitepaper says X,       │
│    │                         │       │ code does Y?             │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 26 │ Skill: IRONCLAW_AUDIT   │ ref   │ framework reference      │
│    │ _FRAMEWORK              │       │                          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 27 │ Skill: EXPLOIT_PATTERNS │ ref   │ 11 exploit patterns      │
│    │ _MASTER                 │       │                          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 28 │ Skill: AUDIT_CHECKLIST  │ ref   │ comprehensive checklist  │
│    │ _MASTER                 │       │                          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 29 │ Skill: ECONOMIC_ATTACK  │ ref   │ economic attack vectors  │
│    │ _MASTER                 │       │                          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 30 │ Skill: bug-report-      │ ref   │ acceptance rates:        │
│    │ detection-rules +       │       │ REFUND 75%, OVERFLOW 53% │
│    │ acceptance-rate-data +  │       │ ROUNDING 48%, ORACLE 37% │
│    │ audit-completion-       │       │ REENTRANCY 30%, DOS 24%  │
│    │ protocol                │       │                          │
├────┼─────────────────────────┼───────┼──────────────────────────┤
│ 31 │ Manual Review Engine    │ 2min  │ 16-phase hypothesis      │
│    │ (manual_review.py)      │       │ engine: cross-contract,  │
│    │ --slither auto-detect   │       │ oracle, ERC-4626, proxy, │
│    │                         │       │ bridge, interest, rounding│
└────┴─────────────────────────┴───────┴──────────────────────────┘
```

### TOOL EXECUTION RULES:
```
- ALL 30 run. No "this isn't relevant." No "too heavy."
- Timeout → retry with different config/solver/standalone project
- Halmos crash → split tests per contract (known bug v0.3.3-0.3.4)
- Mythril → use --solc-json, local solc, correct EVM version
- Build fails → create standalone project with minimal deps
- NEVER abandon a tool. NEVER say "skip."
- Log every tool: ran/pass/fail/findings
```

### TOOL OUTPUT LOG (fill during execution):
```
#  │ Tool              │ Status │ Findings │ Notes
───┼───────────────────┼────────┼──────────┼──────────
 1 │ Slither default   │ ✅     │ 3 HIGH   │ 2 FP, 1 real?
 2 │ Slither custom    │ ✅     │ 0        │
 3 │ Semgrep           │ ✅     │ 0        │
 4 │ Aderyn            │ ✅     │ 1 MED    │ FP
 5 │ Mythril           │ ✅     │ 1 HIGH   │ FP (by design)
 ...
30 │ Skills loaded     │ ✅     │ ref      │
```

---

## PHASE 3: TRIAGE TOOL FINDINGS (30 min)

### 3.1 — Collect ALL findings from ALL tools
```
Source          │ Finding                          │ Severity │ Line
────────────────┼──────────────────────────────────┼──────────┼─────
Slither         │ arbitrary-send-eth               │ HIGH     │ L47
Slither         │ divide-before-multiply            │ MED      │ L142
Mythril         │ integer overflow                  │ HIGH     │ L89
Echidna         │ invariant broken: totalX != sum  │ CRIT     │ L201
Halmos          │ assertion fail: sharePrice > 0   │ HIGH     │ L55
...
```

### 3.2 — Classify each finding
```
For each finding:
  TRUE POSITIVE?  → goes to Phase 5 (deep trace)
  FALSE POSITIVE? → document WHY it's FP, dismiss
  NEEDS CONTEXT?  → mark for manual review (Phase 4)
```

### 3.3 — Common FALSE POSITIVES (dismiss fast):
```
- "arbitrary-send-eth" on wallet contract → BY DESIGN (wallet sends ETH)
- "weak-prng" for time period calculation → not security-relevant
- "unused variable" → code quality, not security
- "missing zero-address check" on immutable set in constructor → safe
- "reentrancy" with nonReentrant on all external paths → safe
- "unchecked return" on ETH transfer to EOA → low risk
```

### 3.4 — Tool findings as ENTRY POINTS:
```
Slither says "divide-before-multiply at L142"
→ Read L142 and surrounding 50 lines
→ Maybe the rounding issue is part of a bigger accounting bug
→ Maybe the function around L142 has a logic bug Slither can't see
→ Tools point you WHERE to look. Your brain finds WHAT's wrong.
```

---

## PHASE 4: MANUAL REVIEW ENGINE (1-2 hours)

### THIS IS WHERE YOU FIND WHAT TOOLS MISSED.
### Tools catch: reentrancy, overflow, access control, ERC20 issues
### Tools MISS: logic bugs, economic attacks, cross-contract desync,
###             accounting drift, governance abuse, timing attacks

### 4.1 — Run automated hypothesis engine (16 phases)
```bash
python3 [HERMES_HOME]/superagent-v7/tools/manual_review.py <src_dir> --json /tmp/manual_review.json --slither /tmp/slither.json
```
Output: list of HYPOTHESES from 16 phases (60-80% will be false positives — this is normal)

Phases 1-6: money flow, accounting lies, stale state, composition, attacker mindset, patterns
Phases 7-10: cross-contract cycles, multi-tx attacks, oracle manipulation, governance
Phases 11-16: ERC-4626, proxy/upgrade, cross-chain bridge, interest model, rounding, Slither integration

### 4.2 — 6-Phase Manual Analysis (brain work)

```
PHASE A: MAP THE MONEY (already done in Phase 1.4)
  → Review money flow diagram
  → Who controls each exit?
  → What's the trust model?

PHASE B: FIND THE LIES
  → For every "totalX" variable: does totalX == sum(individual X)?
  → Check EVERY function that modifies both
  → Look for: totalX -= (amount - fee) but individual -= amount → DRIFT
  → Look for: balanceOf-based accounting + donate/receive → INFLATION
  → Look for: internal tracker (strategyBalance) vs actual movement → DESYNC

PHASE C: FOLLOW STALE STATE
  → Find all update/settle/accrue/sync functions
  → Check: does EVERY state-changing function call update FIRST?
  → #1 bug source: function that SHOULD call update but DOESN'T
  → Common misses: harvest() skips settleEpoch(), unstake() skips accrue()

PHASE D: BREAK COMPOSITION
  → External call BEFORE state update? (CEI violation)
  → Hook/callback AFTER state change? (can manipulate oracles?)
  → A calls B calls A? (cross-contract reentrancy)
  → Arbitrary .call() to user address? (callback attack)

PHASE E: THINK LIKE ATTACKER
  → Something for nothing? (mint without deposit)
  → Something twice? (double claim/withdraw)
  → Someone else loses so I gain? (dilute, inflate, steal yield)
  → Flash loan? (1-block capital → outsized impact)
  → Repeatable? (one-time = MEDIUM, repeatable = CRITICAL)
  → Profit after gas? (if profit < gas → not exploitable)
  → Multi-tx? (tx1 setup, tx2 exploit — tools can't find these)

PHASE F: GOVERNANCE & ADMIN
  → What can admin do? (rug? freeze? drain?)
  → Timelock? How long? Can it be bypassed?
  → Multi-sig? How many signers?
  → Flash-loan governance? (stake + vote + unstake in 1 tx)
  → "Governance can do X" is NOT a valid dismissal
```

### 4.3 — For each hypothesis that survives:
```
Hypothesis: [description]
Severity: CRITICAL / HIGH / MEDIUM
Attack path:
  1. Attacker does X
  2. State becomes Y
  3. Attacker does Z
  4. Profit = [calculate exact number]
Preconditions:
  - [what must be true for this to work]
  - [is this realistic?]
Counter-arguments:
  - [why might this NOT work?]
  - [does nonReentrant prevent it?]
  - [does access control prevent it?]
Verdict: CONFIRMED / DISMISSED / NEEDS PoC
```

---

## PHASE 5: DEEP TRACE + PoC (2-6 hours)

### For each CONFIRMED or NEEDS PoC finding:

### 5.1 — Write Foundry PoC
```solidity
// SPDX-License-Identifier: MIT
pragma solidity 0.8.x;

import "forge-std/Test.sol";
import "../src/VulnerableContract.sol";

contract ExploitPoC is Test {
    VulnerableContract target;
    
    function setUp() public {
        // Deploy or fork
    }
    
    function test_Exploit() public {
        // Step 1: Setup state
        // Step 2: Execute attack
        // Step 3: Assert profit > 0
        
        uint256 balanceBefore = token.balanceOf(attacker);
        
        // ... attack steps ...
        
        uint256 balanceAfter = token.balanceOf(attacker);
        assertGt(balanceAfter, balanceBefore, "No profit");
        
        emit log_named_uint("Profit", balanceAfter - balanceBefore);
    }
}
```

### 5.2 — Run PoC
```bash
forge test --match-test test_Exploit -vvvv
```

### 5.3 — If PoC passes:
```
- Calculate exact profit in USD
- Determine severity:
  CRITICAL = permissionless + profitable + repeatable
  HIGH     = permissionless + profitable (one-time) OR
             permissionless + fund lock/DoS (permanent)
  MEDIUM   = requires admin action OR conditional OR low profit
  LOW      = edge case, griefing, informational
- Check: is this in scope? (not excluded by bounty rules)
- Check: is this a duplicate? (search prior audits)
```

### 5.4 — If PoC fails:
```
- WHY did it fail?
- Is the hypothesis wrong? → dismiss
- Is the PoC wrong? → fix and retry
- Is there a mitigation you missed? → document
```

### 5.5 — Cross-validate with tools
```
- Does Slither/Mythril/Echidna also flag this?
- Does Halmos prove/disprove the property?
- Does Z3 confirm the constraint is satisfiable?
- If tools say safe but manual says bug → re-examine manual
- If tools say bug but manual says safe → re-examine tools
```

---

## PHASE 6: VERDICT (30 min)

### 6.1 — Final checklist (ALL must be YES before verdict):
```
□ ALL 30 tools ran (or documented why blocked + retry attempted)
□ ALL files read line-by-line (100% coverage)
□ ALL tool findings triaged (TP/FP documented)
□ Manual review 6-phase completed
□ ALL hypotheses traced (confirmed/dismissed with reasoning)
□ PoC written for every confirmed finding
□ Profit calculated for every confirmed finding
□ Severity assessed honestly (no overclaim)
□ Scope verified (finding is in-scope)
□ Duplicate check done (prior audits searched)
□ Economic attack enumeration complete
□ Cross-protocol interaction map done
□ Governance/admin worst-case analyzed
□ Upgrade/proxy vectors checked
□ Cross-chain vectors checked (if applicable)
```

### 6.2 — Verdict format:
```
═══════════════════════════════════════════════
AUDIT VERDICT: [Protocol Name]
═══════════════════════════════════════════════
Scope: X contracts, Y lines, Z chains
Tools: 30/30 ran (N blocked: [reason])
Coverage: 100% lines read

FINDINGS:
  CRITICAL: N
  HIGH: N
  MEDIUM: N
  LOW: N (not submittable)
  INFO: N

SUBMITTABLE: N findings
  1. [Title] — [Severity] — [Profit]
  2. ...

NOT SUBMITTABLE:
  - [Finding] — [Reason: out of scope / admin action / duplicate]

BLOCKED:
  - [Tool] — [Reason: no API key / dependency hell / etc]
═══════════════════════════════════════════════
```

### 6.3 — NEVER say "done" until:
```
- User says done
- OR every item in 6.1 checklist is YES
- "I think I'm done" is NOT done
- "Probably nothing else" is NOT done
- If you can still think of a vector you haven't tried → NOT done
```

---

## ANTI-PATTERNS (things I've done wrong before)

```
❌ Saying "FINAL VERDICT" after 10 tools (should be 30)
❌ Asking "mau pivot?" before exhausting all vectors
❌ Skipping Halmos because "it's slow"
❌ Dismissing Slither finding without reading the code around it
❌ Running manual review BEFORE tools (wastes brain on low-hanging fruit)
❌ Claiming "0 findings" without PoC-attempting every hypothesis
❌ Stopping because "the protocol has prior audits" (prior audits miss things)
❌ Not retrying a failed tool (timeout ≠ "doesn't work")
❌ Treating "governance can do it" as a valid dismissal
❌ Not calculating profit ("this might be exploitable" is NOT a finding)
```

---

## SPEED OPTIMIZATIONS

```
1. Template project: pre-configured Foundry/Halmos/Echidna/Medusa
   → cp -r /tmp/template-project /tmp/<new>-audit/
   → Saves 10-15 min setup per audit

2. Parallel tools: run independent tools simultaneously
   → Slither + Semgrep + Aderyn + custom scanner (all static, parallel)
   → Echidna + Medusa (both fuzzers, parallel)
   → Halmos yices + z3 + bitwuzla (parallel if RAM allows)

3. Priority reading: core contracts first, interfaces last
   → Money-touching code > helpers > interfaces > tests

4. Time-boxing: 
   → Phase 0: 30 min hard cap
   → Phase 1: 3 hours hard cap (then move on, come back if needed)
   → Phase 2: 4 hours hard cap (retry failures within this window)
   → Phase 4-5: no cap (this is where findings live)

5. run-all-tools.sh: 1 command for the 30-item matrix
   → bash [HERMES_HOME]/superagent-v7/tools/run-all-tools.sh <src_dir>
```

---

## DAILY ROUTINE (skill building)

```
07:00 — Read 1 accepted C4/Sherlock bug report
        → Reconstruct the attack in your head BEFORE reading the PoC
        → Compare your reconstruction with the actual
        → Note: what pattern did you miss?

09:00 — Hunt 1 live contract (6-phase framework)
        → Pick from Immunefi/Cantina/Sherlock
        → Time-box: 2 hours max
        → Write findings even if 0 (practice documentation)

12:00 — Verify manual findings vs tools
        → Run Slither/Mythril on what you reviewed
        → Did tools catch what you caught?
        → Did tools catch what you MISSED?

15:00 — Re-drill (timed)
        → Pick a drill from manual-review-drills/
        → Beat your previous time
        → Find at least 1 thing you missed last time

18:00 — Update pattern library
        → New pattern discovered? Add to EXPLOIT_PATTERNS_MASTER
        → New tool quirk? Add to audit-tooling-pitfalls
        → New false positive type? Add to triage rules
```
