# 💥 WEB3 REENTRANCY & LOGIC-ATTACK BATTERY
# R-0..R-12 — the #1 money-drain class. Deep, not shallow.
# Source: ported + deepened from SuperAgent v7 (ATTACK_PATTERNS_MASTER, OZ_MASTER, audit track record)

---

## WHY THIS FILE
Reentrancy is the highest-value smart-contract bug class (30% acceptance rate in contests, top payout: DAO 3.6M ETH, PAID H-01s). SuperElit must OWN this class — not just "know what it is", but hunt it systematically with fork PoCs.

---

## R-0 — THE 3 REENTRANCY FAMILIES (know exactly which you're hunting)

| Family | Mechanism | Classic target |
|---|---|---|
| **Classic (single-function)** | External call before state update → re-enter same function | `withdraw()` with `call{value}` before `balances[x]=0` |
| **Cross-function** | Re-enter a DIFFERENT function that shares state | `withdraw()` + `transfer()` both read `balances` |
| **Cross-contract / read-only** | Re-enter via callback (ERC721/ERC777/ERC1155/ERC20 hooks) into another contract sharing storage/slots | ERC777 `tokensReceived` → drain vault; ERC4626 read-only oracle |
| **Cross-chain / cross-protocol** | Same logic deployed elsewhere, or shared liquidity | Bridges, yield aggregators |

**Hunt rule:** for EVERY external call (`call`, `transfer`, `send`, `.transfer()`, low-level `.call`), ask: *"is state updated BEFORE the call? Is there a reentrancy guard? Can a callback reach this or a sibling function?"*

---

## R-1 — STATIC HUNT (5-min sweep, do this FIRST on every contract)
1. `grep -nE "\.call\{value|\.call\(|\.transfer\(|\.send\("` → list all external calls.
2. For each: check **CEI** (Checks-Effects-Interactions) order. Violation = candidate.
3. `grep -nE "nonReentrant|ReentrancyGuard|_status|mutex|lock"` → is there a guard? Where does it apply?
4. Check guard coverage: does the re-entered function have the SAME guard? Cross-function often bypasses single-function guards.
5. Slither: `slither . --detect reentrancy-eth,reentrancy-no-eth` (see web3-audit-tooling-battery T-0).
6. Aderyn: `aderyn .` → flags reentrancy + missing-effects-interaction.

---

## R-2 — THE CALLBACK HUNT (ERC777/ERC721/ERC1155/ERC20-hook)
The highest-payout reentrancy in modern audits. Hunt:
- Contract receives **ERC777** tokens → `tokensReceived` hook fires on transfer → re-enter during `transfer`.
- Contract calls **external contract with hooks** (ERC721 `onERC721Received`, ERC1155 `onERC1155Received`).
- **ERC20 with callback** (custom tokens, e.g. `transferAndCall`).
- **ERC4626** `deposit/withdraw` → `asset.transfer` → token with hooks.
- **Flash-loan callbacks** (Aave `executeOperation`, Balancer `receiveFlashLoan`) → re-enter lending/vault.

**PoC pattern (fork):**
```solidity
// ReentrantAttacker.sol
contract ReentrantAttacker {
    Vault v; uint reentered;
    function attack() external {
        v.deposit{value: 1 ether}();
        v.withdraw(); // triggers callback → re-enter withdraw again
    }
    receive() external payable {
        if (reentered < 5) { reentered++; v.withdraw(); }
    }
}
```

---

## R-3 — CROSS-FUNCTION REENTRANCY (guard bypass)
- Guard on `withdraw()` doesn't protect `transfer()`/`claim()`/`unstake()` that also touch `balances`.
- Hunt: find ALL functions mutating the same storage (balance, shares, rewards). Test re-enter across them.
- **Pattern:** `withdraw()` guarded, but `claimRewards()` unguarded and both read `user.rewards`. Re-enter `claimRewards` from `withdraw`'s call.

---

## R-4 — READ-ONLY REENTRANCY (oracle/price manipulation via reentrancy)
- A contract reads another contract's state DURING a callback (e.g. `vault.totalAssets()` during ERC777 transfer).
- **4626 inflation attack** = read-only reentrancy flavor: attacker deposits first, manipulates `totalAssets`/share price, victim's deposit mints fewer shares.
- Hunt: every external read of a mutable contract inside a callback window.

---

## R-5 — THE FIND-THE-LIE CHECK (per candidate)
For each candidate, run the "lie" test:
1. Can the attacker control the ORDER of calls? (flash loan → deposit → withdraw → callback)
2. Is the balance/state check done BEFORE the external call? (CEI violation)
3. Is there a guard, and does it cover ALL re-entry paths?
4. What's the money path? (attacker profit = ?) — if no profit path, deprioritize.
5. **Write the fork PoC with `assertGt(balanceAfter, balanceBefore, "No profit")`** — mandatory per P4 web3 standard.

---

## R-6 — REENTRANCY × FLASH LOAN (the money multiplier)
- Flash loan gives you capital to re-enter with — turns a "theoretical" reentrancy into a real drain.
- Hunt: contract with reentrancy + any flash-loan source (Aave/Uniswap V3/Balancer) → fork PoC drains with flash-loaned capital.
- **Aave:** `executeOperation(address asset, uint amount, uint fee, ...)` callback.
- **Uniswap V3:** `uniswapV3FlashCallback` / `uniswapV3SwapCallback`.

---

## R-7 — REENTRANCY × GOVERNANCE / TIMELOCK
- Governance proposals execute external calls → re-enter during execution.
- Timelock `executeTransaction` → target call → callback → re-enter timelock queue.
- Hunt: any contract that executes arbitrary external calls (governance, executor, vault router).

---

## R-8 — REENTRANCY × BRIDGE / CROSS-CHAIN
- Bridge: `deposit` on source → `mint` on dest. Re-enter deposit before state update → double-mint.
- Cross-chain replay: same contract logic on 2 chains, nonce not chain-scoped (see web3-signature-replay-battery S-*).
- Hunt: bridges with `nonReentrant` on one function but not the paired one.

---

## R-9 — REENTRANCY IN YIELD / REWARDS / STAKING
- `claimRewards()` → external call to reward token → re-enter `claimRewards` before `rewards[user]=0`.
- `unstake()` → transfer → re-enter `stake()` → double-count.
- **Vault share accounting:** re-enter `deposit` during `withdraw`'s transfer → share price manipulation.

---

## R-10 — THE TOOL MATRIX (run with web3-audit-tooling-battery T-0..T-6)
- **Slither:** `--detect reentrancy-eth,reentrancy-no-eth,reentrancy-benign`
- **Mythril:** `myth analyze` → reentrancy detectors.
- **Echidna/Medusa:** invariant `no_reentrancy_profit()` — fuzz for reentrancy profit.
- **Halmos/Z3:** symbolic execution to PROVE/REFUTE a reentrancy path (web3-formal-verification-battery F-*).
- **Foundry fork:** `forge test --fork-url <RPC>` → run PoC against mainnet state.

---

## R-11 — VERIFY (P6 gate) — must show REAL impact
- Fork PoC passes with `assertGt(balanceAfter, balanceBefore)`.
- Screenshot: before/after balance, tx hash, call trace.
- If PoC can't drain → is it still exploitable for griefing (DoS via reentrancy)? Document severity accordingly.

---

## R-12 — ACCEPTANCE-RATE CALIBRATION (from web3-acceptance-rate-data)
- Reentrancy acceptance ≈ 30% in contests — HIGH severity but LOW acceptance → **don't over-report theoretical reentrancy**. Only report with working PoC.
- Missing-refund / donation-inflation (4626) acceptance ≈ 75% → hunt those FIRST (higher payout per effort).
- Calibrate: a reentrancy with no profit path = informational, not H-01.

---

## QUICK CHECKLIST (paste into state/defi_map.md per contract)
```
[ ] List all external calls (grep .call/.transfer/.send)
[ ] CEI order checked per call
[ ] Guard present? covers ALL re-entry paths?
[ ] ERC777/721/1155/20 hook receivers?
[ ] Flash-loan callback surface?
[ ] Read-only reentrancy (4626/oracle) candidates?
[ ] Cross-function (shared state, diff guards)?
[ ] Fork PoC written + assertGt profit check
[ ] Slither + Aderyn + Mythril run
[ ] Echidna invariant no_reentrancy_profit fuzzed
[ ] Severity calibrated vs acceptance data
```
