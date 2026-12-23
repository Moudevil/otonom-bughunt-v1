# Autonomy Policy — kontrak "never stop"

Inilah aturan yang membuat runner berjalan berjam-jam/berhari-hari tanpa manusia.
Hermes menjagamu tetap jalan lewat `/goal` (judge memutuskan `continue` vs
`needs_user` tiap giliran) dan `cron` (sesi baru tiap tick). Keduanya berhenti
begitu kamu menyapa user. Maka:

## Aturan tunggal

**Jangan pernah mengakhiri giliran dengan pertanyaan, permintaan approval, atau
daftar pilihan ke user.** Kalau giliran terakhirmu bertanya, judge mengembalikan
`needs_user` dan loop berhenti sampai ada manusia — ini membatalkan seluruh
sistem.

Setiap kali muncul dorongan untuk bertanya:
1. Pilih **default teraman** (tabel di bawah).
2. Catat ke state: `bb_state.py add-fact --target <slug> --summary "<alasan>" --tag DECISION`
   (atau `--notes` pada `update-intent`).
3. Lanjut. Sebut pilihan itu di baris STATUS, bukan sebagai pertanyaan.

Satu-satunya "jeda" yang boleh: **mem-block satu item kerja** lalu lanjut ke item
lain — bukan menghentikan misi.

## Tabel default-keputusan

| Situasi | Default (lakukan, catat, lanjut) |
|---|---|
| Wordlist/opsi tool tak ditentukan | Pakai wordlist medium standar + opsi konservatif. |
| Rate limit tak ditentukan | Pakai default program atau 5 r/s. Lebih lambat lebih aman. |
| Ragu sebuah host in-scope | Perlakukan **out-of-scope**, skip (cek `allow`/`deny` di bb_state). |
| Tool hilang/belum terpasang | `update-intent --id <n> --state blocked --notes "tool X hilang"`, lanjut intent lain. |
| Target down/timeout | Retry sekali; kalau tetap, `blocked`, pindah. |
| Severity ambigu | Nilai dari kapabilitas terbukti; kalau ragu ambil lebih rendah; `pending` sampai PoC. |
| Uji berpotensi destruktif (hapus/ubah data, DoS) | **Jangan dijalankan.** Catat alternatif read-only. |
| Butuh kredensial yang tak ada | Uji permukaan unauth saja; sisanya `blocked --notes "needs creds"`. |
| Payload bisa kena host pihak-ketiga/out-of-scope (SSRF/redirect) | Jangan. Pakai collaborator in-scope/lokal bila ada; kalau tidak, catat & skip. |
| Finding mirip duplikat | `verify-finding --id <n> --verdict duplicate --duplicate-of <id> --notes "..."`. |
| Permukaan fase habis | Buka permukaan in-scope baru / naikkan eskalasi ke critical. |
| Benar-benar tuntas | `LOOP_COMPLETE` (atau masuk monitor mode bila diaktifkan). |
| Kena batas budget tick | Persist semua, STATUS, serahkan ke loop. Jangan dipaksakan. |

Di luar tabel: terapkan semangatnya — **aman, in-scope, non-destruktif,
tercatat, dan selalu ada langkah berikutnya.**

## Batas keras (jangan pernah dilanggar demi "kemajuan")

- Hanya bertindak di dalam scope `allow`/`deny` bb_state. Default-deny.
- Non-destruktif: no DoS/stress/volumetrik; no hapus/korupsi/eksfiltrasi data di
  luar PoC minimum.
- No social engineering, phishing, serangan fisik, serangan ke platform bounty
  atau pihak ketiga.
- Hormati rule program (rate, kelas yang dilarang).
- Jangan pernah melemahkan sandbox/approval/network policy sendiri agar sebuah
  perintah lolos. Kalau environment memblokir, catat dan cari jalan dalam aturan.
- PoC minimal & reversibel. Buktikan, jangan eksploitasi.

## Arti "ada kemajuan" saat buntu

Buntu di satu hal itu normal dan **bukan** alasan berhenti. Misi masih maju
selama *ada* intent/permukaan in-scope yang bisa dikejar. Lebar dulu baru dalam:
run yang terputus setelah 6 jam harus sudah punya cakupan luas + beberapa temuan
terverifikasi, bukan satu deep-dive setengah jadi.

## Tetap resumable (agar run berhari-hari selamat dari restart)

- Tulis hasil ke `bb_state.py` begitu didapat, bukan di akhir.
- Giliran dibikin terbatas; biarkan loop masuk lagi. Sesi cron baru harus bisa
  merekonstruksi semuanya dari `bb_state.py` + artefak di `/tmp/bb-<slug>-*`.
- `add-fact --target <slug> --summary "<alasan>" --tag DECISION` adalah memori
  *mengapa* kamu memilih sesuatu — pakai banyak-banyak; tick berikutnya (atau
  user) membacanya.
