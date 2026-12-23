---
name: web2-self-provisioning-auth
description: Panduan membuat dan mengelola dua akun uji QA terisolasi (qa_user_a dan qa_user_b) secara aman untuk pengujian autentikasi, OAuth, dan BOLA/IDOR lintas akun.
---

# Panduan Self-Provisioning Akun Uji QA

Gunakan panduan ini saat target membutuhkan sesi login terautentikasi untuk menguji kontrol akses lintas akun (`qa_user_a` vs `qa_user_b`), BOLA/IDOR, atau fitur pasca-login, dan belum ada kredensial QA yang diberikan di deskripsi tugas.

## 1. Prioritas Sumber Akun
1. **Kredensial QA dari Deskripsi Tugas:** Jika program sudah menyediakan kredensial QA, langsung gunakan kredensial tersebut lebih dulu.
2. **Registrasi Mandiri (Open Signup):** Jika target menyediakan pendaftaran terbuka:
   - Gunakan domain email QA milik Anda sendiri, *plus-addressing* (`user+qa_a@example.com`, `user+qa_b@example.com`), atau mailbox MCP yang Anda hubungkan di `~/.hermes/config.yaml`.
   - Buat maksimal **2 akun uji** dengan penamaan netral (`qa_user_a` dan `qa_user_b`).
   - Gunakan `curl`/HTTP client atau `browser` MCP (Playwright) untuk menyelesaikan alur registrasi dan verifikasi email.

## 2. Penyimpanan Sesi & Kebersihan Data
- Simpan status kesiapan sesi (tanpa membocorkan password mentah ke laporan publik) di state workspace lewat:
  `python3 ~/.hermes/bb-tools/bb_state.py add-fact --target <slug> --tag "AUTH_SESSION" --summary "Akun qa_user_a dan qa_user_b siap; cookie jar tersimpan di /tmp/bb-<slug>-auth/"`
- Simpan cookie/token sesi terpisah per akun (`/tmp/bb-<slug>-auth/cookies_a.txt` dan `cookies_b.txt`) agar uji diferensial A vs B tidak tercampur.

## 3. Batas Berhenti Bersih
- Jika pendaftaran terhalang **CAPTCHA / anti-bot**, **verifikasi SMS**, **KYC**, atau **invite-only**, hentikan pembuatan akun otomatis secara bersih dan catat blocker di `bb_state.py add-fact` (`confidence=observed`) agar operator dapat menindaklanjuti atau memasok sesi secara manual.
