---
name: web3-mutation-recall
description: Mutation testing (slither-mutate, cargo-mutants) to measure real scanner/test recall and enforce LLM-as-hypothesis-generator discipline.
---

# Mutation Testing Recall & Zero-Hallucination Discipline

## Step 1: Ukur Recall Suite Tes Anda
Jangan pernah menganggap kontrak "aman" sebelum mengukur seberapa banyak bug sintetis yang tertangkap oleh suite invariant Anda:
- **Solidity**: jalankan `web3_run_slither_mutate` (`src_dir: "src/"`, `test_cmd: "forge test"`).
- **Rust**: jalankan `web3_run_rust_protocol` (`mode: "cargo_mutants"`, wajib pakai parameter `file` pada modul kritis seperti `src/journal.rs`).
- Laporkan **Mutation Score (%)** apa adanya. Jika *survived mutants* tinggi pada logika akuntansi/otorisasi, perkuat invariant sebelum menyatakan audit selesai.

## Step 2: Peran LLM = Generator Hipotesis, Bukan Penentu
Alur wajib:
1. LLM membaca kontrak/kode → mengusulkan 20 invariant bisnis + 10 hipotesis celah logika.
2. Ubah menjadi properti Foundry / Echidna / Halmos / Kani / proptest.
3. Fuzzer / Prover mencoba mematahkan properti tersebut untuk menghasilkan **counterexample / PoC deterministik**.
4. **DILARANG** melaporkan temuan tanpa bukti gagal dari fuzzer/prover.
5. Untuk invariant yang tidak bisa dibuktikan statis (mis. *economic logic* atau *emergent behavior*), rekomendasikan aturan **Runtime Invariant Monitor Bot** per blok.