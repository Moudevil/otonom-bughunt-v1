---
name: mobile-android-audit
description: Metodologi audit keamanan statis aplikasi Android (Java/Kotlin & Flutter) menggunakan apkeep, apktool, jadx, blutter, ripgrep, mobsfscan, dan semgrep secara terstruktur.
---

# Audit Keamanan Statis Aplikasi Android & Flutter

Gunakan panduan ini saat target mencakup aplikasi Android (nama paket Play Store, tautan APK/XAPK/Split-APK, atau aplikasi Flutter). Semua pengujian tetap tunduk pada scope resmi tugas.

## 1. Akuisisi & Ekstraksi APK / Split-APK / XAPK
1. Unduh paket target ke direktori kerja tugas menggunakan `apkeep`:
   - `apkeep -a <package.name> <out_dir>` (default APKPure, atau `-d f-droid` / `-d google-play` bila relevan).
2. Jika hasil berupa bundle Split-APK (`.xapk`, `.apks`, `.apkm`), ekstrak dengan `unzip` atau `7z x <file> -o<dir>`:
   - Identifikasi `base.apk` dan split arsitektur (`config.arm64_v8a.apk`) serta metadata paket menggunakan `aapt dump badging <base.apk> | head -n 40`.

## 2. Inspeksi Manifest, Konfigurasi Jaringan & Resource (`apktool`)
1. Dekode manifest & resource:
   - `apktool d -f -o <dir_apktool> <base.apk>`
2. Periksa `<dir_apktool>/AndroidManifest.xml`:
   - `android:debuggable="true"`, `android:allowBackup="true"`, `android:usesCleartextTraffic="true"`, `android:networkSecurityConfig`.
   - Komponen `exported="true"` (Activity, Service, BroadcastReceiver, ContentProvider) tanpa proteksi permission memadai.
   - `intent-filter` dan deep link (`android:scheme`, `android:host`, `android:pathPrefix`, `android:autoVerify`).
3. Periksa `<dir_apktool>/res/xml/network_security_config.xml` (trust user CA, domain cleartext, konfigurasi pinning) dan `<dir_apktool>/res/values/strings.xml` (endpoint backend, Firebase/Supabase/GCP URL, OAuth client ID, kunci konfigurasi).

## 3. Decompilasi Java/Kotlin (`jadx`) & Pencarian Pola (`rg`)
1. Dekompilasi kode:
   - `jadx -d <dir_jadx> --deobf --no-res -j 4 <base.apk>`
2. Gunakan `rg` (`ripgrep`) pada `<dir_jadx>/sources` untuk memetakan permukaan serangan & konfigurasi sensitif:
   - Endpoint & API backend: `rg -n -i "https?://|wss?://|graphql|/api/v[0-9]" <dir_jadx>/sources`
   - WebView & JS bridge: `rg -n "setJavaScriptEnabled|addJavascriptInterface|setAllowUniversalAccessFromFileURLs|setAllowFileAccessFromFileURLs" <dir_jadx>/sources`
   - TLS/TrustManager kustom: `rg -n "X509TrustManager|HostnameVerifier|ALLOW_ALL_HOSTNAME_VERIFIER|onReceivedSslError" <dir_jadx>/sources`
   - Penyimpanan lokal & rahasia: `rg -n -i "SharedPreferences|KeyStore|BEGIN PRIVATE KEY|AIza|AKIA|Bearer |client_secret" <dir_jadx>/sources`
   - Handler deep link / Intent URI: `rg -n "getIntent\(\)|getData\(\)|getQueryParameter" <dir_jadx>/sources`

## 4. Analisis Aplikasi Flutter (`blutter`)
1. Deteksi Flutter: periksa keberadaan `lib/arm64-v8a/libflutter.so` dan `lib/arm64-v8a/libapp.so` (di dalam `base.apk` atau `config.arm64_v8a.apk`).
2. Ekstrak folder `lib/arm64-v8a` lalu jalankan:
   - `blutter <path_ke_lib/arm64-v8a> <out_blutter>`
3. Analisis hasil `blutter`:
   - `pp.txt` (Object Pool strings — URL API, header, route, flag fitur, konfigurasi RPC/wallet).
   - `objs.txt` (struktur objek Dart) dan `asm/` (simbol kelas/fungsi Dart).
   - Gunakan `rg` pada `pp.txt`, `objs.txt`, dan `asm/` untuk menemukan endpoint backend tersembunyi, alur autentikasi/otorisasi, dan logika bisnis kritis.

## 5. SAST Otomatis (`mobsfscan` & `semgrep`)
1. Jalankan pemindaian OWASP MASVS pada hasil dekompilasi:
   - `mobsfscan --json -o mobsfscan.json <dir_jadx>/sources`
2. Jalankan pemindaian pola terstruktur (tanpa telemetri):
   - `semgrep --metrics=off --config auto <dir_jadx>/sources` (atau gunakan `--pattern` spesifik untuk verifikasi cepat).
3. Lakukan triage manual terhadap hasil scanner — baca konteks kode asli sebelum menaikkan temuan agar bebas false positive.

## 6. Verifikasi Dampak Nyata (Anti-False-Positive)
- Jangan melaporkan temuan statis teoritis tanpa konteks dampak nyata.
- Setiap endpoint API, kredensial/API key, misconfig Firebase/storage, atau celah otorisasi yang ditemukan dari APK/Flutter wajib diuji dan diverifikasi dampaknya pada target in-scope sesuai prinsip `web2-auth-access-control`, `web2-api-js-audit`, dan `web2-evidence-verification`.
