---
name: web2-business-logic-state
description: Metodologi audit logika bisnis dan state machine — step-skipping, batas kuantitas/harga/kuota, double-spend dan race, idempotensi & replay, fail-open, serta paritas validasi REST vs GraphQL — dengan oracle concurrency_probe, http_diff, dan verify_arith, plus gerbang bukti invariant yang diterima Verifikator.
---

# Audit Logika Bisnis & Transisi State-Machine

Skill ini dipakai saat nilai uang, kuota, hak akses, atau status objek berubah
karena **urutan langkah** dan **aturan bisnis**, bukan karena injeksi. Yang dicari
adalah invariant yang bisa dilanggar: "satu kupon satu kali", "saldo tidak boleh
negatif", "langkah 3 tidak boleh didahului langkah 2".

Prinsipnya: **pelanggaran logika hanya sah bila ada efek yang bisa dihitung ulang
dan diulang** — saldo, jumlah baris, status, atau kuota yang berbeda dari yang
seharusnya.

## 0. Pemicu Cepat

| Permukaan | Kelas yang diuji |
| :--- | :--- |
| Checkout, topup, transfer, refund, payout | manipulasi nominal, negatif/nol, overflow, mata uang |
| Kupon, voucher, referral, poin, cashback | double-spend, reuse, stacking, race |
| `draft → pending → paid → active` | step-skipping, status mundur, replay langkah |
| Kuota, batas paket, seat, rate limit akun | limit overrun via paralel atau request berulang |
| Approval multi-langkah (maker/checker) | self-approval, melompati checker, ganti approver |
| Endpoint `POST` mutasi tanpa `Idempotency-Key` | double submit, retry ganda |
| REST dan GraphQL untuk mutasi yang sama | paritas validasi tidak konsisten |
| Kupon/poin di klaim `total` dari klien | server menerima harga dari klien |

## 1. Aturan Main

1. **Scope dulu**, dan **akun uji milik sendiri**. Jangan menyentuh saldo/objek
   user nyata.
2. **Non-destruktif**: berhenti tepat setelah invariant terbukti dilanggar; jangan
   menarik keuntungan berkali-kali. Untuk transaksi uang nyata, gunakan nominal
   minimum dan batalkan/refund.
3. **Tentukan invariant tertulis** sebelum menguji (dari UI, dokumentasi, atau
   perilaku normal): "saldo akhir = saldo awal − harga", "kuota ≤ 5", "satu kupon
   satu transaksi". Tanpa invariant, "aneh" bukan bug.
4. **Baseline dulu**: catat state awal (saldo, kuota, jumlah baris) dan satu alur
   normal yang sukses sebagai pembanding.
5. **Rate**: `concurrency_probe` mengirim 2–20 request serentak — pakai 2–5 dulu,
   naikkan hanya bila hasilnya ambigu. Jangan paralel pada endpoint yang bisa
   mengunci akun.
6. **Simpan artefak**: state sebelum/sesudah (screenshot atau respons JSON),
   request mentah, waktu server → `/tmp/<intent_id>/`.

## 2. Petakan State Machine

Tuliskan graf statusnya dari bukti, bukan dari asumsi:

```
draft ──submit──▶ pending ──pay──▶ paid ──settle──▶ active
   │                 │                │
   └──cancel──▶ canceled ◀──refund────┘
```

Untuk tiap transisi catat: endpoint, field status, guard yang terlihat (UI/klien),
dan efek samping (email, saldo, kuota).

Yang dicari: transisi yang **tidak dijaga server**, transisi mundur yang
seharusnya final, dan status yang bisa diset langsung dari body.

## 3. Step-Skipping & Transisi Ilegal

1. Panggil endpoint langkah akhir langsung dengan sesi baru (tanpa melewati
   langkah sebelumnya): `POST /checkout/confirm`, `/activate`, `/publish`.
2. Set status di body: `{"status":"paid"}` pada update draft.
3. Ulangi langkah setelah final: konfirmasi 2×, submit setelah approve.
4. Mundurkan status: `active → draft` untuk mengulang benefit.
5. Ganti aktor di tengah alur: langkah 1 oleh A, langkah 2 oleh B (approver lain).

Bukti: status akhir objek (dibaca ulang via GET) + efek samping yang terjadi.

## 4. Nilai, Kuantitas, dan Aritmetika

Uji batas pada field yang dihitung server:

```
jumlah   : 0, -1, 0.5, 1e9, 2147483648, "1" vs 1, [], null
harga    : harga klien vs katalog, diskon > 100%, total ≠ Σ(harga × qty)
mata uang: USD vs IDR pada keranjang yang sama
pembulatan: 0.001, 0.005, 0.999 (rounding profit)
```

Alur bukti:

1. Kirim nilai batas → catat respons.
2. **Baca ulang** state (saldo/order) → bandingkan dengan invariant.
3. Bandingkan dengan transaksi normal memakai `http_diff` (baseline = normal,
   variant = nilai batas) untuk melihat field mana yang berbeda.

Catatan penting soal `verify_arith`: tool ini adalah **oracle injeksi aritmetik**
— ia menyuntikkan dua perkalian berbeda dan menuntut **kedua** hasil (`9801547`
dan `10319667`) muncul di respons. Itu bukti SQLi/SSTI di parameter numerik,
**bukan** bukti manipulasi harga. Untuk manipulasi harga/kuota pakai
`http_diff` + pembacaan state; `verify_arith` hanya dipakai bila endpoint
meneruskan angka ke query/template.

## 5. Kuota & Limit Overrun

1. Identifikasi batas resmi (mis. 5 undangan/bulan, 3 device, 10 request/menit).
2. Uji sekuensial: apakah batas ditegakkan tepat di angka batas (`n`, `n+1`).
3. Uji paralel dengan `concurrency_probe`:

```
concurrency_probe {
  url: "https://target/api/invites",
  method: "POST",
  body: "{\"email\":\"qa+1@example.test\"}",
  session: "user_a",
  concurrency: 5,
  mode: "barrier"
}
```

4. Baca hasil: pengelompokan `(status, body_sha256, content_length)` menunjukkan
   berapa request yang sukses. **Bukti = jumlah sukses melebihi batas**, bukan
   sekadar respons berbeda.
5. Untuk batas yang sangat ketat, ulangi dengan `mode: "single_packet"` agar
   request benar-benar tiba bersamaan.

## 6. Double-Spend: Kupon, Poin, Saldo

1. Siapkan satu hak pakai (kupon valid, saldo promo, poin).
2. Pakai hak itu **dua kali** secara sekuensial → bila keduanya sukses, itu bug
   yang lebih sederhana dan lebih kuat daripada race.
3. Bila sekuensial ditolak, uji paralel: dua request redeem serentak untuk hak
   yang sama (`concurrency_probe`, `concurrency: 2`, `mode: "single_packet"`).
4. Verifikasi efek: saldo/poin berkurang **satu kali** atau **dua kali**?
   Bandingkan state sebelum/sesudah.
5. Uji juga: redeem → refund → redeem lagi; dan kupon yang sama di dua akun
   (bila diikat ke akun, bukan ke transaksi).

Bukti: dua respons sukses untuk satu hak + state akhir yang membuktikan
keuntungan ganda.

## 7. Idempotensi & Replay

1. Kirim request mutasi yang sama 2× **tanpa** `Idempotency-Key` → dua transaksi?
2. Kirim dengan `Idempotency-Key` sama 2× → harus satu transaksi.
3. Kirim dengan `Idempotency-Key` berbeda tetapi body identik → dua transaksi
   (normal) atau satu (normal juga, tergantung desain) — bandingkan dengan
   dokumentasi.
4. Replay request bertanda tangan: tangkap request (HMAC/nonce/timestamp) dan
   kirim ulang. Bila diterima, itu bukti replay.
5. Uji retry alami: matikan koneksi setelah request terkirim, ulangi — apakah
   sistem membuat transaksi ganda?

## 8. Fail-Open & Paritas Lintas Permukaan

1. **Fail-open**: buat dependency gagal (timeout pembayaran, error validasi,
   field null/array) → apakah aturan bisnis dilewati (`status=active` tanpa bayar)?
2. **Tipe aneh**: kirim `null`, `[]`, `{}`, `"0"`, `true` pada field nominal/kuota.
3. **Paritas REST vs GraphQL**: mutasi yang sama harus punya aturan sama. Uji
   `graphql_inspect` untuk melihat mutation, lalu `verify_graphql` untuk
   membandingkan perilaku; perbedaan validasi = temuan.
4. **Paritas versi**: `v0`/`v1` lama yang masih hidup sering tanpa guard baru.

## 9. Approval & Workflow

- **Self-approval**: buat request lalu setujui sendiri.
- **Bypass checker**: panggil endpoint `approve` final langsung.
- **Ganti approver**: ubah `approverId` di body.
- **Kuota approval**: setujui lebih dari batas yang diizinkan per periode.
- Bukti: status objek berubah final + jejak audit yang menunjukkan aktor.

## 10. Gerbang Anti-False-Positive (sebelum `report_finding`)

Temuan **tidak boleh** dilaporkan bila:

- Tidak ada invariant yang jelas dilanggar (hanya "respons aneh").
- Perubahan state hanya pada akun uji milik sendiri tanpa jalur ke pengguna lain
  atau tanpa kerugian yang bisa dihitung.
- Race menghasilkan error/timeout, bukan dua efek sukses.
- "Harga negatif diterima" tetapi transaksi tetap ditolak di langkah berikutnya.
- Perbedaan REST vs GraphQL hanya pada pesan error, bukan pada aturan.
- `verify_arith` mengembalikan satu hasil saja (sesuai definisi tool: bukan bukti).
- Step-skipping berhasil di UI karena UI mengizinkan, bukan karena server lengah.

Setiap klaim wajib menyertakan **pasangan kontrol**: alur normal yang sukses vs
alur yang dilanggar, dengan state sebelum/sesudah.

## 11. Standar Bukti untuk Verifikator

| Kelas | Bukti minimum |
| :--- | :--- |
| Manipulasi harga/nominal | body request nilai batas + respons + state akhir (total dibayar vs seharusnya) |
| Negatif/nol/overflow | nilai yang diterima + efek pada saldo/order + pembanding transaksi normal |
| Step-skipping | urutan request + status akhir objek dibaca ulang |
| Limit overrun | `concurrency_probe`: jumlah sukses > batas + konfigurasi concurrency |
| Double-spend kupon/poin | dua respons sukses + saldo/poin akhir membuktikan keuntungan ganda |
| Idempotensi | dua request identik + dua id transaksi berbeda |
| Replay request bertanda tangan | request asli + replay + dua respons sukses |
| Fail-open | kondisi pemicu error + state yang seharusnya tidak tercapai |
| Paritas REST vs GraphQL | dua request setara + perbedaan aturan yang diterima/rejected |

Tambahan:
- Sertakan invariant tertulis di laporan (satu kalimat) — ini yang dinilai.
- Sertakan nominal dalam satuan asli dan perhitungan yang diharapkan.
- Simpan artefak di `/tmp/<intent_id>/` dan sebutkan path-nya.

## 12. Severity & Kapan Berhenti

- Keuntungan finansial nyata (saldo bertambah, bayar 0, refund ganda) → `critical`.
- Akses ke fitur/kuota berbayar tanpa membayar → `high`.
- Double-spend terbatas pada kupon kecil → `high`/`medium` sesuai nominal.
- Step-skipping tanpa dampak data/uang → `medium`.
- Fail-open yang hanya menampilkan error → `low` (sering bukan temuan).
- Berhenti bila: invariant utama sudah diuji sekuensial dan paralel, state akhir
  tercatat, dan ladder tipe nilai sudah dicoba — catat di `record_fact`.

## 13. Pemetaan Tool

| Kebutuhan | Tool |
| :--- | :--- |
| Kredensial multi-peran | `auth_session` |
| Race / limit overrun / double-spend | `concurrency_probe` (`barrier`, `single_packet`) |
| Bandingkan transaksi normal vs batas | `http_diff` (baseline + variants, `repeat` untuk stabilitas) |
| Injeksi aritmetik pada field numerik | `verify_arith` (sqli/ssti — **bukan** oracle harga) |
| Request manual presisi | `http_request` |
| GraphQL mutation & paritas | `graphql_inspect`, `verify_graphql` |
| Otorisasi objek uji | `auth_matrix`, `verify_authz` |
| Catat invariant & hasil | `record_fact`, `report_finding` |