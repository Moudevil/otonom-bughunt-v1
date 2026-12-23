---
name: mobile-api-backend-audit
description: Metodologi mengaudit backend API yang melayani aplikasi mobile — akuisisi APK/IPA, ekstraksi endpoint dan kontrak dari klien, bypass pinning/attestation untuk melihat trafik nyata, lalu pembuktian BOLA/IDOR, logika bisnis, replay, OTP, dan device token di sisi server. Termasuk gerbang yang membedakan temuan server-side nyata dari kelemahan client-side yang bukan bug.
---

# Mobile API Backend Audit

Skill ini dipakai saat target punya **aplikasi mobile (Android/iOS)** dan
permukaan yang dinilai adalah **API backend-nya**: endpoint yang hanya dipakai
app, aturan auth khusus mobile, device binding, dan logika bisnis yang tidak
terlihat dari web.

Prinsipnya: **klien mobile adalah alat recon, bukan objek laporan.** Yang
dilaporkan hanya perilaku server yang bisa dibuktikan lewat HTTP: objek milik
user lain terbaca, saldo/harga berubah, token bisa dipakai ulang, atau kontrol
yang diandalkan server ternyata bisa dilewati dengan request biasa.

## 0. Pemicu Cepat

| Permukaan | Kelas yang diuji |
| :--- | :--- |
| APK/IPA target tersedia atau app publik di store | ekstraksi endpoint, host, feature flag, kredensial |
| Endpoint `/api/v1|v2`, `/m/`, GraphQL, gRPC | BOLA/IDOR, mass assignment, schema abuse |
| Login mobile dengan OTP/SMS/WhatsApp | rate limit, OTP reuse, user enumeration, token lifetime |
| Fitur transaksi (topup, transfer, checkout, refund) | manipulasi nominal/kuantitas, race, replay |
| Device binding / "login perangkat baru" | deviceId spoof, binding bypass, session takeover |
| Push notification & device token | registrasi token milik user lain, injection payload |
| Attestation (Play Integrity / App Attest) / mTLS / pinning | apakah server benar-benar memverifikasi |
| Versi app lama (`v0`, `legacy`, `beta`) | kontrol yang tidak diterapkan ulang di endpoint lama |
| Deep link / universal link | open redirect, token leakage, intent ke komponen internal |

## 1. Aturan Main

1. **Scope dulu**: host backend in-scope. Binary app di app store sering **di luar**
   scope program; perlakukan sebagai bahan recon, jangan publikasikan isi binary.
2. **Jangan bypass store**: dilarang menyamar sebagai app resmi, mendaftar akun
   developer palsu, atau mengunggah ulang app.
3. **Akun uji milik sendiri**, dua akun (A dan B) untuk uji lintas user, dan
   **satu** akun sekunder di tenant berbeda bila uji isolasi tenant diperlukan.
4. **Non-destruktif**: jangan menyelesaikan transaksi yang memindahkan dana nyata;
   hentikan pada request yang membuktikan perbedaan, lalu batalkan/refund.
5. **Attestation**: memalsukan Play Integrity/App Attest untuk mengakses API
   produksi hanya boleh bila scope menyebutkan uji mobile; kalau ragu, batasi ke
   endpoint yang tidak memerlukan attestation dan catat sebagai hipotesis.
6. **Simpan artefak**: request/response mentah, log `mitmdump` (HAR), hash APK,
   versi app, dan perangkat/emulator yang dipakai → `/tmp/<intent_id>/`.
7. **Rate**: OTP dan endpoint auth bisa memicu lockout nyata. Batasi percobaan
   (`≤ 5` per jam per akun uji) dan catat lockout sebagai temuan bila terjadi.

## 2. Akuisisi & Dekompilasi (recon)

```sh
apkeep -a <package> .                       # ambil APK versi store
apktool d app.apk -o out                     # manifest, resource, smali
jadx -d jadx-out app.apk                     # decompile Java/Kotlin
blutter <path-libapp.so> out-flutter         # Flutter: snapshot + Dart
mobsfscan . --json > mobsf.json              # sinyal cepat (pinning, secret)
gitleaks detect --no-git -s . --report-format json -r leaks.json
```

Yang dicari dari artefak:

| Target | Cara cepat |
| :--- | :--- |
| Base URL & host allowlist | `rg -o 'https?://[a-zA-Z0-9._/-]+'`, `strings libapp.so` |
| Endpoint tersembunyi | `rg '/(api|v[0-9])/[a-z0-9/_-]+'` di smali/jadx |
| Feature flag & gating | `BuildConfig`, `FirebaseRemoteConfig`, `remoteconfig` JSON |
| Skema GraphQL | file `.graphql`, `schema.json`, atau introspection saat runtime |
| Protobuf/gRPC | `blackboxprotobuf`, `grpcurl list` ke host in-scope |
| Secret hardcoded | `gitleaks`; verifikasi dampak sebelum dilaporkan |
| Versi & channel | `versionName`, `versionCode`, flavor `beta`/`staging` |

Host staging/internal yang muncul **tidak otomatis in-scope** → catat, jangan tembak.

## 3. Melihat Trafik Nyata

1. Jalankan emulator/perangkat uji dengan proxy ke `mitmdump` (`-w flows.mitm`).
2. Pasang CA mitm di store perangkat; bila app menolak, itu tanda pinning.
3. Bypass pinning **hanya** untuk observasi, dengan `frida`:
   ```sh
   frida -U -f <package> -l pinning-bypass.js --no-pause
   ```
   Catat bahwa bypass dilakukan; jangan klaim "pinning lemah" sebagai bug sendiri.
4. Simpan alur: login, refresh token, transaksi, upload, push registration.
5. Bila attestation memblokir total, dokumentasikan sebagai batasan uji, dan
   lanjutkan pada endpoint yang menerima token biasa.

## 4. Autentikasi Mobile

Uji di sisi **server**, bukan di klien:

- **Token lifetime & refresh**: apakah access token pendek tapi refresh token
  tidak pernah rotasi? Uji refresh 2x dengan token sama → bila keduanya berhasil,
  itu bukti rotation tidak diterapkan.
- **Logout**: token lama masih valid setelah logout? Uji request setelah logout
  dari perangkat lain.
- **OTP**: kirim ulang OTP → apakah OTP lama tetap berlaku? Apakah OTP 4–6 digit
  bisa di-brute tanpa lockout? Apakah respons membedakan user ada/tidak?
- **Device binding**: login dari perangkat kedua dengan kredensial sama → apakah
  sesi lama tetap hidup, dan apakah `deviceId` kiriman klien dipercaya?
- **Attestation**: kirim request tanpa header attestation dari klien non-mobile
  (curl) → bila diterima, kontrol itu tidak ditegakkan server.
- **JWT**: periksa `alg`, `exp`, `kid`, klaim role/tenant dengan `jwt_tool`
  (`jwt_tool <token> -M at -t <url>`); uji `alg=none` hanya bila server menerima.

Bukti sah = respons server yang berubah karena manipulasi, bukan string di binary.

## 5. Otorisasi (BOLA/IDOR) — bagian paling produktif

Gunakan `auth_matrix` untuk memetakan role × endpoint, lalu `verify_authz` untuk
membuktikan akses lintas user pada objek nyata.

Langkah baku:

1. Dengan akun A, buat objek (pesanan, tiket, dokumen, rekening) → catat id.
2. Dengan akun B (user lain, tenant sama), panggil endpoint objek itu memakai id A.
3. Ulangi untuk endpoint **anak**: `/orders/{id}/items`, `/users/{id}/documents`.
4. Uji **mass assignment**: kirim field milik server (`role`, `tenantId`,
   `balance`, `isVerified`, `ownerId`) di body update milik sendiri.
5. Uji **ID tidak berurutan**: UUID vs integer; integer memudahkan enumerasi —
   tunjukkan beberapa id valid, jangan seluruh ruang id.
6. Untuk objek file/media: pakai URL hasil upload (lihat skill
   `web2-file-upload-parser`) dan uji akses tanpa auth.

Bukti sah = body respons B berisi data A (potongan field yang jelas milik A),
dengan **dua** request dan dua token yang tercatat.

## 6. Logika Bisnis & Race

- **Manipulasi angka**: harga, kuantitas, diskon, nominal transfer. Uji nilai
  negatif, nol, pecahan, overflow, dan ketidakcocokan antara `total` yang dikirim
  klien dengan jumlah item. Buktikan dengan `http_diff` (baseline transaksi normal
  vs varian) lalu baca ulang state dari server. Catatan: `verify_arith` adalah
  oracle **injeksi aritmetik** (sqli/ssti, menuntut hasil `9801547` dan `10319667`
  muncul), bukan oracle harga — pakai hanya bila angka diteruskan ke query/template.
- **Race**: `concurrency_probe` pada klaim kupon, redeem poin, refund ganda,
  atau "sekali pakai" token. Bukti = dua respons sukses untuk satu hak.
- **Idempotency**: kirim request transfer yang sama 2x dengan `Idempotency-Key`
  sama dan berbeda → bila keduanya membuat transaksi, itu bukti.
- **Replay**: tangkap request bertanda tangan (HMAC/nonce/timestamp) → kirim
  ulang. Bila diterima, buktikan dengan dua respons sukses.
- **State machine**: lewati langkah (bayar → refund tanpa settle), atau ubah
  status langsung (`status=completed`) bila field diterima dari klien.

## 7. Push, Device Token, dan Deep Link

- **Token registration**: kirim `deviceToken` milik perangkat lain (dari akun B)
  ke endpoint akun A → bila notifikasi A mendarat di perangkat B, itu kebocoran
  lintas akun.
- **Injection**: kirim payload di field yang muncul di notifikasi (`title`,
  `body`, `data.deepLink`) → uji apakah renderer notifikasi mengeksekusi HTML/intent.
- **Deep link**: link ke `app://reset?token=...` di log/browser → uji kebocoran
  token lewat Referer atau log; open redirect ke domain luar.
- **Uninstall/logout**: apakah token perangkat dicabut? Uji kirim push setelah logout.

## 8. Endpoint Lama & Channel Samping

- Cari host/versi lama dari binary (`v0`, `legacy`, `staging`, `sandbox`,
  `*.internal`). Uji hanya host in-scope.
- Bandingkan kontrol: endpoint baru memakai rate limit + attestation, endpoint
  `v0` tidak.
- Periksa **admin/BFF** yang dipakai app internal (build flavor `dev`).
- Cek header versi (`X-App-Version`, `User-Agent`) yang bisa dipalsukan untuk
  melewati gating fitur.

## 9. Gerbang Anti-False-Positive (sebelum `report_finding`)

Temuan mobile **tidak boleh** dilaporkan bila:

- Hanya kelemahan **client-side**: hardcoded URL, `debuggable=true`, string
  terlihat, atau kunci publik di binary — tanpa jalur server yang bisa dieksploitasi.
- "Certificate pinning tidak ada" tanpa bukti dampak server (itu informational,
  bukan bug dengan dampak langsung).
- Hardcoded API key tanpa bukti bahwa key itu punya privilege (uji dulu: read-only?
  terbatas origin? sudah revoke?).
- Attestation bypass yang hanya membuktikan "saya bisa jalankan app di emulator"
  tanpa akses ke data/aksi yang seharusnya terlarang.
- Endpoint staging/internal di luar scope.
- Respons berbeda hanya karena status 404/401/500 generik atau soft-404.
- Race/replay yang tidak menghasilkan dua efek sukses yang dapat dihitung.
- Temuan yang hanya muncul dengan akun uji milik sendiri tanpa jalur ke korban.

Setiap klaim wajib menyertakan **pasangan kontrol**: request A (pemilik sah) vs
request B (penyerang), dengan respons keduanya.

## 10. Standar Bukti untuk Verifikator

| Kelas | Bukti minimum |
| :--- | :--- |
| BOLA/IDOR | id objek A, dua token (A & B), dua respons; body B memuat data A |
| Mass assignment | body request dengan field server + respons yang menunjukkan field berubah |
| OTP/brute | jumlah percobaan, respons sebelum/sesudah lockout, bukti tidak ada rate limit |
| Refresh/logout | token lama dipakai setelah logout/refresh → respons sukses |
| Attestation/pinning | request dari klien non-mobile yang diterima, atau bypass dengan catatan caranya |
| JWT | token asli vs token termanipulasi, klaim yang diterima server |
| Manipulasi angka | body request + respons + re-read state (`http_diff`) |
| Race | dua respons sukses untuk satu hak, timestamp berdekatan (`concurrency_probe`) |
| Replay | request bertanda tangan, dua respons sukses |
| Push/device | token perangkat B di akun A, bukti notifikasi diterima B |
| Deep link | link + kebocoran token/redirect + tujuan akhir |

Aturan tambahan:
- Sertakan **hash SHA-256 APK/IPA** dan `versionName`/`versionCode` yang diuji.
- Sertakan perintah reproduksi satu baris (`curl`) — bukan langkah UI app.
- Simpan HAR/flow mitm di `/tmp/<intent_id>/` dan sebutkan path-nya.
- Jangan menyebut path internal server atau identitas platform di laporan eksternal.
- Sebutkan perangkat/emulator, versi Android/iOS, dan apakah attestation di-bypass.

## 11. Severity & Kapan Berhenti

- Akses lintas akun ke data sensitif atau eksekusi transaksi atas nama korban →
  `critical`/`high` sesuai dampak.
- Manipulasi saldo/harga yang menghasilkan keuntungan nyata → `high`.
- OTP brute tanpa lockout pada alur sensitif → `high`.
- Token tidak dicabut saat logout / refresh tidak rotasi → `medium`.
- Client-side hardening (pinning, obfuscation, `debuggable`) → `informational`,
  dan biasanya **tidak** dilaporkan ke program bounty.
- Berhenti hanya bila: seluruh permukaan auth/otorisasi/logika sudah dipetakan di
  `auth_matrix`, ladder replay/race sudah dicoba dan dicatat di `record_fact`,
  atau kontrol server terbukti konsisten.

## 12. Pemetaan Tool

| Kebutuhan | Tool |
| :--- | :--- |
| Ambil APK/IPA | `apkeep`, `adb pull` |
| Dekompilasi Android | `apktool`, `jadx`, `blutter` (Flutter) |
| Scan cepat & secret | `mobsfscan`, `gitleaks`, `rg` |
| Intersepsi trafik | `mitmdump` (HAR), `frida` (+ bypass pinning) |
| Protobuf/gRPC | `grpcurl`, `buf`, `flagship-py` (`blackboxprotobuf`) |
| Peta otorisasi role/endpoint | `auth_matrix`, `verify_authz` |
| Manipulasi angka/harga | `http_diff` (bukan `verify_arith`, itu oracle injeksi) |
| Race & replay | `concurrency_probe` (`barrier` / `single_packet`) |
| JWT | `jwt_audit` (analisis klaim lokal), `jwt_tool` (forge/manipulasi) |
| OOB / blind callback | `verify_oob` (`class: "ssrf"`/`"xxe"`/`"blind_rce"`), `oob_probe`, `interactsh-client` |
| Replay presisi & TLS fingerprint | `flagship-py` (`httpx`/`curl_cffi`) |
| Bukti eksekusi di webview | `dom_verify`, `mcp__browser__*` |