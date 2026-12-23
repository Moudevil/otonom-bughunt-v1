---
name: web2-cache-smuggling
description: Audit Web Cache Deception/Poisoning berbasis cache-buster aman, inkonsistensi normalisasi path reverse proxy, dan otorisasi WebSocket.
---

# Audit Cache, Normalisasi Path Proxy & WebSocket

Gunakan panduan ini untuk mendeteksi kebocoran data privat lewat cache, inkonsistensi routing antara proxy/CDN dan backend, serta celah otorisasi pada koneksi WebSocket. Memperdalam `web2-edge-routing-audit`.

## Langkah Pemeriksaan
1. **Web Cache Deception & Cache Poisoning (Wajib Cache-Buster Aman)**:
   - Selalu gunakan query parameter atau segmen path unik sekali pakai (mis. `?qa_cb=<rand>`) agar tidak memengaruhi pengguna lain.
   - Uji *cache deception*: panggil endpoint privat terautentikasi dengan akhiran statis/delimiter (mis. `/api/me/qa.css` atau `;qa.js`) memakai sesi `qa_user_a`, lalu akses URL persis sama **tanpa sesi** (`anon`) menggunakan `perbandingan diferensial HTTP (curl/httpx/diff)`.
   - Uji *unkeyed header/host poisoning*: cek header (`X-Forwarded-Host`, `X-Original-URL`, `X-Rewrite-URL`) hanya dengan cache-buster unik.
2. **Inkonsistensi Normalisasi Path Reverse Proxy**:
   - Bandingkan respons proxy vs backend menggunakan `perbandingan diferensial HTTP (curl/httpx/diff)` untuk variasi encoding/delimiter (`/admin`, `/public/../admin`, `/admin%2f`, `/admin;.css`).
3. **Otorisasi & Origin WebSocket**:
   - Periksa handshake WebSocket (`wss://`) untuk validasi header `Origin`, penegakan autentikasi awal, serta otorisasi per-pesan (*channel/room subscription* lintas `qa_user_a` dan `qa_user_b`).
4. **Syarat Konfirmasi (Anti-FP)**:
   - Dilarang melaporkan temuan hanya dari header `X-Cache: HIT` atau `Vary`. Wajib terbukti data privat milik `qa_user_a` terbaca oleh `anon`/`qa_user_b`, atau rute terproteksi benar-benar terbuka.
