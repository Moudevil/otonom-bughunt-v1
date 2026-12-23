---
name: web3-formal-symbolic
description: Symbolic execution & formal verification (Halmos, Certora CVL, Kani) and Node/Protocol state-transition verification (go_fuzz, cargo_fuzz, proptest, Apalache).
---

# Symbolic Execution, Formal Verification & Protocol-Level Auditing

## Step 1: Symbolic Execution & Formal Verification
- **Halmos (Foundry-style symbolic)**: tulis `check_*` pada fungsi kritis (`mint`, `withdraw`, `delegate`, `upgrade`). Jalankan via `web3_run_halmos` dengan `--loop 3` dan `--solver-timeout-assertion 30000` untuk mencegah *state explosion*.
- **Certora (CVL)**: tulis rule formal untuk invariant inti (`noFreeMint`, `solvency`) dan jalankan via `certoraRun` (prover berjalan di cloud Certora).
- **Kani (Rust)**: tulis `#[kani::proof]` dengan `#[kani::unwind(N)]` pada fungsi state transition terisolasi. Jalankan via `web3_run_rust_protocol` (`mode: "kani"`).

## Step 2: Level Node / Protokol (Kasus Journaling & Rollback)
- **Go Node (ArbOS/Nitro/geth)**: jalankan `web3_run_rust_protocol` (`mode: "go_fuzz"`).
- **Rust Node (Reth/Stylus/revm)**:
  - `mode: "proptest"` untuk properti murni (journaling, snapshot/revert).
  - `mode: "cargo_fuzz"` (`-jobs=4 -workers=4 -rss_limit_mb=4096`) pada crate state transition terisolasi.
- **TLA+ / Apalache**: modelkan state machine + rollback (`revert ⇒ pre-state`) dan verifikasi via `web3_run_apalache` (`-Xmx6g`, `length: 5`).
- **Ingat batas formal**: formal verification hanya membuktikan *"sesuai spec"* — selalu periksa *spec gap* dan *emergent behavior* antar komponen.