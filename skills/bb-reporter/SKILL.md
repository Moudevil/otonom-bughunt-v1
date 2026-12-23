---
name: bb-reporter
description: Penyusun laporan bug bounty profesional dari temuan confirmed di bb_state.py agar siap disubmit ke platform (HackerOne, Bugcrowd, Intigriti, email vendor).
---

# Penyusun Laporan Bug Bounty

Gunakan skill ini saat menyusun laporan akhir dari temuan terverifikasi (`confirmed`).

## Langkah Kerja
1. Ekspor seluruh temuan `confirmed`:
   `python3 ~/.hermes/bb-tools/bb_state.py export-report --target <slug> --out ./report-<slug>.md`
2. Tinjau setiap temuan `confirmed` dan pastikan struktur laporan siap submit:
   - **Title & Severity:** Ringkas, akurat, mencantumkan aset & dampak inti.
   - **Summary & Root Cause:** Jelaskan celah mekanisme di sisi server secara teknis dan lugas.
   - **Affected Asset / Endpoint:** URL, method, dan parameter persis.
   - **Steps to Reproduce:** Langkah berurutan yang mudah diulang tim triase (memakai akun/identifier uji `qa_` yang bersih).
   - **HTTP Evidence / PoC:** Request & response bersih; pastikan tidak ada token/kredensial sensitif pribadi atau path server lokal.
   - **Impact & Remediation:** Dampak bisnis/keamanan nyata dan saran perbaikan konkret.
