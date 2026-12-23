---
name: protocol-fp-triage
description: "6 gerbang triage anti-FP bug bounty - Anti-Temuan Negatif/Aman, Business-Logic Trust Boundary (by-design check), Anti-Half-Exploit (dampak tuntas), Malicious Actor in Scope, Patched-Since, dan Anti-Bundling."
---

# False-Positive Triage, Business-Logic Trust Boundary & Anti-Half-Exploit

## Tujuan & Batas Cakupan
- Dipakai oleh **Planner**, **Eksekutor**, **Verifikator**, dan **Penulis Laporan** agar setiap temuan yang dilaporkan benar-benar *high-signal* dan siap diterima triager bug bounty (bukan `0/8` karena *by-design*, *half-exploit*, atau *report fatigue*).

## 6 Gerbang Triage Wajib
0. **Larangan Keras Temuan Negatif & Hasil Aman (Zero-Waste Guard)**:
   - **DILARANG KERAS** memanggil `report_finding` untuk hasil negatif/aman, perilaku wajib standar RFC, atau observasi tanpa exploit nyata — misalnya: *"API key tidak bocor"*, *"bucket S3 403 AccessDenied"*, *"kunci publik di `/.well-known/jwks`"*, *"OIDC discovery publik"*, *"`ACAO: *` tanpa `Access-Control-Allow-Credentials: true`"*, *"`400 Invalid Request Parameters` pada `/oauth/authorize`"*, *"fungsi utilitas encoding/decoding client-side tanpa bukti eksekusi kode"*, atau *"dua halaman login terpisah tanpa PoC bypass"*.
   - Semua observasi negatif/aman/arsitektur **WAJIB dicatat lewat `record_fact` saja**, JANGAN PERNAH ke `report_finding`.
1. **Business-Logic Trust Boundary & Intended Behavior Check**:
   - Jangan pernah melabeli respon `200` atau beda `403 vs 200` sebagai IDOR/BOLA/Auth Bypass sebelum memahami **relasi bisnis produk** (mis. di platform integrasi, *app developer* memang diberi akses ke integrasi klien yang menginstal aplikasinya; *org admin* memang boleh membaca setting org; katalog publik memang publik).
   - Temuan otorisasi hanya sah bila menembus batas tak berwenang: akses ke tenant yang **tidak** menginstal/terhubung, akses **setelah uninstall/revoke**, atau eskalasi hak nyata (*read → write*).
2. **Complete Exploit Chain (Anti-Half-Exploit)**:
   - Dilarang melaporkan primitif setengah jalan sebagai `finding`:
     - *Verbose error / stack trace* tanpa kebocoran secret/PII nyata atau SSRF → catat sebagai `fact` saja.
     - *Sandbox hardening* tanpa RCE, baca secret, atau *escape* batas isolasi → catat sebagai `fact` saja.
     - *CORS reflection* tanpa bukti eksfiltrasi data sensitif lintas-origin yang menembus `SameSite` → tolak.
     - *Missing header / version banner / hardening minor* → bukan temuan utama.
3. **Malicious Actor in Scope**:
   - Pastikan aktor penyerang valid dalam aturan bug bounty; tolak asumsi *trusted admin/owner/multisig/validator mayoritas* kecuali eksplisit masuk *threat model*.
4. **Patched Since & Production Reachability**:
   - Pastikan bug aktif di commit/lingkungan produksi target, bukan *dead code*, *test-only*, *mock*, konfigurasi non-default, atau sudah di-patch.
5. **Anti-Bundling & Signal Purity**:
   - Pisahkan ketat temuan **`SIAP KIRIM (Standalone High-Signal)`** dari **`TAHAN / INTERNAL ONLY`**.
   - Terapkan prinsip **1 temuan kuat = 1 laporan fokus**; jangan pernah mencampur 1–2 temuan bagus dengan 5–6 temuan *by-design/hardening* dalam satu paket agar triager tidak terkena *report fatigue*.
