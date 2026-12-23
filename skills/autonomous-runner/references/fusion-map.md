# Fusion map — siapa mengerjakan apa (anti-duplikat)

Repo ini menggabungkan tiga sumber jadi satu sistem tanpa duplikasi. Satu peran =
satu pemilik kanonik. Yang lain jadi *pengetahuan/referensi*, bukan jalur
eksekusi kedua.

| Peran | Pemilik KANONIK | Sumber knowledge/referensi (bukan jalur kedua) |
|---|---|---|
| Autonomi (never-stop, launch cron/goal, approvals) | **autonomous-runner** (skill ini) | — |
| Orkestrasi (plan, delegate_task, breadth+depth) | **bb-orchestrator** (Bijibyte) | `superelit-v3/MASTER-WORKFLOW.md` (fase VHS) untuk mode deep-audit |
| State engine (satu sumber kebenaran) | **bb_state.py** (`~/.hermes/bb-tools/`) | engagement VHS SuperElit hanya untuk deep-audit; temuan final tetap ke bb_state |
| Eksekusi 1 intent | **bb-worker** (Bijibyte) | muat skill domain + bibles/batteries `superelit-v3` sesuai kelas target |
| Teknik per-domain | **skill `web2-*`/`web3-*`/`protocol-*`/`mobile-*`/`crypto-*`/`flagship-toolchain`** (Bijibyte) | `superelit-v3/references/bibles` + `batteries` + `toolchain` (kedalaman) |
| Validasi/verifikasi | **bb-verifier** (Bijibyte) | `references/validation-methodology.md` (Ray) + `superelit-v3/.../p4-validation.md` + `evidence-standard.md` |
| Laporan | **bb-reporter** (Bijibyte) | `references/reporting-methodology.md` (Ray) + `superelit-v3/.../p6-report-retest.md` + `reporting-templates.md` |
| Deep-audit code/web3/fintech | **superelit-v3** (pipeline VHS P0–P6) | — |

## Yang dihapus (duplikat) saat merge
- `autonomous-operator` (orchestrator buatan sesi awal) → digantikan
  `bb-orchestrator`; nilai otonominya pindah ke **autonomous-runner**.
- `bb.py` (state engine JSONL buatan awal) → digantikan **bb_state.py** (SQLite
  knowledge-graph, lebih matang).
- `finding-validation` / `finding-audit` (skill) → kontennya (metodologi Ray)
  dipertahankan sebagai referensi di `autonomous-runner/references/`, peran
  operasionalnya dipegang `bb-verifier`/`bb-reporter`.

## Kapan memuat SuperElit
- **Blackbox web2/web3 hunting:** worker memuat bibles/batteries `superelit-v3`
  sebagai instinct tambahan — tetap lewat gerbang bukti (verifier/P4).
- **Target berupa source code / smart contract / fintech matang:** pakai
  pipeline VHS P0–P6 penuh (`superelit-v3/MASTER-WORKFLOW.md`), lalu daftarkan
  temuan ke `bb_state.py`.
- **Severity/taxonomy:** `superelit-v3/references-vhs/taxonomy-rating.md` +
  `bountyforge-cvss.md` boleh dipakai verifier/reporter sebagai baseline.

## Menambah skill baru nanti (tanpa bikin duplikat)
1. Teknik baru per-domain → taruh di `skills/<nama>/` (konvensi flat Bijibyte),
   lalu sebut namanya ke worker (via orchestrator) saat kelas target cocok.
2. Kalau skill baru tumpang-tindih peran kanonik di tabel atas (orchestrator/
   state/verifier/reporter), **jangan tambah sebagai jalur kedua** — jadikan
   referensi, atau ganti yang lama secara sadar.
3. Pengetahuan murni (bible/checklist) → masuk `skills/superelit-v3/references/`
   atau sebagai `references/` di skill domain terkait, bukan skill orchestrator
   baru.
