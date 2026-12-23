---
name: web3-feasibility-blast-radius
description: "Kalibrasi kelayakan & dampak nyata Web3 - Gate G3 (Feasibility & Nominal vs Liquid Value), Gate G4 (Ownership/Authority Blast-Radius Graph), Assumption Ledger, Path Ranking, dan Claim Lint."
---

# Web3 Feasibility (Gate G3), Blast-Radius Graph (Gate G4), Assumption Ledger & Claim Lint

## Tujuan & Batas Cakupan
- Menjembatani celah antara **mekanisme terbukti secara teknis** (*mechanically confirmed*) dengan **kelayakan eksploitasi & dampak riil di mainnet** (*economically & operationally feasible*).
- **Tidak tumpang tindih** dengan `web3-stateful-invariant` (mencari counterexample) maupun `protocol-fp-triage` (triage umum/by-design); skill ini khusus mengkalibrasi **Precondition, Likuiditas Realisasi, Graf Kepemilikan, Ranking Jalur, dan Kontrol Bahasa**.

## 1. Gate G3 — Feasibility & Precondition Audit
Setiap temuan Web3 wajib melewati audit kelayakan dan diberi label eksplisit:
- **`FEASIBLE_NOW`**: dapat dipicu langsung oleh penyerang in-scope hari ini tanpa *cheatcode*, dengan modal/likuiditas realistis (atau *flash loan*) dan profit/dampak bersih positif.
- **`CONDITIONAL`**: mekanisme benar, namun bergantung pada prasyarat eksternal (*time-gate* panjang, kelalaian korban/DAO, kondisi pasar spesifik, atau dapat dicegah murah oleh tim/DAO).
- **`INFEASIBLE_TODAY`**: PoC hanya jalan dengan *cheatcode* tidak realistis (`WHALE.transfer`, `vm.deal` melampaui suplai/likuiditas pasar, atau modal >> nilai realisasi).

**Audit Cheatcode PoC Wajib**: setiap penggunaan `vm.deal`, `deal()`, `WHALE.transfer`, `vm.prank`, `vm.warp`, `vm.roll` wajib dicatat dan diuji apakah memiliki padanan nyata di mainnet (mis. flash loan atau likuiditas DEX).

## 2. Nominal vs Liquid Realizable Value
- Jangan pernah menyamakan **saldo nominal** dengan **nilai realisasi**.
- Hitung *realizable liquid value* setelah memperhitungkan kedalaman likuiditas DEX/pool, *slippage*, biaya *flash loan*/gas, dan pembatasan *withdraw/timelock*. Severity wajib mengikuti **nilai realisasi**, bukan nominal.

## 3. Gate G4 — Ownership & Authority Blast-Radius Graph
- Jangan berhenti menghitung saldo ETH/token di 1 kontrak target saja!
- Wajib enumerasi **seluruh kontrak hilir** di mana target memegang peran: `owner()`, `admin()`, `governance()`, `timelock()`, `proxyAdmin()`, `minter()`, `pauser()`, `controller()`, atau hak atas registry/domain/treasury lain (mis. `Registry.owner() == TargetDAO`).
- Agregasikan total TVL & hak kendali lintas kontrak agar temuan berdampak besar tidak *understated* (dijual terlalu murah).

## 4. Severity = Capability × Likelihood
Pisahkan dua sumbu: **`Status Mekanisme`** (`MECHANICALLY_CONFIRMED`) vs **`Risk Severity`**:
- `INFEASIBLE_TODAY` → **maksimal `low` / `info`** (dilarang keras `high` / `critical`).
- `CONDITIONAL` → turunkan 1–2 tingkat sesuai *likelihood* & murahnya pencegahan, dan **wajib beri kualifikasi `CONDITIONAL`** di severity/judul.
- `FEASIBLE_NOW` → kalibrasi sesuai *realizable liquid value* + agregat *Ownership Graph* (Gate G4).

## 5. Assumption Ledger (Artefak Wajib)
Setiap temuan wajib memuat tabel eksplisit:
`| Asumsi / Cheatcode PoC | Pemicu (Attacker / Victim / Time) | Biaya / Likuiditas / Waktu | Pencegahan Murah? | Status G3 |`

## 6. Path Ranking & Chain Composition
- Daftarkan semua jalur serangan kandidat yang ditemukan, beri skor `(Feasibility × Realizable Impact × Time-to-Exploit)`.
- Angkat jalur terkuat/tercepat sebagai **jalur utama** (jangan mengubur jalur lebih kuat seperti *governance capture* cepat di komentar/catatan kaki), dan rangkai komposisi bila dua jalur saling memperkuat.

## 7. Claim Lint (Kontrol Bahasa Anti-Overclaim)
Dilarang keras memakai frasa absolut berikut kecuali benar-benar terbukti di mainnet/PoC:
- `"tanpa modal"` → hanya boleh bila murni *gas-only* / *atomic flash loan* tanpa modal awal.
- `"permanen"` → hanya boleh bila terbukti tidak ada jalur *recovery*, *upgrade*, atau *governance override*.
- `"siapa pun dapat"` → hanya boleh bila aktor *unprivileged* tanpa prasyarat saldo/token/waktu khusus.
- `"high"` / `"critical"` tanpa label `"CONDITIONAL"` bila masih bergantung pada prasyarat eksternal.
