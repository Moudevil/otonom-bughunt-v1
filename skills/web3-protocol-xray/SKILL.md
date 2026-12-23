---
name: web3-protocol-xray
description: "Pre-audit protocol reconnaissance: arsitektur, trust boundaries, integrasi eksternal, inventaris invariant awal, dan risk surface."
---

# Web3 Protocol X-Ray (Pre-Audit Reconnaissance)

## Tujuan & Batas Cakupan
- Dipakai di **fase awal** sebelum menulis fuzz harness atau berburu bug.
- **Tidak tumpang tindih** dengan `web3-stateful-invariant` (skill ini memetakan arsitektur & invariant awal; `web3-stateful-invariant` mengeksekusi fuzzing Foundry/Echidna).

## Checklist Wajib
1. **Peta Arsitektur & Aktor**: daftar kontrak/modul inti, peran (*user*, *keeper*, *relayer*, *governor*, *oracle*), dan batas kepercayaan (*trust boundaries*).
2. **Aliran Nilai & Aset**: petakan seluruh jalur *mint*, *burn*, *deposit*, *withdraw*, *borrow*, *liquidate*, *bridge*, dan *fee*.
3. **Integrasi Eksternal**: ERC20 non-standar (fee-on-transfer, rebasing, 6-decimal, pausable), oracle (Chainlink/TWAP/Pyth), bridge, dan callback eksternal.
4. **Draf Invariant & Risk Surface**: catat 5–10 invariant bisnis inti + area paling berisiko untuk diteruskan ke `protocol-entry-point-analysis` dan `web3-stateful-invariant`.
