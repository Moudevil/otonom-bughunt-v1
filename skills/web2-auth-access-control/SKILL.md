---
name: web2-auth-access-control
description: Metodologi audit autentikasi dan kontrol akses multi-peran — BOLA/IDOR, BFLA, auth bypass, isolasi tenant, dan kebersihan sesi — dengan oracle deterministik auth_matrix, verify_authz, dan Auth Vault (auth_session), plus standar bukti yang diterima Verifikator.
---

# Audit Autentikasi & Kontrol Akses Multi-Peran

Skill ini dipakai saat target punya **lebih dari satu peran atau lebih dari satu
pemilik data**: user vs admin, tenant A vs tenant B, pemilik objek vs pengguna
lain. Semua klaim harus berupa perbandingan dua request yang bisa diulang, bukan
kesimpulan dari satu respons.

Prinsipnya: **kontrol akses hanya terbukti gagal bila request B (tidak berhak)
menghasilkan data atau efek yang seharusnya hanya milik A.**

## 0. Pemicu Cepat

| Permukaan | Kelas yang diuji |
| :--- | :--- |
| `GET /users/{id}`, `/orders/{id}`, `/invoices/{id}` | BOLA/IDOR (object-level) |
| `/admin/*`, `/internal/*`, aksi `DELETE`/`PUT` pada resource | BFLA (function-level) |
| Endpoint anak: `/orders/{id}/items`, `/users/{id}/documents` | BOLA turunan yang sering lupa diotorisasi |
| GraphQL `node(id:)`, mutation dengan `userId` | IDOR lewat GraphQL + mass assignment |
| Multi-tenant (`tenantId`, `orgId`, `companyId`) | isolasi tenant bocor |
| Login/refresh/logout, "login dari perangkat lain" | session fixation, token tidak dicabut, rotasi lemah |
| Header `X-Forwarded-*`, `X-Original-URL`, `X-Rewrite-URL` | auth bypass lewat path/header normalization |
| JWT dengan `role`/`tenant` di payload | eskalasi klaim, `alg` confusion (audit lokal: `jwt_audit`) |
| Objek publik yang "kebetulan" sama isinya | jangan salah klasifikasi: publik ≠ bocor |

## 1. Aturan Main

1. **Scope dulu**: hanya host in-scope. Jangan memakai akun milik user nyata; buat
   akun uji sendiri di tenant uji.
2. **Minimal tiga peran**: `anon` (tanpa sesi), `user_a` (pemilik objek),
   `user_b` (pengguna lain, sebaiknya beda tenant bila ada). Tambah `admin` hanya
   bila ada di scope.
3. **Non-destruktif**: untuk BFLA, buktikan akses baca lebih dulu; aksi tulis
   (`DELETE`, `PUT`, `approve`) hanya pada objek uji milik sendiri.
4. **Rate**: `auth_matrix` mengirim N endpoint × M peran. Batasi 1–5 endpoint per
   panggilan dan jangan mengulang lebih dari 3× pada endpoint yang sama.
5. **Simpan artefak**: request/response mentah, header per peran, dan id objek →
   `/tmp/<intent_id>/`.
6. **Jangan menebak status**: `403` pada satu peran bukan bukti aman, dan `200`
   pada peran lain belum tentu bocor — bandingkan body, bukan hanya status.

## 2. Siapkan Peran di Auth Vault (`auth_session`)

Semua oracle di bawah menerima nama sesi, jadi kredensial cukup disimpan sekali.

```
auth_session { action: "save", name: "user_a",
  headers: { "Authorization": "Bearer <token-a>" }, notes: "owner objek uji" }

auth_session { action: "save", name: "user_b",
  cookies: { "sessionid": "<sid-b>" }, notes: "pengguna lain, tenant sama" }

auth_session { action: "save", name: "anon", headers: {}, notes: "tanpa sesi" }

auth_session { action: "list" }                       # cek isi vault
auth_session { action: "refresh", name: "user_a",
               login_url: "https://target/api/login",
               login_body: "{\"email\":\"...\",\"password\":\"...\"}" }
```

Aturan penamaan: `anon`, `user_a`, `user_b`, `admin`. Jangan menyimpan kredensial
mentah di body laporan — cukup sebut nama sesi vault.

## 3. Petakan Permukaan Sebelum Menembak

Inventaris endpoint yang punya **penanda kepemilikan**: id numerik/UUID, slug,
nama file, `tenantId`, `ownerId`. Untuk tiap endpoint catat:

| Item | Contoh |
| :--- | :--- |
| Metode & path | `GET /api/v2/orders/{id}` |
| Peran yang berhak (menurut UI) | pemilik order, admin tenant |
| Bentuk id | integer berurutan / UUID v4 |
| Data sensitif di respons | alamat, email, nominal, token |
| Endpoint anak | `/orders/{id}/items`, `/orders/{id}/invoice` |

Prioritas: endpoint **baca** dengan id mudah ditebak → endpoint **anak** →
endpoint **tulis** → endpoint admin.

## 4. `auth_matrix` — Peta Cepat Antar Peran

Dipakai untuk menyaring: mana endpoint yang publik, mana yang terlindungi, mana
yang harus diperiksa manual.

```
auth_matrix {
  endpoints: [
    { url: "https://target/api/orders/1001", method: "GET" },
    { url: "https://target/api/users/55/profile", method: "GET" }
  ],
  roles: [
    { name: "anon",   is_unauth: true },
    { name: "user_a", session: "user_a", is_owner: true },
    { name: "user_b", session: "user_b" }
  ]
}
```

Cara membaca klasifikasi:

| Kelas | Arti | Tindakan |
| :--- | :--- | :--- |
| `likely_public_data` | respons anon ≈ respons owner | cek apakah memang publik (katalog, harga). Bukan bug. |
| `protected_ok` | anon/other ditolak, owner dapat data | kontrol bekerja; simpan sebagai baseline |
| `potential_idor_bola` | `user_b` dapat body ≈ owner | **kandidat utama** → lanjut `verify_authz` |
| `divergent_review` | status/body berbeda tak berpola | periksa manual (soft-404, redirect login, filter per tenant) |

Jangan langsung melaporkan `potential_idor_bola`: matrix hanya *hint*, bukan bukti.

## 5. `verify_authz` — Oracle Replay Lintas Peran

Ini pembuktian deterministiknya: request identik dijalankan dengan dua sesi.

```
verify_authz {
  class: "idor",
  url: "https://target/api/orders/1001",
  method: "GET",
  role_a: "user_a",     # pemilik sah
  role_b: "user_b"      # penyerang
}
```

Syarat lulus:
- `role_b` menerima **data milik A**, bukan halaman login, bukan 404, bukan body kosong.
- Bukti harus memuat **potongan field spesifik milik A** (mis. `order_id`, email,
  alamat, nominal) — sebutkan di laporan, jangan seluruh body.
- Untuk kelas `auth_bypass`, `role_a` = pengguna sah, `role_b` = `anon`.

Kalau hasilnya ambigu (mis. body mirip karena template sama), jatuhkan ke
`http_diff` dengan `baseline` = respons owner dan `variants` = respons penyerang,
lalu lihat `json_changed_values`/`shared_sensitive_keys`.

## 6. BOLA/IDOR — Variasi yang Sering Terlewat

1. **Endpoint anak**: otorisasi diperiksa di `/orders/{id}` tetapi tidak di
   `/orders/{id}/items` atau `/orders/{id}/invoice.pdf`.
2. **ID berbentuk lain**: `?orderId=`, `?id=`, path segment ganda
   (`/users/55/../55/`), id di body JSON, id di header (`X-User-Id`).
3. **Batch/list**: `?ids=1,2,3` atau `POST /graphql` dengan `nodes(ids:[...])`
   mengembalikan objek milik user lain dalam satu respons.
4. **Referensi tak langsung**: `fileId`, `attachmentId`, `invoiceNo`, `trackingNo`
   yang bisa ditebak atau berurutan.
5. **Soft-deleted**: objek yang sudah dihapus owner tetapi masih bisa dibaca user lain.
6. **Enumerasi**: tunjukkan 2–3 id valid saja (bukan seluruh rentang) agar tidak
   dianggap pemindaian masif.

## 7. BFLA — Kontrol Akses Tingkat Fungsi

Uji apakah **aksi** (bukan hanya data) dibatasi per peran:

1. **Forced browsing**: buka route admin langsung dengan sesi `user_a`.
2. **Method tampering**: endpoint `GET` aman, tapi `DELETE`/`PUT` pada URL sama
   tidak memeriksa peran; coba juga `X-HTTP-Method-Override`.
3. **Endpoint tersembunyi**: `/api/internal/*`, `/api/v1/admin/*` yang tidak
   dipakai UI; temukan lewat `path_probe` dan bundle JS (`js_extract`).
4. **Role dari klien**: kirim `role=admin`, `isAdmin=true`, `tenantId=<lain>` di
   body update profil → mass assignment (buktikan nilainya benar-benar berubah).
5. **UI-only guard**: tombol admin disembunyikan di frontend, tetapi endpoint-nya
   tetap menerima request dari peran rendah.

Untuk semua di atas, bukti = respons sukses + efek yang bisa diverifikasi
(mis. data admin terbaca, atau field berubah saat dibaca ulang).

## 8. Auth Bypass — Pola yang Diuji

- **JWT**: audit token lokal dengan `jwt_audit` (deteksi `alg=none`, key
  confusion, `jku`/`x5u`/`kid` berbahaya, tanpa `exp`). Uji klaim `role`/`tenant`
  yang diterima server tanpa verifikasi ulang.
- **Header spoofing**: `X-Forwarded-For: 127.0.0.1`, `X-Original-URL`,
  `X-Rewrite-URL`, `X-Forwarded-Host`, `X-User-Id` — bypass route atau filter IP.
- **Path normalization**: `/admin`, `/admin/`, `/Admin`, `/admin%2f`, `//admin`,
  `/./admin`, `/api/v1/../v1/admin`.
- **Cookie/parse quirk**: cookie ganda (`role=user; role=admin`), array vs string
  (`role[]=admin`), case (`Admin`), tipe (`{"role":true}`), trailing space.
- **Parameter pollution**: `?role=user&role=admin` — cek mana yang dipakai server.
- **Token alternatif**: header `Authorization` diabaikan tapi cookie dipakai, atau
  sebaliknya; token query `?access_token=` yang lebih longgar.

## 9. Kebersihan Sesi

Fokus ke efek yang bisa dibuktikan, bukan ke skor header:

1. **Fixation**: set cookie sesi sendiri sebelum login → apakah ID itu dipakai
   setelah login tanpa rotasi?
2. **Logout**: setelah logout, token/cookie lama masih menerima request? Uji dari
   klien lain, bukan hanya dari browser yang sama.
3. **Refresh**: refresh token dipakai 2× → keduanya berhasil berarti rotasi tidak
   diterapkan.
4. **Sesi paralel**: login perangkat kedua → sesi pertama tetap hidup? Catat
   kebijakan yang diharapkan dari UI/dokumentasi.
5. **Atribut cookie** (`HttpOnly`, `Secure`, `SameSite`): hanya dilaporkan bila
   ada jalur eksploitasi nyata (mis. XSS yang mencuri sesi). Tanpa jalur itu,
   cukup dicatat sebagai observasi, **bukan temuan**.

## 10. Isolasi Tenant

Bila ada `tenantId`/`orgId`:
- Bandingkan respons `user_a` (tenant 1) vs `user_b` (tenant 2) pada objek yang
  id-nya diketahui.
- Uji `tenant` di body/header yang bisa diubah, bukan hanya di URL.
- Uji endpoint agregat (dashboard, export, search) yang bisa membocorkan hitungan
  atau nama objek lintas tenant tanpa akses langsung.

## 11. Gerbang Anti-False-Positive (sebelum `report_finding`)

Temuan **tidak boleh** dilaporkan bila:

- Respons `user_b` identik dengan `anon` dan isinya memang data publik.
- Perbedaan hanya status (302 ke login vs 200 halaman kosong) tanpa data.
- Data yang terlihat "milik A" sebenarnya data publik yang juga ditampilkan ke B.
- IDOR hanya terlihat pada objek milik akun uji sendiri di tenant yang sama.
- Klaim eskalasi peran tanpa bukti field benar-benar berubah (dibaca ulang).
- `403` pada satu varian dianggap "aman" tanpa menguji varian path/method lain.
- Temuan hanya dari `auth_matrix` (hint) tanpa `verify_authz`/`http_diff`.

Setiap klaim wajib menyertakan **pasangan kontrol**: respons owner vs respons
penyerang, dengan id objek dan nama sesi yang sama di kedua request.

## 12. Standar Bukti untuk Verifikator

| Kelas | Bukti minimum |
| :--- | :--- |
| BOLA/IDOR | id objek, respons `user_a` vs `user_b`, potongan field milik A di respons B |
| IDOR list/batch | request dengan beberapa id, respons memuat objek milik user lain |
| BFLA | request aksi admin dari sesi `user_a` + respons sukses + efek terbaca ulang |
| Mass assignment | body request + respons + bukti field berubah saat dibaca ulang |
| Auth bypass (JWT) | token asli vs termanipulasi + klaim yang diterima server (`jwt_audit` untuk analisis) |
| Bypass header/path | varian header/path yang berhasil + kontrol varian yang gagal |
| Sesi tidak dicabut | token/cookie lama dipakai setelah logout/refresh → respons sukses |
| Isolasi tenant | dua akun beda tenant, objek sama, respons B memuat data tenant 1 |

Tambahan:
- Sebutkan nama sesi vault, bukan token mentah.
- Sertakan perintah reproduksi satu baris (`curl`) per request.
- Simpan artefak di `/tmp/<intent_id>/` dan sebutkan path-nya.
- Jangan menyebut path internal server atau identitas platform di laporan eksternal.

## 13. Severity & Kapan Berhenti

- Baca data sensitif lintas user/tenant (PII, dokumen, keuangan) → `high`/`critical`.
- Aksi administratif dari peran rendah (hapus, approve, ubah role) → `high`.
- Akses tanpa auth ke data privat → `critical` bila massal, `high` bila terbatas.
- Sesi tidak dicabut / refresh tidak rotasi → `medium`.
- Enumerasi tanpa data sensitif → `low`; jangan naikkan tanpa dampak.
- Berhenti bila: seluruh peran sudah dipetakan lewat `auth_matrix`, kandidat sudah
  diuji `verify_authz`, dan ladder path/header/method sudah dicatat di `record_fact`.

## 14. Pemetaan Tool

| Kebutuhan | Tool |
| :--- | :--- |
| Simpan kredensial per peran | `auth_session` (save/list/get/refresh/delete) |
| Peta cepat endpoint × peran | `auth_matrix` |
| Bukti replay lintas peran | `verify_authz` (class `idor`/`auth_bypass`) |
| Bandingkan body/status detail | `http_diff` |
| Request manual presisi | `http_request` |
| Analisis token JWT | `jwt_audit` |
| Temukan endpoint tersembunyi | `path_probe`, `js_extract`, `param_discover` |
| Header/CORS/cache yang membocorkan | `cors_probe`, `cache_header_probe` |
| Bukti eksekusi di browser | `dom_verify` |
| Catat & laporkan | `record_fact`, `report_finding` |