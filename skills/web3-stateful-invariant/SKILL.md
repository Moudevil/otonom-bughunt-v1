---
name: web3-stateful-invariant
description: Stateful fuzzing + invariant testing (Foundry StdInvariant Handler + ghost variables, Echidna) and Differential testing vs reference spec.
---

# Web3 Stateful Invariant & Differential Testing

## Step 1: Inventarisasi Invariant dalam Bahasa Bisnis (Bukan Kode)
Sebelum menulis tes, dokumentasikan `INVARIANTS.md` berisi properti ekonomi/akuntansi inti:
- `Σ balance == totalSupply` (konservasi supply)
- `vault.totalAssets() <= ghost_sumDeposits` (tidak ada *free money*)
- `sharePrice` tidak turun tanpa kerugian terealisasi (*no free lunch*)
- `debt <= collateral` (solvabilitas posisi)
- `feeCollected <= feeCharged`
- **Atomicity**: `revert ⇒ state identik` (transaksi yang revert tidak boleh mengubah saldo/storage).

## Step 2: Foundry `StdInvariant` + Handler + Ghost Accounting (Deep Multi-Step)
- Bungkus fungsi target di `Handler` dengan `bound(...)` untuk input realistis.
- Wajib sertakan pada `Handler` untuk menangkap bug kompleks 10–50+ langkah:
  - **Multi-actor rotation** (`actor A`, `actor B`, `keeper`, `admin`)
  - **Time & block warping** (`vm.warp`, `vm.roll`) antar epoch/vesting/liquidation
  - **Direct token donation / flashloan hook** (untuk menguji inflasi share ERC-4626 & manipulasi balance)
- Lacak akuntansi ideal di `ghost_*` variables & uji properti atomicity dengan `vm.snapshotState()` + `try/catch` + `vm.revertToState(snap)`.
- Jalankan dalam **2 fase**:
  1. **Fast triage:** `web3_run_foundry_invariant` (`match_test: "invariant_"`, `invariant_runs: 256`, `invariant_depth: 20`) + cek Mutation Score.
  2. **Deep multi-step campaign:** `web3_run_foundry_invariant` (`invariant_runs: 1000`, `invariant_depth: 64`, opsional `fork_url` & `fork_block` untuk interaksi DEX/mainnet) atau `web3_run_echidna` (`seq_len: 80`, `test_limit: 200000`, `corpus_dir: "corpus"`, `workers: 4`).

## Step 3: Differential Testing
- Bandingkan implementasi baru melawan versi lama, model matematis, atau spesifikasi Python (`testFuzz_differential`).
- Untuk protokol/node: jalankan transisi state identik di dua implementasi dan bandingkan `state_root` (menangkap divergensi konsensus & bug journaling).