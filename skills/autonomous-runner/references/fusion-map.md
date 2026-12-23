# Fusion map — siapa mengerjakan apa (anti-duplikat)

Repo ini menggabungkan empat sumber jadi satu sistem tanpa duplikasi. Satu peran =
satu pemilik kanonik. Sisanya = *pengetahuan/referensi berbeda altitude*, bukan
jalur eksekusi kedua.

**Prinsip altitude (kenapa 1 topik boleh muncul di beberapa tempat tanpa jadi
duplikat):** satu kelas (mis. SQLi) sah muncul di beberapa lapisan karena tiap
lapisan beda pekerjaan — orkestrasi vs modul-audit-worker vs playbook-hunting vs
referensi-teknik vs payload vs deep-audit. Muat **altitude terendah yang menjawab
pertanyaan**. Yang TIDAK boleh: dua skill di altitude yang sama untuk topik yang
sama.

| Peran | Pemilik KANONIK | Sumber knowledge/referensi (bukan jalur kedua) |
|---|---|---|
| Autonomi (never-stop, launch cron/goal, approvals) | **autonomous-runner** (skill ini) | — |
| **Discovery/intake program** (cari VDP/bounty self-host fresh → tanya user) | **program-discovery** (`scripts/discovery.py`, katalog `~/.hermes/bb-discovery/`) | satu-satunya skill yang **berhenti nanya**; onboard ke `bb_state.py` hanya saat user pilih; TIDAK auto-hunt |
| Orkestrasi (plan, delegate_task, breadth+depth) | **bb-orchestrator** (Bijibyte) | `superelit-v3/MASTER-WORKFLOW.md` (fase VHS) untuk mode deep-audit |
| State engine (satu sumber kebenaran) | **bb_state.py** (`~/.hermes/bb-tools/`) | engagement VHS SuperElit hanya untuk deep-audit; temuan final tetap ke bb_state |
| Eksekusi 1 intent | **bb-worker** (Bijibyte) | muat playbook IKONA + bibles `superelit-v3` sesuai kelas target |
| Modul audit per-domain (spine) | **skill `web2-*`/`web3-*`/`protocol-*`/`mobile-*`/`crypto-*`/`flagship-toolchain`** (Bijibyte) | tipis, terikat spine; detail teknik diambil dari IKONA/SuperElit |
| **Pustaka teknik (breadth) + payload** | **`skills/ikona/`** — **satu pintu: skill `ikona`** (`SKILL.md`), sisanya reference-only | ~200 sub-skill (`hunt-*`, HACKSKILLS, pack) ditandai `disable-model-invocation`; dibuka by path via `skills/ikona/INDEX.md` |
| Deep-audit / web3 / formal (depth) | **superelit-v3** (pipeline VHS P0–P6 + 37 bibles) | dipakai saat IKONA tak cukup dalam (code/contract/formal) |
| Doktrin + teknik + web3 Foundry labs (SUPERAGENT) | **`skills/superagent/`** (V10 + engine + v7 corpus) | library on-demand; lihat `skills/superagent/INDEX.md`. **SOUL/persona dipakai sebagai gaya kerja** (default-GO, decisive) — tidak dipotong. Tetap: **satu engine** (autopilot/entrypoint `disable-model-invocation`, tak dijalankan) + **Authorization Gate** (in-scope/non-destruktif/legal) sebagai satu-satunya rem; `hermes-crypto-agent` OFF (dompet/trading on-chain, di luar scope) |
| Tooling tambahan (recon/auth) | **`tools/`** (mis. `tools/turnstile/` — solver Cloudflare Turnstile) | dipanggil saat butuh; in-scope & non-destruktif |
| Validasi/verifikasi | **bb-verifier** (Bijibyte) | `references/validation-methodology.md` (Ray) + `superelit-v3/.../p4-validation.md` + `IKONA_BUGHUNTER/triage-validation`+`evidence-hygiene` |
| Laporan | **bb-reporter** (Bijibyte) | `references/reporting-methodology.md` (Ray) + `superelit-v3/.../p6-report-retest.md` + `IKONA_BUGHUNTER/report-writing`+`bugcrowd-reporting` |

## Yang dihapus (duplikat) saat merge
- `autonomous-operator` (orchestrator buatan sesi awal) → digantikan
  `bb-orchestrator`; nilai otonominya pindah ke **autonomous-runner**.
- `bb.py` (state engine JSONL buatan awal) → digantikan **bb_state.py** (SQLite
  knowledge-graph, lebih matang).
- `finding-validation` / `finding-audit` (skill) → kontennya (metodologi Ray)
  dipertahankan sebagai referensi di `autonomous-runner/references/`, peran
  operasionalnya dipegang `bb-verifier`/`bb-reporter`.

## Urutan muat pengetahuan saat berburu (breadth → depth)
1. **IKONA dulu (breadth):** buka `IKONA_BUGHUNTER/hunt-<kelas>/` (playbook) +
   tarik payload dari `IKONA_PAYLOADS/<kategori>/`; untuk kedalaman teknik lihat
   `IKONA_HACKSKILLS/<teknik>/`. Navigator: `skills/ikona/INDEX.md`.
2. **SuperElit (depth):** kalau target source code / smart contract / fintech
   matang, atau butuh formal/bukti mendalam → `superelit-v3` (VHS P0–P6 +
   bibles), lalu daftarkan temuan ke `bb_state.py`.
3. **Severity/taxonomy:** `superelit-v3/references-vhs/taxonomy-rating.md` +
   `bountyforge-cvss.md` sebagai baseline verifier/reporter.

Semua hipotesis apa pun sumbernya tetap lewat gerbang bukti (`bb-verifier`/P4).

## Menambah skill baru nanti (tanpa bikin duplikat)
1. **Teknik/playbook/referensi baru → masuk `skills/ikona/`** (pustaka breadth),
   di sub-folder yang sesuai; worker memuatnya on-demand. Jangan bikin skill
   flat baru untuk topik yang sudah ada playbook-nya di IKONA.
2. Skill yang tumpang-tindih peran kanonik (orkestrasi/state/verifier/reporter)
   → **jangan tambah sebagai jalur kedua**; jadikan referensi atau ganti yang
   lama secara sadar.
3. Pengetahuan depth web3/audit/formal → `skills/superelit-v3/references/`.
4. Payload/wordlist → `skills/ikona/IKONA_PAYLOADS/` atau `skills/ikona/wordlists/`.

## Yang di-dedup
- IKONA diimpor **utuh** di `skills/ikona/` (IKONA jadi pustaka teknik utama).
  Skill-skillnya **berlapis, bukan duplikat** (mis. `business-logic-vuln` =
  router ke playbook 32KB `business-logic-vulnerabilities`; `prototype-pollution`
  = basics, `-advanced` = companion). Tidak ada yang dibuang.
- IKONA vs Bijibyte vs SuperElit **beda altitude** (tabel atas), jadi bukan
  duplikat file; yang kanonik untuk *breadth* = IKONA, untuk *depth* = SuperElit,
  untuk *modul spine* = skill domain Bijibyte.
- `IKONA_GENERATED` (.py turunan) & `IKONA_STRIX` (format framework lain)
  disimpan sebagai aset/referensi (bukan skill Hermes yang ter-index).
- **SUPERAGENT**: V10 (standalone pack terbaru) = inti kanonik di
  `skills/superagent/v10/`; dari SHARE diambil HANYA yang unik (`engine/`,
  `v7/` corpus, `toolkit/`) — delta `superagent-v10` di SHARE dilewati (tak
  dobel). Vendored `forge-std` (dicopy 4x) dibuang (reinstall via `forge
  install`). **Satu engine saja**: mesin/autopilot/scope-gate/report-builder
  SUPERAGENT TIDAK dijalankan paralel; yang operasional tetap
  autonomous-runner + bb-orchestrator + bb_state.py + bb-verifier + bb-reporter.
  Skill & playbook SUPERAGENT dipakai sebagai pengetahuan on-demand.
