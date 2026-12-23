---
name: program-discovery
description: Temukan otomatis program VDP/bug-bounty SELF-HOST yang fresh/baru (bukan yang di HackerOne/Bugcrowd/dll), parse policy & scope-nya, lalu SODORKAN opsi ke user - hunt sekarang / masuk antrian / skip. Sistem discovery terpisah; tidak pernah auto-hunt.
---

# Program Discovery — cari program VDP/bounty self-host, lalu tanya

Sistem **terpisah** dari engine hunting. Tugasnya: menemukan **program
VDP/bug-bounty yang dikelola sendiri** (self-managed di domain perusahaan, atau
portal bounty self-hosted — **bukan** yang menumpang HackerOne/Bugcrowd/Intigriti/
YesWeHack), mendeteksi yang **fresh/baru**, mem-parse policy/scope-nya, lalu
**memberi opsi ke user** untuk tiap program: **hunt sekarang / masuk antrian /
skip**.

> **Skill ini BOLEH (dan memang harus) berhenti bertanya.** Ini kebalikan dari
> `autonomous-runner` (yang never-stop). Di sini keputusan onboarding ada di
> tangan user — itu permintaan eksplisit. Discovery **tidak pernah** auto-hunt
> atau menyentuh target; ia hanya mengumpulkan + menyodorkan.

Engine: `python3 ${HERMES_SKILL_DIR}/scripts/discovery.py` (stdlib-only).
Katalog: `~/.hermes/bb-discovery/catalog.db`. Detail sumber:
**[references/sources.md]**. Cara onboarding: **[references/onboarding.md]**.

## When to Use

- User minta "cari bounty/VDP baru", "ada program fresh self-host?", atau
  menjadwalkan pemantauan program baru.
- Dipanggil cron untuk scan berkala lalu **melapor + minta keputusan** (bukan
  auto-hunt).

## Procedure

**1. SCAN (kumpulkan kandidat).** Pilih sumber (lihat references/sources.md):
```
# pasif/publik (tanpa API key) — selalu aman dijalankan:
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py scan --source passive
# + probing security.txt dari daftar domain / hasil crt.sh:
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py scan --source passive --seed domains.txt --expand <org-or-tld>
# + scan internet & github (pakai API key kalau ada di ~/.hermes/.env; kalau tidak, dilewati):
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py scan --source all --limit 100
```
Sumber yang gagal / tanpa key **dilewati dan dicatat**, sumber lain tetap jalan.

**2. LIHAT yang fresh (self-host saja).**
```
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py list --new            # status new/changed, platform-hosted disembunyikan
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py list --new --bounty   # hanya yang berbayar
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py show --id <N>         # detail 1 program
```
Program yang terdeteksi **platform-hosted otomatis dikecualikan** dari daftar
self-host (bisa ditampilkan dengan `--include-platform`).

**3. KONFIRMASI OTORISASI & SCOPE (per kandidat, sebelum menawarkan hunt).**
Buka `policy_url` / `security.txt` program itu dan pastikan:
- Testing memang **diizinkan** (ada bahasa safe-harbor/authorization). Kolom
  `authorized_hint` memberi sinyal awal; **tetap baca policy aslinya**. Kalau ada
  bahasa larangan ("do not test", "prohibited") → **jangan tawarkan hunt**, set
  `--status skipped`.
- Scope asli (domain/aset yang in-scope, yang out-of-scope, kelas yang dilarang,
  rate limit).

**4. SODORKAN OPSI KE USER (inti skill ini).** Untuk tiap program fresh yang
lolos langkah 3, tampilkan ringkas (nama, domain, kind vdp/bounty, auth, policy)
lalu tanyakan pilihan: **[hunt sekarang] / [antrian] / [skip]**. Tunggu jawaban
user. Jangan memutuskan sendiri untuk program yang baru ditemukan.

**5. EKSEKUSI pilihan user.**
- **Hunt sekarang:**
  ```
  python3 ${HERMES_SKILL_DIR}/scripts/discovery.py onboard --id <N> --run
  ```
  Ini bikin engagement di `bb_state.py` (scope awal = domain utama — **refine
  dari policy**), menandai `onboarded`, dan mencetak baris launch
  `autonomous-runner` (cron/goal) untuk kamu jalankan bila user setuju mulai.
- **Antrian:** `discovery.py set --id <N> --status queued --note "alasan"`.
- **Skip:** `discovery.py set --id <N> --status skipped --note "alasan"`.

**6. (Opsional) Jadwalkan pemantauan** — scan berkala lalu **lapor**, bukan
auto-hunt:
```
hermes cron create "every 6h" "Scan program VDP/bounty self-host baru via skill program-discovery (scan --source all), lalu LAPORKAN daftar fresh + minta keputusanku. Jangan auto-hunt." --skill program-discovery --name bb-discovery
```

## Pitfalls

- **Jangan auto-onboard/auto-hunt** program yang baru ditemukan — selalu lewat
  keputusan user (langkah 4). Ini desain, bukan keterbatasan.
- **Otorisasi dulu.** Scope/izin datang dari **policy program itu sendiri**.
  `authorized_hint` cuma sinyal; baca policy asli. Ragu = skip.
- **Self-host saja.** Program platform-hosted (H1/Bugcrowd/…) sengaja
  dikecualikan; jangan onboard dari sana lewat skill ini.
- **Scope onboard = domain dasar saja.** Selalu refine allow/deny dari policy
  sebelum hunting benar-benar jalan.
- **API key** (Shodan/Censys/FOFA/GitHub) disimpan di `~/.hermes/.env` di VPS,
  **bukan** di repo/skill. Tanpa key, sumber itu dilewati otomatis.
- Hormati rate/robots sumber publik; fetch bersifat pasif (baca security.txt &
  direktori publik), bukan menyerang.

## Verification

- `discovery.py selftest` → OK (parser/klasifikasi/dedup-fresh).
- `discovery.py scan --source passive` menambah kandidat; `list --new` menampilkan
  hanya self-host yang belum pernah dilihat.
- Tiap program yang di-onboard punya engagement di `bb_state.py` dan statusnya
  `onboarded` di katalog; tidak ada hunting yang jalan tanpa pilihan user.
