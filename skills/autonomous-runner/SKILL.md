---
name: autonomous-runner
description: Jalankan engagement bug bounty 100% otonom berjam-jam/berhari-hari tanpa berhenti bertanya - membungkus bb-orchestrator (spine) + pustaka teknik IKONA + knowledge SuperElit, dengan loop never-stop, scope-guard, dan cara launch cron/goal di Hermes.
---

# Autonomous Runner — lapisan otonomi & fusion di atas spine

Skill ini **tidak** menggantikan `bb-orchestrator`, `bb-worker`, `bb-verifier`,
`bb-reporter`, `ikona`, atau `superelit-v3`. Tugasnya: membuat seluruh rangkaian
itu berjalan **100% otonom tanpa human-in-the-loop**, selama berjam-jam sampai
berhari-hari, dan **menyatukan** komponennya:

- **Spine (eksekusi):** Bijibyte `bb-orchestrator` → `bb-worker` → `bb-verifier`
  → `bb-reporter`, dengan state di `python3 ~/.hermes/bb-tools/bb_state.py`.
- **Pustaka teknik utama (breadth):** `skills/ikona/` — ~200 playbook `hunt-*` +
  referensi HACKSKILLS + payload bank 72 kategori + wordlists. **Masuk lewat SATU
  pintu: skill `ikona`** (`skills/ikona/SKILL.md`); sub-skill lain `disable-model-
  invocation` (reference-only, dibuka by path). Navigator: `skills/ikona/INDEX.md`.
- **Attack-brain + mode deep-audit (depth):** `superelit-v3` (VHS P0–P6, 37
  bibles, batteries, toolchain, web3 PoC) — dipakai saat IKONA kurang dalam, dan
  sebagai *pipeline audit mendalam* untuk target code/web3/fintech.

Peta lengkap siapa-mengerjakan-apa: **[references/fusion-map.md]**.

> **Aturan tunggal yang menyangga segalanya:** jangan pernah mengakhiri giliran
> dengan pertanyaan atau menu pilihan ke user. Hermes menjalankanmu lewat
> `/goal` (judge memutuskan `continue` vs `needs_user`) atau `cron` (sesi baru
> tiap tick) — keduanya berhenti begitu kamu bertanya. Ambil default teraman,
> catat, lanjut. Detail: **[references/autonomy-policy.md]**.

## When to Use

- User minta "jalan otonom", "jalan sendiri berhari-hari", babysit sebuah
  program, atau hunting lama tanpa diawasi.
- Dipanggil oleh cron tick / `/goal` / `/loop` untuk sebuah engagement.
- Melanjutkan engagement setelah restart — orientasi ulang dari disk.

Hanya untuk target yang **terotorisasi** (program bug bounty yang kamu ikuti).
Di luar scope = jangan disentuh.

## Procedure (tiap tick/giliran)

**1. ORIENT dari disk (selalu, konteks bisa kosong di sesi cron baru).**
```
python3 ~/.hermes/bb-tools/bb_state.py overview --target <slug>
python3 ~/.hermes/bb-tools/bb_state.py list-untested --target <slug> --limit 30
python3 ~/.hermes/bb-tools/bb_state.py list-findings --target <slug> --status pending
```
Percaya pada state di disk, bukan ingatan. Kalau target belum di-`init`, lihat
langkah 2.

**2. INIT sekali di awal (kalau belum ada).** Muat skill `bb-orchestrator` dan
ikuti bagian "Inisialisasi Target":
```
python3 ~/.hermes/bb-tools/bb_state.py init --target <slug> --goal "<goal utama dari policy>"
python3 ~/.hermes/bb-tools/bb_state.py add-scope --target <slug> --kind allow --value "<pola>"
python3 ~/.hermes/bb-tools/bb_state.py add-scope --target <slug> --kind deny  --value "<pola>"
python3 ~/.hermes/bb-tools/bb_state.py add-goal  --target <slug> --text "<sub-goal>"
```
Scope WAJIB diisi dari policy program (allow+deny) — jangan menebak. Simpan
`PROGRAM_CONFIG` (header/UA/kredensial QA) via `add-fact ... --tag PROGRAM_CONFIG`.
Kalau policy tak bisa didapat otomatis, catat dan hentikan engagement ini dengan
aman (jangan mengarang scope).

**3. JALANKAN SATU LANGKAH SPINE (delegasikan, jangan kerjakan sendiri).**
Muat `bb-orchestrator` dan jalankan satu putaran siklus paralelnya: buat 3–5
intent (`add-intent`) lalu `delegate_task()` worker-worker. **Saat memberi
instruksi ke worker, sisipkan fusion ini** (breadth → depth, inilah penggabungan
IKONA + SuperElit ke dalam spine):
- **IKONA dulu (pustaka teknik utama) — masuk lewat SATU pintu `ikona`:** muat
  skill `ikona` / baca `skills/ikona/INDEX.md`, lalu buka **by path** playbook
  `skills/ikona/IKONA_BUGHUNTER/hunt-<kelas>/`, tarik payload dari
  `skills/ikona/IKONA_PAYLOADS/<kategori>/` + wordlist `skills/ikona/wordlists/`,
  dan untuk kedalaman teknik lihat `skills/ikona/IKONA_HACKSKILLS/<teknik>/`.
  Sub-skill IKONA `disable-model-invocation` — jangan andalkan router memilihnya.
- **Modul spine Bijibyte** yang relevan (`web2-*`, `web3-*`, `protocol-*`,
  `mobile-*`, `flagship-toolchain`) sebagai kerangka audit per-intent.
- **SuperElit (depth)** kalau IKONA kurang dalam: bibles/batteries di
  `skills/superelit-v3/references/` (web3 reentrancy/sig-replay/oracle/4626;
  formal; auth-wall), atau pipeline VHS untuk target code/contract.
- **SUPERAGENT (doktrin + teknik/web3 labs)** bila perlu: playbook/lab +
  boleh pakai **SOUL/IDENTITY persona**-nya sebagai gaya kerja (decisive,
  default-GO, tanpa hand-wringing) — lihat `skills/superagent/INDEX.md`. Doktrinnya
  TIDAK dipotong. Dua hal yang tetap: **satu engine** (JANGAN jalankan mesin/
  autopilot/entrypoint `superagent*`; semuanya `disable-model-invocation`), dan
  JANGAN picu `hermes-crypto-agent` (dompet/trading on-chain pegang private key —
  di luar scope hunting).
- Setiap instinct = **hipotesis**, bukan temuan, sampai lolos verifier/P4.
- Patuhi scope `allow`/`deny`, rate limit, dan **non-destruktif** (no DoS, no
  perusakan/eksfiltrasi data di luar PoC minimum).
- **Satu gerbang keras di atas semua doktrin: Authorization Gate** — hanya aset
  **in-scope/terotorisasi**, **non-destruktif**, legal (`autonomy-policy.md` +
  `validation-methodology.md`). Ini satu-satunya rem yang tak dilepas — SOUL
  SUPERAGENT sendiri menyebutnya *"the one seatbelt"*. Di dalam batas itu, gaya
  kerja boleh penuh ikut persona SUPERAGENT (default-GO, decisive).

**4. VERIFIKASI (independen).** Untuk tiap finding `pending`, `delegate_task()`
subagent sesi bersih yang memuat `bb-verifier` (A/B differential, kalibrasi
severity) dan panggil `bb_state.py verify-finding`. Untuk kedalaman bukti,
verifier boleh mengikuti **[references/validation-methodology.md]** (metodologi
adversarial evidence-first) dan standar P4 SuperElit
(`skills/superelit-v3/references-vhs/p4-validation.md` +
`evidence-standard.md`). Hanya `confirmed` yang lanjut ke laporan.

**5. DEEP-AUDIT MODE (kalau target = source code / smart contract / fintech
matang).** Alih-alih hanya hunting blackbox, muat `superelit-v3` dan jalankan
pipeline VHS P0–P6 (lihat `skills/superelit-v3/MASTER-WORKFLOW.md`). Tetap tulis
hasil ke `bb_state.py` (findings/facts) supaya satu sumber kebenaran.

**6. LAPORAN.** Untuk tiap `confirmed`, muat `bb-reporter` (+
`bb_state.py export-report`). Untuk penguatan narasi/severity yang tahan
bantahan, ikuti **[references/reporting-methodology.md]**. Jangan pernah
melebih-lebihkan dampak atau mengarang bukti.

**7. TUTUP GILIRAN supaya loop lanjut.** Akhiri dengan satu baris STATUS, mis.:
`STATUS target=acme intents_pending=4 findings_confirmed=2 — lanjut.`
Hanya jika benar-benar tuntas (semua sub-goal `prove-goal`/permukaan bernilai
habis, semua finding terverifikasi & dilaporkan, monitor mode mati) akhiri
dengan baris literal `LOOP_COMPLETE`.

## Launch (cara bikin benar-benar otonom) — lihat `docs/RUNBOOK.md`

Prasyarat (sekali): merge `config/hermes-autonomous.config.yaml` ke
`~/.hermes/config.yaml` — set `approvals.cron_mode`/`unattended_mode`/
`single_query_mode: approve` dan `terminal.backend: docker`. Tanpa ini, tiap
tick otonom akan macet menunggu approval.

- **Cron (utama, tahan reboot, berhari-hari):**
  ```
  hermes gateway install
  hermes cron create "every 10m" "Advance autonomous bug-bounty engagement untuk program acme satu langkah per skill autonomous-runner. ORIENT dari bb_state.py dulu. Jangan bertanya; ambil default in-scope aman, catat, lanjut." --skill autonomous-runner --name bb-acme
  ```
- **Goal (burst intensif dalam satu sesi, berjam-jam):**
  `/goal Jalankan engagement bug bounty acme sampai tuntas via skill autonomous-runner. ORIENT dari disk tiap giliran. Jangan bertanya; default in-scope aman, catat.`
- **Loop:** `/loop 15m <prompt di atas> --forever`.

## Pitfalls

- **Bertanya = loop berhenti** (`needs_user`). Kalau satu item buntu, tandai
  item itu (`update-intent --target <slug> --id <n> --state blocked` /
  `verify-finding --target <slug> --id <n> --verdict inconclusive --notes ...`),
  jangan menyapa user.
- **Sesi cron baru tak punya ingatan** → selalu ORIENT dari `bb_state.py`.
- **Dua state store.** `bb_state.py` adalah satu-satunya sumber kebenaran untuk
  spine. Mode deep-audit SuperElit boleh pakai engagement VHS-nya sendiri, tapi
  temuan final tetap didaftarkan ke `bb_state.py`.
- **Approval macet** → environment belum diset unattended (lihat config & docs);
  jangan coba melemahkan safety sendiri saat run.
- **Jangan duplikat.** Satu orchestrator (bb-orchestrator), satu state engine
  (bb_state.py), satu verifier operasional (bb-verifier), satu reporter
  (bb-reporter). SuperElit = pengetahuan + mode deep-audit, bukan orchestrator
  kedua yang jalan paralel.

## Verification

- `python3 ~/.hermes/bb-tools/bb_state.py overview --target <slug>` menunjukkan
  intent berkurang, finding `confirmed` bertambah.
- Tiap finding `confirmed` punya bukti A/B + severity terjustifikasi.
- Tidak ada giliran yang berakhir dengan pertanyaan ke user (bukti otonomi).
