---
name: web2-api-js-audit
description: Metodologi inventarisasi kontrak API (OpenAPI/Swagger/Postman/GraphQL) dan analisis statis bundle JavaScript — js_extract untuk rute/parameter/secret, graphql_inspect & verify_graphql untuk GraphQL, path_probe/param_discover/canary_probe untuk permukaan tersembunyi — lalu prioritisasi ke audit kontrol akses.
---

# Audit Kontrak API & Bundle JavaScript

Skill ini dipakai saat permukaan target adalah **API modern**: SPA dengan bundle
JS besar, OpenAPI/Swagger/Postman, GraphQL, atau kombinasi web + mobile backend.

Prinsipnya: **bundle JS adalah peta jalan, bukan bukti bug.** Setiap endpoint,
parameter, atau kandidat secret yang ditemukan dari statis wajib diverifikasi
dengan request hidup sebelum dianggap ada.

## 0. Pemicu Cepat

| Permukaan | Langkah pertama |
| :--- | :--- |
| SPA dengan `app.[hash].js`, banyak chunk | `js_extract` pada URL halaman |
| Tersedia `openapi.json`, `swagger.json`, `api-docs` | ambil via `http_request`, enumerasi `paths` |
| Endpoint `/graphql`, `/api/graphql` | `graphql_inspect` → `verify_graphql` |
| Postman collection / HAR dari klien | ekstrak path & parameter, verifikasi live |
| Ada `sourceMappingURL` | ambil `.map` → rute asli & nama fungsi |
| Kandidat secret/API key di bundle | verifikasi live **sebelum** dilaporkan |
| Route tersembunyi (`/internal`, `/beta`, `/v0`) | `path_probe` preset `api`/`sensitive` |
| Parameter tak terdokumentasi | `param_discover` + `canary_probe` |

## 1. Aturan Main

1. **Scope dulu**: `path_probe`/`recon_exec` hanya ke host in-scope. Subdomain yang
   ditemukan dari JS tidak otomatis in-scope.
2. **Hemat konteks**: hasil besar (`js_extract`, `path_probe`) disimpan ke file,
   lalu dibaca slice yang relevan; jangan menempel ratusan URL ke laporan.
3. **Secret wajib disamarkan**: jangan menulis nilai rahasia mentah; tulis
   `sk_live_…(42 char)` atau hash 8 karakter pertama.
4. **Non-destruktif**: `path_probe` hanya GET/HEAD; jangan menyentuh endpoint
   destruktif yang ditemukan dari bundle (`DELETE /admin/purge`) sebelum yakin.
5. **Rate**: `path_probe` mengirim banyak request paralel — turunkan `concurrency`
   bila target punya WAF ketat atau rate limit per IP.
6. **Simpan artefak**: file JS asli, hasil ekstraksi, respons endpoint verifikasi →
   `/tmp/<intent_id>/`.

## 2. Kontrak API

### 2.1 Discovery

Cari spesifikasi pada path umum (pakai `path_probe` preset `api` atau daftar kustom):

```
/openapi.json  /openapi.yaml  /swagger.json  /swagger/v1/swagger.json
/api-docs  /v2/api-docs  /api/openapi.json  /redoc  /docs
/.well-known/openid-configuration          # metadata OAuth/OIDC
```

### 2.2 Yang diekstrak dari spesifikasi

| Field | Dipakai untuk |
| :--- | :--- |
| `paths` + method | inventaris endpoint, termasuk yang tidak dipakai UI |
| `parameters` (path/query/header) | kandidat injeksi & IDOR |
| `requestBody` schema | field mass-assignment (`role`, `tenantId`) |
| `security` | endpoint yang butuh auth vs publik |
| `servers` | host alternatif (staging/internal) — cek scope dulu |

Prioritaskan endpoint dengan **`is_write: true` + `has_id_param: true`**: di situ
BOLA/BFLA paling sering muncul. Lanjutkan ke `auth_matrix` + `verify_authz`.

### 2.3 Bila tidak ada spesifikasi

Bangun kontrak sendiri dari tiga sumber, lalu deduplikasi:
1. `js_extract` (rute dari bundle),
2. traffic nyata (`traffic_search`/`traffic_get`) saat memakai aplikasi,
3. `path_probe` (endpoint yang tidak direferensikan UI).

## 3. `js_extract` — Bundle JavaScript

```
js_extract { url: "https://target/", max_scripts: 25, timeout_sec: 20 }
```

Yang dikembalikan: endpoint/API path, URL penuh, referensi source map, nama
parameter, dan kandidat secret/token.

Cara memakai hasilnya:

| Hasil | Tindakan |
| :--- | :--- |
| `api_routes` | verifikasi live satu per satu dengan `http_request` (status, auth, bentuk respons) |
| `source_mapping_url` | ambil `.map` (bila publik) → nama fungsi, komentar, rute asli |
| nama parameter | masukkan ke `param_discover` / `canary_probe` |
| kandidat secret | **verifikasi dulu**: apakah masih valid, apa privilege-nya, apakah read-only |
| base URL alternatif | catat; jangan tembak bila di luar scope |

Aturan secret (penting):
- Kunci publik (Firebase, Stripe publishable, reCAPTCHA site key) **bukan** temuan.
- Kunci privat/secret baru bernilai bila terbukti memberi akses melebihi yang
  seharusnya — tunjukkan request yang berhasil memakainya, bukan hanya string.
- Bila key sudah tidak valid (401), laporkan sebagai observasi, bukan bug.

Source map publik: ambil `.map`, lalu cari `sourcesContent` yang memuat kode
asli — sering membuka nama endpoint internal dan logika otorisasi.

## 4. GraphQL

### 4.1 `graphql_inspect` (non-destruktif)

```
graphql_inspect { url: "https://target/graphql" }
```

Melaporkan: ketersediaan (`{__typename}`), apakah `__schema` terbuka, jumlah
type/query/mutation, field sensitif, dukungan **batching array**, dan dukungan
query via **GET**.

### 4.2 `verify_graphql`

Oracle introspeksi: menghitung tipe yang benar-benar dikembalikan server.
`class: "graphql"`. Dipakai untuk membuktikan introspection terbuka (bukan sekadar
menebak dari 200 OK).

### 4.3 Yang diuji setelah itu

| Vektor | Uji |
| :--- | :--- |
| Introspection terbuka | `verify_graphql` → daftar mutation sensitif |
| Batching | kirim array `[{query},{query}]` — rate limit/otorisasi per-operasi bisa bocor |
| Alias batching | satu request, banyak alias ke mutation yang sama (bypass limit) |
| Field otorisasi | `node(id:)` / `user(id:)` untuk objek milik user lain → `auth_matrix` |
| Otorisasi per-field | mutation memeriksa role, query tidak (atau sebaliknya) |
| GET query | query via GET bisa melewati WAF/proxy yang hanya memeriksa POST |
| Depth/kompleksitas | nesting ekstrem → DoS; **hanya** catat, jangan diuji agresif |

Untuk IDOR GraphQL, bukti tetap sama: dua sesi, objek milik A dibaca oleh B.

## 5. `param_discover` & `path_probe`

- `param_discover` (`preset: common|debug|redirect|headers`) menemukan parameter
  tersembunyi dengan kalibrasi baseline (jitter panjang/hash), jadi hasilnya
  rendah false-positive. Uji juga `location: "header"`.
- `path_probe` punya kalibrasi soft-404 otomatis (mengirim path acak dulu) —
  sangat penting pada SPA yang mengembalikan 200 untuk semua path.
- Setelah kandidat parameter ditemukan, lanjut ke `canary_probe` untuk melihat
  apakah input direfleksikan mentah/ter-escape/masuk header (indikasi XSS/header
  injection) sebelum menyentuh oracle yang lebih berat.

## 6. Fingerprint, WAF, dan Konteks

```
web_fingerprint { url: "https://target/" }
tls_inspect      { host: "target.example", port: 443 }
```

- `web_fingerprint`: tech stack, WAF, security headers, refleksi CORS, flag
  cookie, form + nama input, daftar script JS (langsung dipakai `js_extract`).
- `tls_inspect`: SAN certificate → subdomain/vhost tersembunyi (catat, cek scope).
- `cache_header_probe`: header unkeyed (`X-Forwarded-Host`, `X-Original-URL`)
  yang mempengaruhi cache — gunakan hanya untuk memetakan, bukan meracuni cache
  (tool ini otomatis menambahkan cache-buster).
- `cors_probe`: bedakan wildcard non-kredensial dari refleksi berbahaya dengan
  `Allow-Credentials: true`.
- `recon_exec`: jalankan `subfinder`/`httpx`/`katana`/`nuclei`/`ffuf` terstruktur
  (output JSON dipadatkan) bila perlu enumerasi lebih luas — tetap dalam scope.

## 7. Prioritisasi → Serahkan ke Skill Lain

Setelah inventaris selesai, jangan mengaudit semua endpoint satu per satu. Urutkan:

1. **Write + id param** → `web2-auth-access-control` (`auth_matrix` → `verify_authz`).
2. **Parameter dinamis** (filter/sort/search) → `web2-injection-sqli-ssti`.
3. **Upload/import** → `web2-file-upload-parser`.
4. **Alur transaksi/kuota** → `web2-business-logic-state`.
5. **Endpoint lama (`v0`, `legacy`)** → bandingkan kontrol dengan versi baru.

## 8. Gerbang Anti-False-Positive (sebelum `report_finding`)

Temuan **tidak boleh** dilaporkan bila:

- Endpoint hanya ada di bundle tetapi tidak pernah merespons (dead route).
- Route ditemukan di source map tetapi 404 di semua varian path.
- Kandidat secret tidak terbukti memberi akses (401/403 saat dipakai).
- Kunci publik (publishable/site key) dianggap kebocoran kredensial.
- "Introspection terbuka" tanpa mutation/field sensitif yang bisa dieksploitasi —
  turunkan ke informational, atau hubungkan ke dampak nyata.
- Path traversal/route admin hanya berupa string di JS tanpa endpoint hidup.
- Temuan GraphQL yang hanya "batching didukung" tanpa bypass limit yang terbukti.

Setiap klaim wajib menyertakan **pasangan kontrol**: request ke endpoint yang
ada vs varian yang tidak ada, atau sebelum/sesudah autentikasi.

## 9. Standar Bukti untuk Verifikator

| Kelas | Bukti minimum |
| :--- | :--- |
| Endpoint tak terdokumentasi | hasil `js_extract`/`path_probe` + respons hidup (status, body slice) |
| Kontrak API bocor | URL spesifikasi + jumlah path + contoh path sensitif |
| GraphQL introspection | output `verify_graphql` + mutation/field sensitif yang terdaftar |
| Batching/limit bypass | dua request (batch vs tunggal) + perbedaan yang terbukti |
| Kandidat secret | potongan tersamar + request yang membuktikan akses (atau catatan 401) |
| Parameter tersembunyi | output `param_discover` + respons yang berubah + `canary_probe` |
| Source map publik | URL `.map` + isi `sourcesContent` (slice) yang membuka rute internal |

Tambahan:
- Sebutkan jumlah endpoint ditemukan vs diuji (cakupan), bukan hanya temuan.
- Sertakan perintah reproduksi satu baris (`curl`) untuk endpoint kunci.
- Simpan artefak di `/tmp/<intent_id>/` dan sebutkan path-nya.

## 10. Severity & Kapan Berhenti

- Secret valid dengan privilege tinggi (write/admin) → `high`/`critical`.
- Endpoint admin/internal hidup tanpa otorisasi → `high`.
- GraphQL introspection + mutation sensitif tanpa otorisasi → `high`.
- Source map publik tanpa dampak langsung → `low`/informational.
- Endpoint tak terdokumentasi yang aman → informational (jangan dipaksakan jadi temuan).
- Berhenti bila: daftar path dari JS/kontrak sudah diverifikasi hidup/mati,
  endpoint prioritas tinggi sudah diserahkan ke skill yang tepat, dan cakupan
  dicatat di `record_fact`.

## 11. Pemetaan Tool

| Kebutuhan | Tool |
| :--- | :--- |
| Ekstraksi rute/parameter/secret dari JS | `js_extract` |
| Audit endpoint GraphQL | `graphql_inspect`, `verify_graphql` |
| Penemuan path/endpoint tersembunyi | `path_probe` (preset `common`/`sensitive`/`api`/`spring`/`admin`) |
| Penemuan parameter tersembunyi | `param_discover` (`common`/`debug`/`redirect`/`headers`) |
| Cek refleksi/encoding input | `canary_probe` |
| Fingerprint, WAF, CORS, cookie | `web_fingerprint`, `cors_probe`, `cache_header_probe` |
| Sertifikat & SAN | `tls_inspect` |
| Enumerasi terstruktur (CLI) | `recon_exec` (`subfinder`, `httpx`, `katana`, `nuclei`, `ffuf`) |
| Request presisi | `http_request` |
| Peta otorisasi hasil inventaris | `auth_matrix`, `verify_authz` |
| Catat & laporkan | `record_fact`, `report_finding` |