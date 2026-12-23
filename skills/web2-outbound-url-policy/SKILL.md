---
name: web2-outbound-url-policy
description: Panduan verifikasi kebijakan validasi URL keluar, allowlist host dan protokol, serta penanganan redirect API menggunakan bb_state.py add-scope dan HTTP client (curl/httpx).
---

# Verifikasi Kebijakan Validasi URL Keluar

Gunakan panduan ini untuk memastikan endpoint API yang memproses URL eksternal menerapkan allowlist host, validasi protokol, dan kontrol redirect secara ketat.

## Langkah Kerja
1. **Kunci Scope Pengujian Klien**:
   - Panggil `bb_state.py add-scope` (`action: "set"`) untuk membatasi `allowed_hosts` ke host aplikasi QA/target dan isi `denied_hosts` untuk host di luar cakupan.
   - Panggil `bb_state.py add-scope` (`action: "get"`) untuk memastikan kebijakan aktif sebelum mengirim permintaan.
2. **Inventarisasi Endpoint Penerima URL Keluar**:
   - Identifikasi fitur API yang menerima parameter URL (seperti webhook, callback, pratinjau tautan, impor media, atau redirect) dan siapkan URL uji aman yang berada dalam domain allowlist milik lingkungan uji.
3. **Uji Validasi Protokol & Allowlist Host**:
   - Gunakan `HTTP client (curl/httpx)` untuk menguji perbedaan respons API antara URL valid yang diizinkan dan input yang melanggar kebijakan (misalnya skema non-`http`/`https` atau domain publik di luar allowlist).
   - Pastikan server menolak input tidak sah dengan status `400`/`422` dan pesan validasi yang jelas tanpa membocorkan detail konfigurasi jaringan internal.
4. **Inspeksi Penanganan Redirect**:
   - Kirim permintaan dengan `HTTP client (curl/httpx)` dan `follow_redirects: false` untuk memeriksa header `Location`, `status_code` (`301`/`302`/`307`/`308`), dan `final_url`.
   - Verifikasi apakah server memvalidasi ulang host tujuan pada setiap hop redirect serta membatasi jumlah redirect berantai.
5. **Bandingkan Respons dan Catat Rekomendasi**:
   - Gunakan `perbandingan diferensial HTTP (curl/httpx/diff)` bila perlu untuk membandingkan respons URL valid vs URL ditolak (`status_a`, `status_b`, `header_diffs`, `json_changed_values`).
   - Dokumentasikan temuan beserta rekomendasi perbaikan: parsing URL ketat, allowlist skema `https` dan domain tujuan, resolusi DNS sebelum koneksi yang memblokir alamat jaringan privat/link-local, serta validasi ulang atau penonaktifan redirect otomatis.
