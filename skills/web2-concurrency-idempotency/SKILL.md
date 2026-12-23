---
name: web2-concurrency-idempotency
description: Panduan pengujian idempotensi, penguncian transaksi, dan konsistensi state paralel pada endpoint API menggunakan uji konkurensi paralel (Python asyncio/httpx atau HTTP/2) dan perbandingan diferensial HTTP (curl/httpx/diff).
---

# Pengujian Idempotensi & Konsistensi State Paralel

Gunakan panduan ini untuk memverifikasi perilaku endpoint API ketika menerima beberapa permintaan identik secara serentak pada lingkungan QA/staging.

## Langkah Kerja
1. **Tetapkan Scope dan Persiapan State Awal**:
   - Panggil `bb_state.py add-scope` (`action: "set"`) untuk mengunci `allowed_hosts`, `denied_hosts`, dan pastikan `dry_run: false` hanya pada endpoint QA/staging yang disetujui.
   - Catat state awal resource menggunakan `HTTP client (curl/httpx)` (misalnya saldo, kuota, status pesanan, atau jumlah item).
2. **Kirim Permintaan Serentak dengan Barrier Sinkronisasi**:
   - Jalankan `uji konkurensi paralel (Python asyncio/httpx atau HTTP/2)` pada endpoint target (`method`, `url`, `headers`, `body`, `session`, `concurrency` antara `2` sampai `20`, `timeout_sec`).
   - Gunakan nilai `concurrency` bertahap (misalnya `5` lalu `10`) serta sertakan header `Idempotency-Key` yang sama bila endpoint mendukungnya.
3. **Analisis Distribusi Respons Paralel**:
   - Periksa `status_counts`, `length_counts`, `unique_bodies`, `min_duration_ms`, `max_duration_ms`, `spread_ms`, `sample_bodies`, dan `errors`.
   - Pada operasi non-idempoten yang seharusnya hanya berhasil sekali (seperti klaim kupon atau transaksi sekali pakai), verifikasi apakah hanya satu permintaan menerima `200`/`201` sementara lainnya ditolak deterministik (`409 Conflict`, `422`, atau `429`).
4. **Verifikasi Konsistensi State Sesudah Uji**:
   - Gunakan `perbandingan diferensial HTTP (curl/httpx/diff)` untuk membandingkan `request_a` (state sebelum atau respons sukses pertama) dengan `request_b` (state sesudah uji atau pengulangan permintaan dengan kunci idempotensi yang sama).
   - Periksa `same_status`, `body_identical`, `json_changed_values`, dan pastikan tidak terjadi duplikasi entitas atau perubahan nilai melebihi satu kali eksekusi.
5. **Dokumentasi & Rekomendasi**:
   - Laporkan `status_counts`, `unique_bodies`, perubahan state dari `perbandingan diferensial HTTP (curl/httpx/diff)`, serta rekomendasi perbaikan (unique constraint di database, atomic conditional update, distributed lock, atau validasi `Idempotency-Key`).
