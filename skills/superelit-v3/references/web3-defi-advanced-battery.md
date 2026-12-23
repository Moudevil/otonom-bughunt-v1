---
name: web3-defi-advanced-battery
description: >-
  Advanced Web3/DeFi battery: flash loan attacks, oracle manipulation, MEV/frontrunning, bridge replay, ERC-4626 vault exploits, governance attacks, liquidation cascades. For complex DeFi protocols beyond basic reentrancy.
tags:
  - web3
  - defi
  - flash-loan
  - oracle
  - mev
  - bridge
  - erc4626
  - methodology
---

# 💰 WEB3/DEFI ADVANCED BATTERY (Flash Loans, Oracle Attacks, MEV, Bridges)

**Placement:** Run when P1/P2 identifies: DeFi protocol (AMM, lending, yield, vaults), bridges, oracles, governance, ERC-4626 vaults, or complex multi-step DeFi integrations.

**Environment:** FORK first (Anvil/Hardhat fork of mainnet state). Mainnet only with explicit scope + safe limits.

**Severity escalation path:** theoretical → fork PoC → testnet (if available) → mainnet (only with scope).

---

## D-0 PROTOCOL MAPPING (before any attack)

### D-0.1 Identify protocol type & critical functions
- **AMM DEX** (Uniswap, Curve, Balancer): swap, add/remove liquidity, flash swaps.
- **Lending** (Aave, Compound): deposit, borrow, repay, liquidate, flash loans.
- **Yield/Vault** (Yearn, ERC-4626): deposit, withdraw, harvest, rebalance.
- **Bridge** (Multichain, Wormhole, LayerZero): deposit, bridge, claim, relay.
- **Oracle** (Chainlink, Pyth, TWAP): price feeds, update frequency, staleness check.
- **Governance** (Compound Governor, DAOs): propose, vote, execute.

### D-0.2 Extract protocol invariants
Each type has expected invariants. Violation = exploit:
- AMM: `x * y = k` (constant product).
- Lending: collateral_value ≥ borrow_value * LTV_ratio.
- Vault: shares_to_assets conversion is fair (no first-depositor grief).
- Oracle: price reflects recent trade volume, not single-tx manipulation.
- Bridge: message verified by sufficient validators/finality.

### D-0.3 Code review targets (Slither + manual)
```bash
slither . --print contract-summary
slither . --print human-summary
slither . --detect reentrancy-eth,reentrancy-no-eth,unchecked-transfer,weak-prng
```
Look for: external calls before state updates, missing oracle staleness checks, unsafe permit()/signature validation, flash loan callback handlers.

Deliverable: `state/defi_map.md` — protocol type, critical functions, invariants, oracle source, bridge validator set.

---

## D-1 FLASH LOAN ATTACKS (borrow massive liquidity, attack, repay, profit)

### D-1.1 Flash loan sources
- Aave: `flashLoan()` — fees 0.09%.
- dYdX: SoloMargin `operate()` — no fee.
- Uniswap V3: `flash()` — fee 0.01–1%.
- Balancer: `flashLoan()` — 0 fee.

### D-1.2 Attack patterns (run all)

**Pattern A — Price manipulation (AMM → oracle)**:
1. Flash loan large amount of token A.
2. Dump on AMM pool to crash price.
3. Exploit protocol that reads this price (lending, vault, synthetic).
4. Buy back token A at crashed price.
5. Repay flash loan + profit.

**Pattern B — Collateral inflation (lending)**:
1. Flash loan stablecoin.
2. Deposit as collateral on lending platform.
3. Borrow maximum against it.
4. Use borrowed funds to manipulate collateral price up.
5. Borrow even more (now over-leveraged).
6. Walk away or liquidate at profit.
7. Repay flash loan, keep excess.

**Pattern C — Vault/yield exploit**:
1. Flash loan underlying asset.
2. Deposit to vault (get shares).
3. Manipulate vault's internal accounting or oracle.
4. Withdraw more than deposited.
5. Repay flash loan.

### D-1.3 PoC on fork (Foundry example)
```solidity
// test/FlashLoanExploit.t.sol
function testExploit() public {
    vm.createSelectFork("mainnet");
    FlashLoanExploit exploit = new FlashLoanExploit();
    uint256 amount = 1000000e18; // 1M DAI
    exploit.attack(amount);
    assertGt(exploit.profit(), 0);
}
```
**Proof standard:** show pre/post balances, profit amount, transaction hash on fork.

---

## D-2 ORACLE MANIPULATION

### D-2.1 Oracle types & vulnerabilities

**Type 1 — AMM spot price (most vulnerable)**:
- Reads `pool.getReserves()` directly → trivially manipulated with large swap.
- **Attack**: flash loan → swap huge amount → read manipulated price in victim protocol → profit.

**Type 2 — TWAP (Time-Weighted Average Price)**:
- Safer, but: short TWAP windows (< 30min) can still be manipulated with sustained pressure, or if liquidity is thin.
- **Check**: `period = 60` (seconds?) vs `period = 3600` (1 hour)?

**Type 3 — Chainlink**:
- Check: stale price (`updatedAt < block.timestamp - heartbeat`), sequencer uptime (L2s), decimal mismatches.
- **L2 sequencer risk**: if sequencer is down, protocol should pause. Missing check = attack window.

**Type 4 — Custom oracle (relayers, multi-sig)**:
- Who are relayers? Can they be compromised? Insufficient sig threshold?

### D-2.2 PoC pattern
```solidity
// Simulate oracle manipulation
function testOracleAttack() public {
    vm.createSelectFork("mainnet", BLOCK_NUMBER);
    // 1. Check oracle price
    uint256 priceBefore = oracle.getPrice();
    // 2. Execute manipulation (flash swap or large trade)
    uniswap.swap(0, hugeAmount, ...);
    // 3. Read manipulated price
    uint256 priceAfter = oracle.getPrice();
    // 4. Exploit protocol at manipulated price
    victim.liquidate(target);
    assertGt(attacker.balance, startBalance);
}
```

### D-2.3 Never-skip list (oracle)
- [ ] Check staleness validation (`updatedAt` threshold).
- [ ] Check decimal precision (`decimals()` match between token and oracle).
- [ ] Check if price is from single pool vs multi-source median.
- [ ] L2: sequencer uptime check exists?
- [ ] TWAP: window length sufficient vs liquidity depth?

---

## D-3 MEV (Maximal Extractable Value) — Frontrunning, Sandwich, Backrunning

### D-3.1 Frontrunning (see tx in mempool → execute before it)
**Targets:**
- DEX arbitrage opportunities (price differences across pools).
- Oracle update transactions (liquidate before price corrects).
- NFT mints (rare traits, limited supply).
- Governance votes (vote first on contentious proposal).

**PoC on fork:**
```javascript
// Simulate mempool monitoring
provider.on("pending", async (tx) => {
    if (isArbitrage(tx)) {
        const frontrunTx = buildSimilarTxWithHigherGas(tx);
        await provider.sendTransaction(frontrunTx);
        await provider.sendTransaction(tx); // backrun
    }
});
```

### D-3.2 Sandwich attack (most common MEV)
**Setup:**
1. Victim submits swap on DEX (visible in mempool).
2. Attacker frontruns: buy same token (price up).
3. Victim's tx executes (price up more).
4. Attacker backruns: sell token (profit from price difference).

**PoC:**
```solidity
// In Foundry
contract Sandwicher {
    function sandwich(VictimTx memory victimTx) external {
        // Frontrun
        uniswap.swap(tokenIn, amount, ...);
        // Execute victim
        victimTx.execute();
        // Backrun
        uniswap.swap(tokenOut, amount, ...);
    }
}
```

### D-3.3 Backrunning (liquidation, arbitrage after tx)
- After large DEX trade → arbitrage across pools to rebalance.
- After oracle update → liquidate undercollateralized positions before others.

### D-3.4 Defenses to check (absence = vuln)
- Private mempool (Flashbots Protect) — if not used, public mempool = MEV-able.
- Slippage protection (tight `amountOutMin`) — loose = sandwichable.
- Commit-reveal schemes (bids, votes) — if direct, front-runnable.

---

## D-4 BRIDGE ATTACKS

### D-4.1 Message replay / double-spend
**Scenario:** bridge processes same deposit twice on destination chain.
**Root cause:** missing nonce/message-id tracking, or message hash collision.

**Test:**
```solidity
function testBridgeReplay() public {
    // 1. Deposit on source chain
    bridge.deposit(token, amount, destChain);
    bytes32 msgHash = bridge.getMessageHash(...);
    // 2. Claim on destination
    destBridge.receiveMessage(msgHash, amount, recipient);
    // 3. Try to claim AGAIN with same hash
    destBridge.receiveMessage(msgHash, amount, recipient); // should revert
}
```

### D-4.2 Validator/relayer compromise
- Multi-sig threshold too low (e.g., 2/5)? Collusion risk.
- Single validator can forge messages? Critical.

### D-4.3 Insufficient finality
- Bridge relies on source chain finality but accepts messages before finality confirmed?
- Test: reorganize source chain, see if bridge still honors message.

### D-4.4 Cross-chain signature confusion (Bible-29 overlap)
- Same signature/validator key used across multiple bridges/domains?
- Exploit: get valid signature on chain A, replay on chain B.

---

## D-5 ERC-4626 VAULT EXPLOITS

### D-5.1 First-depositor inflation
**Scenario:** attacker deposits 1 wei, gets 1 share. Donates large amount directly to vault (not via deposit). Now 1 share = huge value. Next depositor gets 0 shares due to rounding.

**Test:**
```solidity
function testFirstDepositor() public {
    // Attacker deposits 1 wei
    vault.deposit(1, attacker);
    // Attacker donates 1M tokens directly
    token.transfer(address(vault), 1_000_000e18);
    // Victim deposits normal amount
    vault.deposit(100e18, victim);
    // Victim gets ~0 shares, loses funds
}
```

**Mitigation check:** does vault use virtual shares/assets offset (OpenZeppelin 4.9+)?

### D-5.2 Withdrawal/rounding errors
- Deposit X, withdraw Y > X due to rounding in share → asset conversion.
**Test:** fuzz deposit/withdrawal amounts, check for free wei extraction.

### D-5.3 Yield source manipulation
- If vault yield comes from manipulatable strategy (AMM LP, lending), attacker manipulates strategy → vault loss.

---

## D-6 GOVERNANCE ATTACKS

### D-6.1 Flash loan voting
**Scenario:** borrow massive governance tokens via flash loan → vote on malicious proposal → execute → profit.

**Test:**
```solidity
function testFlashVote() public {
    // 1. Flash loan gov tokens
    aave.flashLoan(govToken, hugeAmount, ...);
    // 2. Vote (weight = current balance)
    governor.castVote(proposalId, 1);
    // 3. Repay loan in same tx (after vote recorded)
}
```

**Mitigation:** voting should use snapshot (historical balance), not current.

### D-6.2 Proposal spam / execution grief
- Attacker spams proposals to exhaust governance attention or emergency response time.

### D-6.3 Timelock bypass
- Can proposal execute immediately without timelock delay?
- Can guardian bypass timelock in "emergency" (too broad)?

---

## D-7 LIQUIDATION CASCADES

**Scenario:** manipulate price down → trigger liquidations en masse → further price drop → buy liquidated collateral cheap.

**Setup:**
1. Identify lending platform with thin liquidity collateral.
2. Flash loan + dump collateral on AMM.
3. Positions become undercollateralized.
4. Liquidate them yourself (discount price).
5. Repay flash loan.

**Test on fork:**
```solidity
function testCascade() public {
    // Check liquidation threshold of top positions
    // Manipulate price below their LTV
    // Execute liquidations
    // Assert profit
}
```

---

## 📋 DELIVERABLES (per DeFi engagement)

1. `state/defi_map.md` — protocol type, invariants, oracle/bridge/governance details.
2. PoC contracts (Foundry/Hardhat) in `PoC/web3/`.
3. Findings with mandatory labels:
   - `[Missing TWAP in price oracle] allows [flash loan attacker] to [manipulate price in single tx], resulting in [unfair liquidation of user positions].`
   - `[First-depositor ERC-4626 inflation] allows [attacker] to [steal subsequent depositor funds], resulting in [total vault drain].`
   - `[Flash loan voting in governance] allows [attacker] to [pass malicious proposal with borrowed tokens], resulting in [protocol takeover].`
4. Evidence:
   - Fork block number, pre/post balances, profit amount.
   - Transaction traces showing exploit steps.
   - Slither output files.

---

## ⚠️ DeFi proving notes

- **Fork-first when possible** for safety, but prove real mainnet impact where the finding warrants it.
- Scope is operator-determined (0 GATE TARGET) — bounty vs pentest shapes payout, not whether to proceed.
- Prove the exploit (deepest reachable impact); operator coordinates any ceiling.

---

## 🔗 INTEGRATION

- **Bible-05 (Reentrancy)**: base layer; this battery builds on it.
- **Bible-28/29 (Signature replay)**: bridge validator keys → cross-chain confusion.
- **Bible-27 (IAM)**: bridge relayers = confused deputy on-chain.
- **Bible-32 (Resource exhaustion)**: liquidation cascade = systemic resource abuse.
- **P5 (Chain)**: flash loan + oracle manip + liquidation = full protocol drain chain.

> **Mantra:** DeFi attacks are state machines — find the invariant (x*y=k, collateral≥debt, 1 share = fair value), then find the function that violates it. Fork everything first.
---

# 🧰 DEPTH-INJECTION (from superagent lineage)

## D-8 ERC-4626 VAULT MATH DEPTH (beyond D-5)

- **Virtual-offset magnitude matters, not just existence.** OpenZeppelin ships `+1` shares virtual offset; superagent verified `+1` is INSUFFICIENT — real safety needs `+1e6` (attackable with `+1` via larger first-deposit griefing). When auditing: check the OFFSET VALUE, and test with realistic deposit sizes, not just 1-wei.
- **First-depositor P&L math:** compute attacker-vs-victim P&L. `-1 wei` attacker cost, victim `+1e18` locked. If P&L shows victim loss → inflation confirmed.
- **Withdraw/rounding free-wei extraction:** fuzz `deposit→withdraw` across many pairings; hunt `withdraw(shares) > assets deposited`. Math: `convertToShares` RoundUp vs `convertToAssets` RoundDown mismatch.
- **Rate-limited ERC-4626 (e.g., Spark Savings):** `maxWithdraw < convertToAssets(shares)` → users can't exit on bank-run (aggregate liquidity shortfall). Flying Tulip case (CS-W2).

## D-9 DONATION / BALANCE-OF DESYNC (Basin H-01 class)

- Protocol reads `Token.balanceOf(address(this))` as its accounting source → a **direct `transfer()` donation** (or sync bug) desyncs balance from tracked `sum`.
- **Test:** donate tokens directly to vault → check if share price / accounting jumps without a corresponding internal update.
- **Chained:** donation to inflate share → victim deposit → withdrawal drain.
- Cross-wire: `totalX != sum(individual)` drift check. **This is the #1 highest-acceptance DeFi pattern** (see `web3-acceptance-rate-data.md` row: missing-refund/accounting-drift 75%).

## D-10 NAV / ASYNC VAULT (ERC-7540)

- **NAV staleness:** `maxNavAge` bound — stale price = arbitrage / grief.
- **Trusted-role valuation manipulation:** a privileged relayer sets NAV; if only one role and it's compromisable → 75% cross-user profit possible. Test: is there a deadline / freshness on the NAV write?
- **`idleLiquidity` bounding:** can `portfolioFactor` be inflated above actual assets? Cap check.
- **Collected-cashflow double counting:** cashflow counted on both accrue and collect paths.

## D-11 CROSS-CHAIN DEPTH (beyond D-4)

- **Message replay:** missing nonce / `executed` tracking (Bible-29). Same `msgHash` claimed twice.
- **Unvalidated source-chain ID:** relay accepts a forged source chain → spoof deposit on dest.
- **Chain whitelist + proxy selector-diff:** same contract, different impl per chain, or `deployed vs repo` selector mismatch between chains.
- **Cross-chain signature/domain confusion (Bible-29 deep):** EIP-712 domain separators differing per chain → replay a signature valid on chain A to chain B. Test with `keccak256(abi.encode(name,version,chainId,verify_addr))`.
- **Compose-message ordering (LayerZero):** message order / multicaller interaction.

## D-12 PROXY / UPGRADE DEPTH

- **UUPS `_authorizeUpgrade`** missing or `onlyOwner`-too-broad → arbitrary impl swap.
- **Uninitialized impl (`_disableInitializers` omitted)** → anyone initializes → future-proxy takeover (see `onchain-contract-verification-battery` O-2).
- **Storage-layout incompatibility:** new impl reads old slot layout → corrupted state.
- **V1→V2 regression** (superagent hard-lesson): threshold removed, "virtual shares offset=0", health-check replaced by callback-trust, ReentrancyGuard dropped for a "CEI is sufficient" comment. Diff old vs new bytecode.
- **Upgrade migration gap:** `withdrawalDelayBlocks` uninitialized after M2 upgrade → delay=0 (EigenLayer class).

## D-13 WALLET-DRAINER LITERACY (V1-V5, from on-chain reverse-engineering)

Know the enemy's tooling so you can audit the defense:
- **V1:** basic approval abuse.
- **V2:** main + CREATE2-selfdestruct children (compact deploys).
- **V3:** 8 custom selectors (`init/register/sweep/report/control/inspect/delegate/spawn`).
- **V4:** multi-chain + zero storage + Permit2 + front-run protection `tx.gasprice < block.basefee + threshold` + MAX_BATCH.
- **V5:** pure Huff dispatch, Permit2 signature-based drain, storage-layout matching for DELEGATECALL.
**Audit the target for:** open `approve` (no revoke), bare `transferFrom` with no allowance cap, Permit2 auto-approve surfaces, DELEGATECALL to any user data.

## D-14 POC STANDARD (adopt precisely — triagers re-run this)

```solidity
function testExploit() public {
    uint256 before = asset.balanceOf(attacker);
    // ... attack on fork (vm.createSelectFork("mainnet", <block>)) ...
    assertGt(asset.balanceOf(attacker), before, "No profit");
    emit log_named_uint("Profit", asset.balanceOf(attacker) - before);
}
```
- **Profit > gas** = exploitable; if profit < gas → economic non-viability (downgrade).
- Include **both attack test and fix test**.
- Valid hex addresses with `address(uint160(0x...))`.
- Record fork block + RPC in evidence (reproducibility).

## D-15 LAYERED DEEP-AUDIT (do NOT stop at L1-2 — Flying Tulip lesson, CS-W2)
1. L1 code reentrancy → 2. L2 fork tests → 3. L3 docs-vs-onchain divergence → 4. L4 external dependency → 5. L5 cross-contract → 6. L6 strategy/vault-type identification → 7. L7 withdrawal limits → 8. L8 access-control matrix → 9. L9 pricing fuzz → 10. L10 signature/EIP-712/nonce/replay.
If the obvious layers are clean, the real bug lives at L3+. **Never stop because "code is clean" — see `pivot-ladder-and-deepen-sweep.md` DEEPEN SWEEP.**


---

## 🔁 NEW INTEGRATION LINKS (post-depth-injection)
- **`web3-audit-tooling-battery.md`** — the tool matrix that backs D-8..D-15 (static/fuzz/formal/on-chain).
- **`web3-formal-verification-battery.md`** — Z3/Halmos/Certora proofs for invariant math above.
- **`web3-manual-review-engine.md`** — the 16-phase hypothesis engine for finding D-9..D-12 intersections.
- **`web3-acceptance-rate-data.md`** — prioritize which D-* patterns to hunt by P(accepted).
- **`onchain-contract-verification-battery.md`** — bytecode/proxy/storage verification (O-2..O-4) for D-12/D-13.
- **`web3-case-studies.md`** — Basin/Flying-Tulip/Metric-OMM/Arcadia/Coinbase walkthroughs behind D-8..D-15.
