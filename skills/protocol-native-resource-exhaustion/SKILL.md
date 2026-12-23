---
name: protocol-native-resource-exhaustion
description: Audit keamanan memori C/C++/Rust/Go node & resource exhaustion (OOM, unbounded storage/queue/FD) dengan skor 3-sumbu dampak mainnet.
---

# Native Node Safety & Resource Exhaustion Audit

## Tujuan & Batas Cakupan
- Khusus **node blockchain, daemon, validator, dan komponen native (Go/Rust/C/C++)** untuk bug memori & kelelahan sumber daya (*resource exhaustion*).

## Checklist & Rubrik Skor 3-Sumbu
1. **Permukaan DoS/OOM**: alokasi memori tak terbatas dari input jaringan/RPC, *unbounded map/slice/queue growth*, *file descriptor/connection leak*, *decompression bomb*, atau *algorithmic complexity* O(n^2) pada mempool/P2P.
2. **Keamanan Memori C/C++/Rust `unsafe`**: *buffer overflow*, *use-after-free*, *integer overflow* sebelum alokasi, *out-of-bounds slice*.
3. **Skor Dampak Mainnet (Wajib dicantumkan)**:
   - `attack_reliability` (1=jarang/kondisional, 2=realistis bersyarat, 3=andal tiap dicoba)
   - `network_scale` (1=1 node/user, 2=beberapa node, 3=luas/banyak validator)
   - `mainnet_impact` (0=nihil, 1=terbatas, 2=material non-katastrofik, 3=persistent outage/network-wide halt)
