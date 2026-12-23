---
name: flagship-toolchain
description: Katalog dan panduan pemakaian cepat seluruh tool flagship terpasang (CodeQL, Joern, ast-grep, LSP, mitmdump, grpcurl, buf, webcrack, sourcemapper, clairvoyance, httpx/ffuf/nuclei/katana, sqlmap/ghauri/arjun/dalfox/gau/waybackurls/qsreplace, Ghidra analyzeHeadless, ghidriff, pwndbg, radare2, frida, AFL++, Jazzer, Z3, Trivy, Syft, asar, flagship-py).
---

# Katalog Tool Flagship Terpasang

Semua CLI di bawah ini sudah tersedia di `PATH` (`/usr/local/bin` atau `/usr/bin`) dan siap dipakai langsung oleh agent dalam batas scope tugas.

## Tabel Pemicu Cepat (Situasi -> Tool Langsung)

| Situasi / Permukaan Target | Tool Langsung yang Dipakai |
| :--- | :--- |
| Bundle JS / Webpack / Vite / `.js.map` | `webcrack` / `sourcemapper` + `rg` |
| GraphQL introspection mati / tersembunyi | `clairvoyance` + `graphql_inspect` |
| Endpoint gRPC / Protobuf | `grpcurl` / `buf` / `flagship-py` (`blackboxprotobuf`) |
| TLS fingerprint / WAF / HTTP replay kompleks | `flagship-py` (`curl_cffi`/`httpx`) / `mitmdump` / `mcp__browser__*` |
| Fuzzing endpoint / parameter / crawl dalam | `ffuf` / `katana` / `nuclei` / `httpx` |
| Repo OSS / source code in-scope | `ast-grep` (**JANGAN** `sg`), `codeql`, `joern`, `semgrep` |
| Binary / patch diffing / APK / Electron / Container | `analyzeHeadless` + `ghidriff`, `jadx` / `blutter`, `asar`, `trivy` |
| Endpoint/parameter dinamis (filter, sort, search, export, JSON filter) | `arjun` (temukan parameter) -> `qsreplace` (transport payload) -> `sqlmap` / `ghauri` |
| Dugaan SQLi (boolean/error/time-based, ORDER BY/GROUP BY) | `sqlmap` (`--technique=BEUST`) / `ghauri` (WAF-aware, lebih ringan) |
| Dugaan XSS terrefleksi / DOM | `dalfox` (`--waf-evasion`) + `dom_verify` |
| Butuh URL & parameter historis (endpoint lama/hilang) | `gau` / `waybackurls` -> `qsreplace` -> `ffuf`/`sqlmap` |

## 1. Code Navigation, Static & Variant Analysis
- **CodeQL (`codeql`)**: taint tracking & variant analysis berbasis SARIF (`codeql database create`, `codeql database analyze --format=sarif-latest`).
- **Joern (`joern`, `joern-parse`, `joern-scan`)**: Code Property Graph (CPG) untuk query AST/CFG/Data-Flow lintas fungsi.
- **`ast-grep`**: pencarian struktur AST presisi (`ast-grep --pattern ...`). **PENTING:** selalu panggil `ast-grep`, jangan panggil `sg` karena `/usr/bin/sg` adalah utilitas Linux `newgrp`.
- **`tree-sitter`, `semgrep`, `rg` (ripgrep), `fd`, `jq`, `yq`**: parsing syntax tree, rule scanning cepat, pencarian file/teks, dan olah JSON/YAML.
- **Headless LSP**: `clangd` (C/C++), `gopls` (Go), `rust-analyzer` (Rust), `pyright` (Python), `typescript-language-server` (JS/TS).

## 2. Web, Cloud API, Protobuf & JavaScript
- **HTTP & Proxy**: `mitmdump` / `mitmproxy` (intercept, diff, replay programmatic), `httpx`, `ffuf`, `nuclei`, `subfinder`, `katana`.
- **gRPC & Protobuf**: `grpcurl`, `buf`, `protoc`.
- **JS Unbundling & GraphQL**: `webcrack` (deobfuscate/unbundle Webpack/Vite), `sourcemapper` (ekstrak source map), `clairvoyance` (recovery skema GraphQL saat introspection mati).
- **Python Web/Security Venv (`flagship-py` -> `/opt/flagship-tools/venv-web/bin/python3`)**:
  - Sudah terpasang: `httpx` (HTTP/2), `curl_cffi`, `mitmproxy`, `blackboxprotobuf`, `z3`, `pwntools` (`pwn`), `frida`, `r2pipe`, `capstone`, `tree_sitter`.
  - Contoh: `flagship-py -c "import httpx, curl_cffi, blackboxprotobuf"` atau jalankan skrip PoC dengan shebang/interpreter `flagship-py`.

## 3. Reverse Engineering, Binary, Patch Diffing & Fuzzing
- **Ghidra Headless (`analyzeHeadless`)**: dekompilasi & analisis biner headless (sudah dikonfigurasi dengan JDK 25 & `XDG_CONFIG_HOME`).
- **Binary Patch Diffing (`ghidriff`) & PyGhidra (`flagship-re-py` -> `/opt/flagship-tools/venv-re/bin/python3`)**: bandingkan biner sebelum/sesudah patch (`ghidriff old_bin new_bin`) untuk mencari incomplete fix atau patch bypass.
- **Debugger & Dynamic Analysis**: `pwndbg`, `gdb`, `lldb`, `radare2` (`r2`), `frida` / `frida-trace` / `frida-ps`, `strace`, `ltrace`, `binwalk`.
- **Fuzzing & Solver**: `afl-fuzz` (AFL++), `clang -fsanitize=fuzzer,address,undefined`, `cargo-fuzz` (Rust), `jazzer` (JVM/Java), `z3` (SMT solver).

## 4. Mobile, Electron & Cloud/Container
- **Android / Flutter**: `apkeep`, `apktool`, `jadx`, `blutter`, `adb`, `mobsfscan`, `semgrep`.
- **Electron**: `asar` (`asar extract app.asar out_dir`) untuk membongkar paket Electron sebelum mengaudit `preload` / IPC.
- **Cloud & Container**: `trivy`, `syft`, `kubectl`.

## 5. Injection, Parameter Discovery & URL Intel (web2-injection-sqli-ssti)

Rantai kerja standar untuk permukaan berparameter (filter/sort/search/export/JSON body):

```sh
# 1) inventaris parameter tersembunyi pada endpoint dinamis
arjun -u 'https://target/api/search?q=1' -m GET,POST --stable -oJ /tmp/arjun.json

# 2) URL + parameter historis dari arsip
gau --threads 5 target.example | qsreplace 'FUZZ' | sort -u > /tmp/urls.txt
waybackurls target.example | grep '=' | qsreplace 'FUZZ' >> /tmp/urls.txt

# 3) SQLi: sqlmap untuk kedalaman, ghauri untuk endpoint ber-WAF
sqlmap -u 'https://target/api/item?id=1' --batch --level=3 --risk=2 --technique=BEUST \
       --dbms=mysql --threads=4 --output-dir=/tmp/sqlmap --flush-session
ghauri -u 'https://target/api/item?id=1' --batch --level=3 --confirm --proxy=http://127.0.0.1:8080

# 4) XSS terrefleksi/DOM
dalfox url 'https://target/search?q=1' --waf-evasion --skip-bav --output /tmp/dalfox.txt
```

- **`sqlmap`**: boolean/error/union/stacked/time-based, `--tamper` untuk WAF, `--os-shell`/`--file-read` hanya bila scope mengizinkan pembuktian dampak.
- **`ghauri`**: pengganti ringan sqlmap, default-nya sudah WAF-aware (`--confirm`, `--proxy`, `--headers`), cocok untuk endpoint yang memblokir sqlmap.
- **`arjun`**: penemuan parameter tersembunyi (`-m GET,POST --stable`), hasil JSON dipakai langsung untuk menyusun payload.
- **`qsreplace`**: menempelkan payload ke setiap URL berparameter (`qsreplace 'FUZZ'`), transport massal ke `sqlmap -m` / `ffuf` / `dalfox`.
- **`dalfox`**: XSS refleksi/DOM, `--waf-evasion`, `--blind` (pakai `oob_probe` sebagai `-b`).
- **`gau` / `waybackurls`**: URL historis (OTX/Wayback/CommonCrawl) untuk menemukan parameter lama yang masih hidup.

Wajib ikuti skill `web2-injection-sqli-ssti` untuk gerbang anti-false-positive (kontrol timing 3x, diferensial baseline, bukti OOB) sebelum melaporkan temuan injeksi.

## 6. Aturan Operasional Wajib
1. **Padatkan Output:** Jangan membanjiri konteks dengan output mentah ribuan baris; arahkan hasil besar ke file (`/tmp/...` atau direktori kerja tugas), gunakan `--json` / SARIF, lalu baca slice yang relevan (`rg`, `jq`, `head`).
2. **Eksplorasi vs Pembuktian:** Temuan dari `codeql`, `joern`, `semgrep`, `analyzeHeadless`, `sqlmap`, atau `dalfox` adalah *hipotesis*. Wajib verifikasi deterministik dengan eksekusi nyata (`flagship-py`/`httpx` 2-akun, `playwright`, `ASan`/`afl-fuzz`, `pwndbg`, atau `forge test`) sebelum menyatakan bug valid.
3. **Patuhi Scope:** Semua pemindaian aktif dan replay traffic wajib tetap berada dalam batas target dan aturan scope tugas yang sedang berjalan. Jangan menembak tool injeksi ke host di luar scope (termasuk CDN/pihak ketiga).

## 7. Manajemen Resource & 20-Worker Paralel
- **Tool ringan & menengah bebas paralel penuh (tanpa antrean):** `rg`, `ast-grep`, `httpx`, `ffuf`, `nuclei`, `katana`, `grpcurl`, `buf`, `webcrack`, `sourcemapper`, `clairvoyance`, `mitmdump`, `flagship-py`, `pwndbg`, `frida`, `radare2`, `trivy`, `syft`, `jadx`, `apktool`, `arjun`, `qsreplace`, `gau`, `waybackurls`, `dalfox`, dan LSP.
- **Tool berat / berisik di-antrekan aman:** jalankan lewat wrapper `/opt/flagship-tools/bin/flagship-slot <perintah...>` (bukan nama polos — direktori itu tidak ada di `PATH`). Wrapper membatasi default **2 slot paralel**, `nice -n 5`, cocok untuk `codeql`, `joern`, `joern-parse`, `joern-scan`, `analyzeHeadless`, `ghidriff`, `jazzer`, `sqlmap`, dan `ghauri`. Bila target raksasa butuh kapasitas lebih besar, override via env `FLAGSHIP_MEM_MB`, `FLAGSHIP_THREADS`, `FLAGSHIP_HEAVY_SLOTS`, atau `FLAGSHIP_NO_LOCK=1`.
- **Anti-duplikasi antar worker:** Untuk repo atau binary yang sama, buat **1** database `codeql` / CPG `joern` / project `ghidra` lalu pakai bersama secara read-only — jangan membuat 20 salinan terpisah. Untuk SQLi, pakai `--flush-session` hanya saat ganti target dan hindari `--threads > 4` per endpoint.
- **Fuzzing & Cleanup:** Batasi fuzzing CPU-bound aktif (`afl-fuzz`, `jazzer`, `cargo-fuzz`, `sqlmap --risk=3`) maksimal 1–2 worker bersamaan, dan hapus artifact sementara berukuran besar setelah verifikasi selesai.

## 8. Kamus Wordlist Lokal (SecLists subset, hemat disk)

Lokasi: `/opt/flagship-tools/seclists` — repo git dengan **sparse-checkout tingkat
file**, hanya 20 file yang benar-benar dipakai. Total **6,3 MB** (termasuk `.git`
2,4 MB), bukan ~2,6 GB clone penuh. Commit terpasang: `5f00737` (2026-12-18).

Update (tanpa mengunduh ulang seluruh repo):

```sh
git -C /opt/flagship-tools/seclists pull --ff-only
git -C /opt/flagship-tools/seclists checkout -q
```

| Kebutuhan | Path (relatif ke `/opt/flagship-tools/seclists`) | Baris |
| :--- | :--- | ---: |
| Direktori umum, cepat | `Discovery/Web-Content/common.txt` | 4.751 |
| File/folder umum (rekursif) | `Discovery/Web-Content/raft-small-words.txt` | 43.007 |
| Wordlist sedang (seimbang) | `Discovery/Web-Content/raft-medium-words.txt` | 63.088 |
| Direktori sedang | `Discovery/Web-Content/raft-medium-directories.txt` | 29.999 |
| Direktori lebar | `Discovery/Web-Content/raft-large-directories.txt` | 62.281 |
| Nama file | `Discovery/Web-Content/raft-medium-files.txt` | 17.129 |
| DirBuster 2.3 small | `Discovery/Web-Content/DirBuster-2007_directory-list-2.3-small.txt` | 87.663 |
| Ekstensi (untuk `ffuf -e`) | `Discovery/Web-Content/web-extensions-big.txt` | 66.885 |
| Backup/artefak bocor | `Discovery/Web-Content/quickhits.txt` | 2.571 |
| Nama parameter (Burp) | `Discovery/Web-Content/burp-parameter-names.txt` | 6.453 |
| Endpoint API umum | `Discovery/Web-Content/common-api-endpoints-mazen160.txt` | 174 |
| Endpoint API | `Discovery/Web-Content/api/api-endpoints.txt` | 295 |
| API terlihat di alam liar | `Discovery/Web-Content/api/api-seen-in-wild.txt` | 7.615 |
| Aksi API (CRUD) | `Discovery/Web-Content/api/actions.txt` | 224 |
| Objek API (resource) | `Discovery/Web-Content/api/objects.txt` | 3.133 |
| Subdomain top 5k | `Discovery/DNS/subdomains-top1million-5000.txt` | 5.000 |
| Subdomain top 20k | `Discovery/DNS/subdomains-top1million-20000.txt` | 20.000 |
| Prefix DNS | `Discovery/DNS/deepmagic.com-prefixes-top500.txt` | 500 |
| Nama service | `Discovery/DNS/services-names.txt` | 1.419 |
| TLD | `Discovery/DNS/tlds.txt` | 3.430 |

Contoh pakai:

```sh
SL=/opt/flagship-tools/seclists/Discovery
ffuf -u https://target/FUZZ -w $SL/Web-Content/raft-medium-directories.txt -mc 200,204,301,302,403
ffuf -u https://target/FUZZ -w $SL/Web-Content/api/api-endpoints.txt -mc all -fc 404
ffuf -u https://target/api/FUZZ -w $SL/Web-Content/api/objects.txt -X POST -mr 'error'
ffuf -u https://target/FUZZ -w $SL/Web-Content/common.txt -e .php,.bak,.old,.zip
ffuf -u 'https://target/api?FUZZ=1' -w $SL/Web-Content/burp-parameter-names.txt -fs 0
subfinder -d target.example -w $SL/DNS/subdomains-top1million-20000.txt -silent
```

## 9. Kamus Kiterunner & Tool Round-2

| Tool | CLI | Versi | Catatan |
| :--- | :--- | :--- | :--- |
| Kiterunner | `/usr/local/bin/kr` | 1.0.2 | wordlist `routes-small.kite` (1,8 MB, 1.537 rute) di `/opt/flagship-tools/kiterunner-wordlists/`; `routes-large.kite` (34 MB) opsional |
| interactsh-client | `/usr/local/bin/interactsh-client` | 1.4.1 | OOB DNS/HTTP; pelengkap `oob_probe`/`verify_oob` milik platform |
| gitleaks | `/usr/local/bin/gitleaks` | 8.30.1 | secret scanning repo/direktori; output SARIF/JSON |
| naabu | `/usr/local/bin/naabu` | 2.8.0 | port scan cepat (binary rilis, tanpa libpcap) |
| jwt_tool | `/usr/local/bin/jwt_tool` → `/opt/flagship-tools/jwt_tool/jwt_tool.py` | git HEAD | forge/uji token; audit lokal pakai `jwt_audit` |

```sh
kr scan https://target.example -w /opt/flagship-tools/kiterunner-wordlists/routes-small.kite -x 10 --fail-status-codes 404
# routes-large (34 MB) hanya bila benar-benar perlu; set sekali:
KR_WORDLIST_LARGE=1 bash /root/vps-tools-round2.sh

interactsh-client -v                 # cetak URL OOB lalu tunggu callback
gitleaks detect --no-git -s /path/repo -f json -r /tmp/leaks.json
gitleaks detect --no-git -s /path/bundle.js -v   # scan satu bundle JS
naabu -host target.example -top-ports 1000 -silent
jwt_tool '<token>' -M at -t https://target.example/api/me
```

## 10. Aturan Operasional Kamus & Tool Baru

1. **Jangan clone ulang SecLists**: cukup `git pull` di direktori yang ada. Clone
   penuh memakan >2 GB dan menghabiskan disk VPS (sisa ~46 GB).
2. **Pilih wordlist sekecil yang cukup**: mulai `common.txt` / `raft-medium-*`,
   naik ke `raft-large-*` hanya bila hasil masih kosong.
3. **Kiterunner bukan pengganti ffuf**: `kr` untuk rute API (method + path dari
   kata kerja), `ffuf` untuk file/direktori. Jangan menjalankan keduanya ke target
   yang sama secara bersamaan.
4. **interactsh-client hanya untuk demonstrasi manual**; untuk bukti yang masuk
   laporan, gunakan `oob_probe`/`verify_oob` agar callback tercatat di platform.
5. **gitleaks** boleh dijalankan ke repo/bundle in-scope saja; jangan mengunggah
   hasil temuan berisi secret mentah ke luar.
6. **naabu** hanya ke host in-scope, dan jangan memakai `-top-ports full` pada
   target produksi tanpa izin.
7. **Stdin & update-check dua tool PD**: `naabu` dan `interactsh-client` di
   `/usr/local/bin` adalah **wrapper** yang menambahkan `-duc` (update check
   menggantung di host ini) dan, untuk `naabu`, `-no-stdin` (stdin non-TTY dari
   agent/ssh tidak pernah EOF sehingga scan menggantung). Untuk mode pipe
   (`cat hosts.txt | naabu ...`) panggil binary asli
   `/opt/flagship-tools/bin/real/naabu -duc`.

## 10. Pelengkap Recon & Secret Verification (`dnsx`, `tlsx`, `trufflehog`, `/usr/share/seclists`)
- **`dnsx`** (`/usr/local/bin/dnsx`): validasi DNS/CNAME/wildcard massal (`echo hosts | dnsx -cname -a -resp -silent`).
- **`tlsx`** (`/usr/local/bin/tlsx`): ekstraksi SAN/CN/cert massal (`echo hosts | tlsx -san -cn -silent`).
- **`trufflehog`** (`/usr/local/bin/trufflehog`): pemindaian & verifikasi secret hidup di repo/direktori/JS (`trufflehog filesystem <dir> --only-verified` atau `--results=verified,unknown`).
- **Symlink SecLists:** `/usr/share/seclists` dan `/usr/share/wordlists/seclists` mengarah ke `/opt/flagship-tools/seclists`.
