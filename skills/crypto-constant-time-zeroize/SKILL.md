---
name: crypto-constant-time-zeroize
description: Audit timing side-channel (constant-time) dan secret zeroization pada kode kriptografi, signer, MPC/TSS, dan wallet (Go/Rust/C/C++).
---

# Cryptographic Constant-Time & Secret Zeroization Audit

## Tujuan & Batas Cakupan
- Khusus kode **kriptografi, signer, keystore, MPC/TSS, ZK, dan manajemen kunci** (Go/Rust/C/C++).

## Checklist Audit
1. **Timing Side-Channel**: deteksi percabangan (`if`/`switch`), indeks tabel/array, atau perbandingan (`==`, `bytes.Equal`, `memcmp`) yang bergantung pada secret key/nonce/MAC; pastikan memakai primitif *constant-time* (`subtle.ConstantTimeCompare`, `subtle::ConstantTimeEq`).
2. **Secret Zeroization**: periksa apakah private key, seed, atau shared secret dihapus dari memori setelah dipakai, dan pastikan penghapusan tidak dioptimasi habis oleh compiler (gunakan `zeroize` di Rust, `explicit_bzero`/`OPENSSL_cleanse` di C/C++, atau wipe eksplisit di Go).
3. **Nonce & RNG**: pastikan tidak ada reuse nonce (ECDSA/EdDSA/AES-GCM) dan sumber entropi menggunakan CSPRNG kriptografis.
