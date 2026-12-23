---
name: web2-edge-routing-audit
description: Panduan pemeriksaan konfigurasi reverse proxy, gateway, cache, CORS, redirect, header keamanan HTTP, serta audit dangling DNS dan unbound CDN custom hostname menggunakan tool HTTP/browser standar.
---

# Audit Konfigurasi Edge, Proxy, Header HTTP, dan Dangling DNS/CDN

Gunakan panduan ini untuk memastikan konsistensi perilaku antara lapisan edge/CDN/reverse proxy dan server aplikasi, sekaligus mendeteksi *dangling DNS* dan *unbound custom hostname* pada layanan CDN/PaaS multi-tenant.

## Langkah Pemeriksaan
1. **Periksa Baseline Header Keamanan**:
   - Jalankan `verifikasi diferensial independen A/B` dengan `mode: "header_baseline"` pada halaman utama dan endpoint API.
   - Catat header yang belum terpasang (`Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`).
2. **Periksa Kebijakan Cache dan Redirect**:
   - Gunakan `HTTP client (curl/httpx)` dengan `follow_redirects: false` untuk melihat header `Location`, `Cache-Control`, `Vary`, dan `Access-Control-Allow-Origin`.
   - Pastikan endpoint yang mengembalikan data privat memakai `Cache-Control: no-store` atau `private`.
3. **Bandingkan Konsistensi Rute**:
   - Gunakan `perbandingan diferensial HTTP (curl/httpx/diff)` untuk membandingkan respons antara variasi header `Origin` atau metode HTTP (`GET` vs `OPTIONS`) guna mendeteksi inkonsistensi konfigurasi CORS atau gateway.
4. **Audit Dangling DNS & Unbound CDN Custom Hostname**:
   - Telusuri rantai `CNAME` lengkap (`dns_recon` / `dig`) untuk **seluruh root domain in-scope maupun domain saudara (`sibling domains`)** yang masuk cakupan tugas.
   - **Wajib uji langsung SETIAP hostname dalam rantai** — baik hostname sumber maupun **intermediate CNAME** (misalnya `edge.prd.*`, `edge.stg.*`, `cdn.*`), BUKAN hanya memeriksa apakah target ujung (`*.b-cdn.net`, `*.cloudfront.net`, dll.) aktif.
   - Gunakan `http_request` / `HTTP client (curl/httpx)` dan periksa juga `http://` apabila HTTPS mengalami **TLS SAN mismatch** (`SSL: no alternative certificate subject name matches` ke wildcard cert CDN multi-tenant seperti `*.b-cdn.net` atau `*.cloudfront.net` justru merupakan indikator kuat custom hostname belum terdaftar, BUKAN alasan untuk melewati host).
   - Verifikasi header binding tenant/CDN dengan kontrol diferensial A/B:
     - **BunnyCDN**: hostname yang terdaftar mengembalikan `Cdn-Pullzone: <id>` dan sertifikat TLS cocok; hostname *unbound* mengembalikan **`HTTP 403` TANPA header `Cdn-Pullzone`** + sertifikat mismatch `*.b-cdn.net`.
     - **CloudFront / Fastly / S3 / Azure / GitHub Pages**: periksa status `403`/`404`/`500` khas domain belum terikat atau `NXDOMAIN` pada target pihak ketiga yang dapat diklaim ulang.
   - Bedakan dengan tegas `403` kontrol akses aplikasi normal dengan `403`/`404` *unbound custom hostname* pada CDN multi-tenant.
5. **Rekomendasi Perbaikan**:
   - Laporkan ketidaksesuaian konfigurasi atau *dangling DNS/unbound CDN hostname* lengkap dengan bukti diferensial A/B, contoh header respons, dan rekomendasi perbaikan DNS/reverse proxy.
