---
name: web3-cosmos-abci-halt
description: Audit Go/Cosmos SDK & CometBFT ABCI untuk deterministic panic, non-determinisme, dan consensus liveness halt yang dapat dipicu aktor eksternal.
---

# Cosmos SDK & CometBFT ABCI Panic Halt Review

## Tujuan & Batas Cakupan
- Khusus protokol **Go / Cosmos SDK / CometBFT** (ABCI lifecycle). Tidak tumpang tindih dengan skill EVM atau Solana.

## Alur Audit Wajib
1. **Enumerasi Method ABCI Produksi**: daftar seluruh jalur `CheckTx`, `DeliverTx`, `BeginBlock`, `EndBlock`, `PrepareProposal`, `ProcessProposal`, dan `MsgServer` yang dapat dipicu transaksi non-privileged.
2. **Jalur Panic Deterministik**: cari `panic(...)`, `Must*`, *nil pointer dereference*, *slice out-of-bounds*, *division by zero*, atau *overflow* yang tidak tertangkap `recover()` di `BaseApp` (terutama di `BeginBlock`/`EndBlock` yang langsung menghentikan chain).
3. **Non-Determinisme Konsensus**: iterasi `map` Go tanpa sort, penggunaan `time.Now()`, floating point, atau goroutine race yang mempengaruhi state root.
4. **Verifikasi**: buktikan dengan unit/integration test Go minimal yang memicu panic/halt menggunakan aktor eksternal in-scope.
