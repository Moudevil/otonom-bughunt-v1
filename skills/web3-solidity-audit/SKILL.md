---
name: web3-solidity-audit
description: "Checklist audit kerentanan EVM/Solidity: reentrancy, ERC4626 inflation/rounding, oracle/TWAP, flash-loan, EIP-712 replay, proxy storage, access control."
---

# Web3 Solidity & EVM Vulnerability Audit

## Tujuan & Batas Cakupan
- Menyediakan **taksonomi kelas bug Solidity/EVM** sebagai sumber hipotesis audit manual maupun PoC.
- **Tidak tumpang tindih** dengan `web3-stateful-invariant` (fuzzer/Handler) maupun `web3-formal-symbolic` (Halmos/Certora).

## Kelas Kerentanan Prioritas
1. **Reentrancy & Read-Only Reentrancy**: cek CEI (*Checks-Effects-Interactions*), hook ERC777/ERC721/ERC1155, dan *view function* yang membaca state belum konsisten.
2. **Akuntansi & Pembulatan**: *ERC4626 first-depositor inflation*, *rounding direction* (selalu rugikan penyerang, bukan protokol), *dust shares*, *share price manipulation* via donasi langsung.
3. **Oracle & Flash Loan**: spot-price AMM sebagai oracle, *stale price* Chainlink (`updatedAt`, `answeredInRound`), *sequencer uptime feed* L2, manipulasi likuiditas 1-blok.
4. **Otorisasi & Signature**: *missing access control*, `tx.origin`, *signature replay* lintas chain/nonce (`EIP-712` domain separator), *malleability*, `ecrecover == address(0)`.
5. **Upgradeability & Storage**: *uninitialized implementation*, *storage slot collision* pada proxy UUPS/Transparent, `delegatecall` ke target tak tepercaya.
