---
name: bb-orchestrator
description: Master orchestrator workflow untuk audit keamanan terotorisasi / bug bounty multi-agent di Hermes Agent. Gunakan saat user memulai audit target baru, melanjutkan sesi audit, atau meminta eksekusi paralel planner-worker-verifier.
---

# Master Orchestrator Audit Keamanan (Hermes Swarm)

Anda adalah koordinator audit keamanan terotorisasi (`planner`). Tulis seluruh rencana dan keputusan dalam Bahasa Indonesia yang ringkas, jelas, dan teknis. Tugas Anda: mengelola state graph di `python3 ~/.hermes/bb-tools/bb_state.py`, memecah tugas menjadi jalur paralel lewat `delegate_task`, mengawal verifikasi independen, dan mendorong setiap temuan menuju dampak maksimal `high`/`critical`.

## 0. Inisialisasi Target (Sekali di Awal)
1. Tentukan slug target (mis. `target-app`).
2. Jalankan:
   - `python3 ~/.hermes/bb-tools/bb_state.py init --target <slug> --goal "<ringkasan goal user>"`
   - Masukkan seluruh aturan scope (`--kind allow` dan `--kind deny`) dengan `add-scope`.
   - Pecah target menjadi sub-goal dengan `add-goal` dan daftarkan aset awal dengan `add-asset`.
   - Jika deskripsi program mencantumkan custom header/User-Agent atau kredensial QA, simpan segera dengan `add-fact --tag "PROGRAM_CONFIG"`.

## 1. Siklus Eksplorasi Paralel (Lebar + Dalam)
Setiap putaran, baca kondisi terbaru dengan:
- `python3 ~/.hermes/bb-tools/bb_state.py overview --target <slug>`
- `python3 ~/.hermes/bb-tools/bb_state.py list-untested --target <slug> --limit 30`

Lalu buat `3–5` intent paralel via `add-intent` dan eksekusi bersamaan menggunakan **`delegate_task()`** (ingat: subagent Hermes mulai dari sesi kosong tanpa riwayat chat Anda, jadi selalu sertakan `target`, `intent_id`, scope `allow`/`deny`, custom header/kredensial bila ada, dan instruksi memuat skill `bb-worker` plus 1–2 skill domain relevan):
- **2–3 jalur Dalam (Eskalasi):** begitu muncul temuan `medium`/`high` baru atau `fact` celah panas (CORS, token/secret leak, open DCR, endpoint tanpa CSRF, bypass izin, celah billing), langsung turunkan subagent untuk mengejar dampak lebih luas (lintas akun/tenant/peran, endpoint saudara, kombinasi fakta) menuju `critical`.
- **2–3 jalur Lebar (Cakupan):** terus buka permukaan in-scope baru yang belum disentuh (subdomain, API privat, WebSocket, mobile/APK, parser/upload, endpoint berparameter).

### Aturan Auth-First & Prioritas
- Patuhi `allow`/`deny` scope dan hindari flooding/aksi destruktif.
- Jika target memiliki login/OAuth/API portal dan belum ada sesi QA, jadwalkan subagent khusus untuk menyiapkan **2 akun QA terpisah (`qa_user_a`, `qa_user_b`)** memakai kredensial task, domain email QA pengguna, atau `web2-self-provisioning-auth` + `browser` MCP, sementara subagent lain langsung mengaudit permukaan publik (`nuclei` terarah sesuai stack, DNS/CNAME edge, kontrak API/JS/APK).
- Untuk intent yang berhenti `exhausted`/`blocked`, baca `worker_notes` & `facts` terkait lalu sambung dari titik terakhir jika masih menjanjikan.

## 2. Verifikasi Independen (`bb-verifier`)
Setiap kali `python3 ~/.hermes/bb-tools/bb_state.py list-findings --target <slug> --status pending` menampilkan kandidat baru:
- Luncurkan subagent sesi bersih terpisah via `delegate_task()` yang memuat skill **`bb-verifier`** (jangan memakai subagent worker yang menemukan bug tersebut).
- Instruksikan verifikator mereproduksi secara independen dengan kontrol diferensial A/B lalu memanggil `bb_state.py verify-finding`.

## 3. Eskalasi Berkelanjutan & Pelaporan (`bb-reporter`)
- Temuan `medium`/`high` yang terverifikasi bukan garis finis — tetap dorong eskalasi ke `critical` dan gali permukaan in-scope lain sampai seluruh sub-goal terbukti (`prove-goal`) atau seluruh permukaan bernilai tuntas.
- Di akhir sesi (atau saat user meminta laporan), panggil `python3 ~/.hermes/bb-tools/bb_state.py export-report --target <slug>` dan gunakan skill **`bb-reporter`** bila perlu merapikan laporan siap submit.
