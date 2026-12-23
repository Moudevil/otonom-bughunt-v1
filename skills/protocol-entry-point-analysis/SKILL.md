---
name: protocol-entry-point-analysis
description: "Metodologi external-flow-analysis: enumerasi seluruh production entrypoint yang dapat dijangkau eksternal lalu pecah & telusuri tiap alur secara terpisah."
---

# Protocol Entry-Point & External Flow Analysis

## Tujuan & Batas Cakupan
- Memecah repo besar menjadi **alur produksi individual** agar setiap intent fokus dan mendalam (tidak melempar seluruh repo ke satu langkah).

## Langkah Kerja
1. **Enumerasi Ingress Eksternal**: daftar seluruh fungsi `external`/`public` (smart contract), handler RPC/gRPC/HTTP, P2P gossip message, bridge relayer, atau CLI yang menerima input penyerang.
2. **Filter Non-Produksi**: pisahkan kode `test/`, `mock/`, `script/`, *dead code*, dan fungsi *admin-only* yang berada di luar *attacker model*.
3. **Telusuri Alur End-to-End**: untuk setiap entrypoint, petakan jalur `input -> validasi -> mutasi state -> panggilan eksternal -> output/event`.
4. **Serahkan ke Eksekutor**: setiap alur berisiko tinggi dijadikan 1 intent terpisah agar diuji tuntas.
