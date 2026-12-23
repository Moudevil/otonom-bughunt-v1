# ✍️ WEB3 SIGNATURE-REPLAY & SIWE/SIWS BATTERY
# S-0..S-12 — signature replay, cross-chain confusion, SIWE/SIWS, EIP-712 domain, nonce abuse
# Source: ported + deepened from SuperAgent v7 (EIP-712/domain-separator masters, COINBASE_ECOSYSTEM, OZ_GOVERNANCE)

---

## WHY THIS FILE
Signature-replay is a top-payout web3 class (SIWE replay, cross-chain replay, EIP-712 domain confusion). SuperElit must OWN it — with fork PoCs and real chain impact.

---

## S-0 — THE SIGNATURE PRIMITIVES (know what you're attacking)
- **EIP-712 typed data:** `domainSeparator = keccak256(EIP712Domain(name, version, chainId, verifyingContract))`. If any field is missing/ignored in verification → replay/confusion.
- **Personal sign (`eth_sign`/`personal_sign`):** signs raw message — NO domain, NO chainId → replayable anywhere.
- **SIWE (EIP-4361):** `Sign-In with Ethereum` — message contains `domain`, `uri`, `nonce`, `issued-at`, `chain-id`. If backend ignores any → replay.
- **SIWS (Sign-In with Solana):** same concept on Solana.
- **Raw ECDSA:** `ecrecover` from `v,r,s` — no domain binding unless contract adds it.
- **ERC-1271:** contract signature validation (smart wallet) — check `isValidSignature`.

---

## S-1 — THE DOMAIN-SEPARATOR HUNT (EIP-712 confusion)
For every `verify(...)` / `_verify(...)` / `ecrecover` / `ECDSA.recover`:
1. Does the contract compute `domainSeparator` with `chainId`? 
   - `keccak256(abi.encodePacked(domainSeparatorV4(), ...))` — good.
   - `keccak256(abi.encodePacked(name, version, chainId, verifyingContract))` — check all 4 present.
2. Is `chainId` HARDCODED (`1`) instead of `block.chainid`? → **cross-chain replay** (same sig valid on any chain).
3. Is `verifyingContract` omitted/zero? → **any-contract replay**.
4. Is the domain a `string` concatenation instead of typed struct? → malleable.

**PoC pattern (cross-chain replay):**
```solidity
// On chain A, get valid signature for order/withdraw.
// Replay same signature on chain B where contract has same address/logic but hardcoded chainId=1.
// If chain B's verify uses chainId=1 (hardcoded) → signature VALID → replay.
```

---

## S-2 — SIWE/SIWS REPLAY (the #1 auth-replay bug)
**Attack flow:**
1. User signs SIWE message (domain=X, uri=Y, nonce=N, iat=T).
2. Backend verifies signature → issues session/JWT.
3. **If backend doesn't validate `domain`/`uri`/`nonce`/`iat`/`chainId`** → attacker replays the SAME signed message elsewhere:
   - **Domain confusion:** sign for `evil.com`, replay against `victim.com` if domain not checked.
   - **Nonce reuse:** if nonce not single-use / not bound to session → replay same sig to mint unlimited sessions.
   - **No expiry:** `iat`/`exp` not enforced → replay old sig forever.
   - **Chain confusion:** sig signed on chain A replayed on chain B if chainId not checked.

**Hunt checklist (backend):**
- [ ] `domain` validated against request Host?
- [ ] `uri` validated?
- [ ] `nonce` single-use + stored server-side + bound to session?
- [ ] `iat`/`exp` enforced (no replay of old sig)?
- [ ] `chainId` validated against expected chain?
- [ ] `address` recovery correct (`ecrecover` vs `ECDSA.recover` — malleability)?
- [ ] SIWS (Solana) — same checks on `domain`/`nonce`/`issued-at`?

**PoC:** sign a message with a test wallet → replay it with modified `domain`/`uri`/old `nonce` → if backend accepts → **SIWE replay confirmed**. Prove by minting a second session with the same signature.

---

## S-3 — CROSS-CHAIN / CROSS-DOMAIN SIGNATURE CONFUSION
- **Same contract, 2 chains:** deploy identical logic on mainnet + testnet/L2. Sig valid on one → replay on other (if chainId not in domain).
- **Cross-protocol:** sig intended for protocol A replayed on protocol B (if domain name/verifyingContract not checked).
- **Signature malleability:** `s` in `[1, halfOrder]` not enforced → flip `s`/`v` → same sig, different hash → replay bypass.
- **Nonce not chain-scoped:** nonce counter shared across chains → replay.

**Hunt:** for every signed action (order, withdraw, permit, vote, bridge), check what binds the sig: chainId? verifyingContract? nonce? If ANY missing → candidate.

---

## S-4 — PERMIT / ERC-2612 REPLAY
- `permit` (ERC-2612): `DOMAIN_SEPARATOR` must include chainId + verifyingContract. If contract uses hardcoded domain → replay.
- **Deadline not enforced** (`deadline` ignored) → replay old permit forever.
- **Nonce not incremented** → reuse same permit.
- **Cross-chain permit:** same token deployed on 2 chains with same address + hardcoded domain → permit replayed.

---

## S-5 — GOVERNANCE / VOTE REPLAY
- Vote signatures replayed (no nonce / no deadline / no chain binding).
- **Snapshot-style off-chain votes** replayed on-chain.
- **Timelock / proposal execution** sig replay.

---

## S-6 — BRIDGE / WITHDRAWAL SIGNATURE REPLAY
- Bridge relayers sign withdrawal proofs → replay to double-withdraw (if nonce not consumed).
- **Chain-id confusion in bridge** → same proof valid on 2 chains.
- Hunt: withdrawal/claim functions that verify a signature but don't mark it consumed.

---

## S-7 — THE TOOL MATRIX (run with web3-audit-tooling-battery)
- **Slither:** `--detect ecrecover` (find raw ecrecover), `missing-zero-check`.
- **Aderyn:** signature verification patterns.
- **Foundry fork:** PoC replaying sig on chain B (S-1/S-3).
- **Halmos/Z3:** prove/refute domain-separator binding (F-*).

---

## S-8 — VERIFY (P6 gate) — real impact
- Fork PoC: valid sig on chain A → replay on chain B → state change (withdraw/deposit/vote) succeeds.
- Screenshot: tx hash, before/after, call trace.
- If replay only works cross-chain → document chain + RPC used.

---

## S-9 — ACCEPTANCE-RATE CALIBRATION (from web3-acceptance-rate-data)
- SIWE replay / signature replay acceptance is HIGH when PoC is real (chain impact). 
- Theoretical (no PoC) signature issue = LOW acceptance → don't report without proof.
- Cross-chain replay with working PoC = top-payout (bridge/withdrawal).

---

## S-10 — QUICK CHECKLIST (paste into state/defi_map.md per contract)
```
[ ] EIP-712 domain: chainId present + dynamic (block.chainid)?
[ ] verifyingContract present + checked?
[ ] SIWE: domain/uri/nonce/iat/chainId all validated server-side?
[ ] Nonce single-use + consumed?
[ ] Deadline/expiry enforced?
[ ] ecrecover malleability (s range, v check)?
[ ] Cross-chain: same contract/address on multiple chains?
[ ] Permit/ERC-2612 domain correct?
[ ] Bridge/withdraw sig consumed?
[ ] Fork PoC: replay on chain B works?
[ ] Severity calibrated vs acceptance data
```

---

## S-11 — SIWE/SIWS OFF-CHAIN (backend) HUNT — the webapp side
- SIWE is often used for webapp login (web3 wallets). Backend bugs:
  - **No domain check** → phishing sig replayed.
  - **Nonce not tied to session** → replay.
  - **JWT issued from sig without expiry** → stolen sig = permanent session.
  - **Chain not validated** → sig from testnet replayed on mainnet.
- Hunt via: read the auth endpoint, sign with test wallet, replay with modified params.

---

## S-12 — LINK TO OTHER BATTERIES
- Cross-chain replay → web3-defi-advanced-battery (bridges).
- Reentrancy × replay → web3-reentrancy-battery R-8.
- Formal proof of domain binding → web3-formal-verification-battery F-*.
- Acceptance data → web3-acceptance-rate-data.
