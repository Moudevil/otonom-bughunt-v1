---
name: web3-solana-audit
description: "Audit keamanan program & runtime Solana/Anchor: signer/owner check, PDA canonical bump & seed collision, account confusion, arbitrary CPI, lamport accounting."
---

# Web3 Solana & Anchor Program Audit

## Tujuan & Batas Cakupan
- Khusus ekosistem **Solana** (native Rust & Anchor). Tidak tumpang tindih dengan `web3-solidity-audit` (EVM) maupun `web3-cosmos-abci-halt` (Cosmos).

## Checklist Kerentanan Solana/Anchor
1. **Missing Signer / Owner Check**: pastikan setiap akun sensitif memverifikasi `is_signer` dan `owner == expected_program_id`.
2. **Account Confusion & Type Cosplay**: cek diskriminator Anchor 8-byte, *reinitialization* akun yang sudah aktif, dan *closing account* (nolkan data + cegah *revival* di transaksi yang sama).
3. **PDA & Bump Canonicalization**: wajib gunakan *canonical bump* (`find_program_address`) dan cegah *seed collision* antar tipe akun.
4. **Arbitrary CPI**: verifikasi `program_id` tujuan sebelum `invoke`/`invoke_signed`, serta batasi akun *writable* yang diteruskan.
5. **Aritmetika & Lamport/Rent**: cek `checked_*` arithmetic, *precision loss*, dan manipulasi *lamport/rent-exemption*.
