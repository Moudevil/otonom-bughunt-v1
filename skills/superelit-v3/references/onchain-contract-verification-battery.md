---
name: onchain-contract-verification-battery
description: >-
  On-chain contract verification battery: source retrieval (Blockscout V2 keyless → GitHub raw → bytecode fallback), EIP-1967 proxy slots, storage layout reading, dynamic array unpacking, bytecode-level CEI verification, EIP-1167 minimal proxy, Gnosis Safe detection, deployed-vs-repo selector diff. Ported + hardened from superagent v7. The "triagers re-run this; if it doesn't reproduce, the report dies" discipline.
tags:
  - web3
  - onchain
  - verification
  - bytecode
  - blockscout
  - proxy
  - methodology
---

# ⛓️ ON-CHAIN CONTRACT VERIFICATION BATTERY (BLACKBOX / CLOSED-SOURCE / LIVE-STATE)

**Placement:** P3/P4 when the target is a deployed contract (bug-bounty scope), source is closed, or you must prove the finding against LIVE on-chain state. Also mandatory in P6 (live re-verify) for any on-chain finding.

> Doctrine (from superagent): **triagers re-run your verification steps. If they don't reproduce, your report dies.** Every claim must be backed by a `cast`/RPC command a stranger can copy-paste.

---

## O-1 SOURCE RETRIEVAL DECISION TREE (current reality, 2026)

1. **Blockscout API V2 — FIRST.** Keyless, free, reliable for ETH mainnet (incl. multi-chain deployed contracts).
   `curl https://eth.blockscout.com/api/v2/smart-contracts/$ADDR` → `source_code` + `additional_sources`.
2. **GitHub raw** — if the repo is public and matches deployed bytecode (verify: `cast code` hash vs repo build).
3. **Bytecode-only fallback** — `cast code $ADDR` + selector ID (`cast sig`, 4byte.directory family) + disassembly (O-4). 15-min time-box, then pivot.
4. **NOT reliable right now:** Sourcify V1 (BROWNOUT until 2027-01-08 → 503), Sourcify V2 (metadata only), Etherscan V2 (needs API key, Cloudflare-gated). Web Archive for docs behind Cloudflare/Vercel.

---

## O-2 PROXY / UPGRADE IDENTIFICATION (EIP-1967)

```bash
cast storage $ADDR 0x360894e13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc  # implementation
cast storage $ADDR 0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5dd3  # admin
cast storage $ADDR 0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50  # beacon
```
- If impl slot non-zero → UUPS/Transparent proxy. Then audit the IMPL, not the proxy.
- **Uninitialized impl check:** does the impl contract have `_disableInitializers()`? If not → anyone can initialize the impl → potential takeover of future proxies.
- **Reinitialization:** `initializer` vs `onlyInitializing` — can a second init reset critical state?

---

## O-3 STORAGE LAYOUT READING (the "decompile the state" skill)

```bash
cast storage $ADDR $SLOT
# Dynamic array: length at slot N; element i at keccak256(abi.encode(N)) + i
# Mapping: value at keccak256(abi.encode(key, slot))
# EIP-1967 slots above; ERC-7201 namespaced slots for newer OZ.
```
- Compare on-chain storage vs repo layout → **storage collision / layout incompatibility** findings.
- `withdrawalDelayBlocks` uninitialized after an upgrade → delay=0 (EigenLayer-class bug). Read slots, don't trust docs.

---

## O-4 BYTECODE-LEVEL VERIFICATION (the anti-FP discipline)

```bash
# Disassembly that SKIPS PUSH data (PUSH1-PUSH32 = 0x60-0x7f → skip 1+(op-0x5f) bytes)
# Without this you get false-positive SELFDESTRUCT etc (proven: FP=371 on Kiln raw scan).
cast disassemble $ADDR

# CEI violation check: SSTORE-before-CALL
cast disassemble $ADDR | grep -nE "SSTORE|CALL"

# EIP-1167 minimal proxy: 45-byte pattern
cast code $PROXY | wc -c   # ~45 bytes → minimal proxy

# Gnosis Safe detection
cast sig "execTransaction(address,uint256,bytes,uint8,uint256,uint256,uint256,address,address,bytes)"  # 6a761202
cast call $SAFE "getThreshold()(uint256)"; cast call $SAFE "getOwners()(address[])"

# Deployed-vs-repo selector diff
cast selectors --interface IContract.sol
```

---

## O-5 LIVE-STATE PROOF (for P6 / report)

```bash
cast code $ADDR | wc -c                          # deployed bytecode exists
cast call $ADDR "getter()(type)" --rpc-url $RPC   # live getter read
cast storage $ADDR $SLOT --rpc-url $RPC           # live slot read
cast balance $ADDR --rpc-url $RPC                 # funds at risk
```
- Always pin `--block-number` when the finding is block-dependent (reproducibility).
- Record RPC URL + block in the evidence (P4.6 / SHA256 manifest).

---

## O-6 DELIVERABLES

1. `recon/web3_contracts.tsv` — addr, chain, source-status (blockscout/github/bytecode), proxy?, impl addr, slots of interest.
2. `state/web3_model.md` — storage map, selector diff, CEI verdicts.
3. Evidence: raw `cast` outputs → `evidence/F-XX_*/stepN_<action>_RAW.txt` + SHA256 manifest.
4. Closed-source findings → bytecode-level PoC (selector-level call sequence), never source-level claims.
