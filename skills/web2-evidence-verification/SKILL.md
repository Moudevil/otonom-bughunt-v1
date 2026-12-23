---
name: web2-evidence-verification
description: Standar klasifikasi tingkat bukti L1-L4 menggunakan verifikasi diferensial independen A/B serta penyimpanan dan pemutaran ulang uji regresi persisten via skrip uji regresi.
---

# Klasifikasi Bukti L1-L4 & Uji Regresi Persisten

Gunakan panduan ini untuk menstandarkan tingkat bukti hasil verifikasi API dan menjaga pengujian regresi yang dapat diulang secara otomatis.

## Klasifikasi Tingkat Bukti (L1-L4)
- **L1 (Baseline / Observasi Awal)**: Hasil observasi konfigurasi, latensi, atau pemeriksaan negatif tanpa temuan langsung (misalnya `header_baseline` `PASS`/`WARN`, `timing_baseline`, atau `reflection_check` `PASS`).
- **L2 (Anomali Terukur / Verifikasi Parsial)**: Indikasi anomali yang terdeteksi secara deterministik namun belum membuktikan akses lintas batas atau perubahan state (misalnya nonce `biji-verified:<hex>` direfleksikan apa adanya pada `reflection_check` `WARN`, hilangnya 4 atau lebih header keamanan dasar pada `header_baseline` `FAIL`, atau perbedaan respons `access_control_diff` `WARN` yang memerlukan tinjauan lanjut).
- **L3 (Terverifikasi Deterministik)**: Bukti langsung yang dapat direproduksi otomatis oleh tool (misalnya `access_control_diff` menghasilkan `FAIL` dengan `evidence_level: "L3"` karena sesi tidak berwenang menerima HTTP 200 dengan body atau `shared_sensitive_keys` identik terhadap `baseline_session`).
- **L4 (Terverifikasi End-to-End & Regresi Terkunci)**: Temuan `L3` yang dampaknya telah dikonfirmasi menyeluruh dan dilengkapi definisi uji regresi persisten lewat `skrip uji regresi` sehingga dapat diverifikasi ulang secara otomatis setelah perbaikan.

## Langkah Verifikasi & Regresi
1. **Jalankan Verifikasi Deterministik**:
   - Panggil `verifikasi diferensial independen A/B` dengan mode yang sesuai (`access_control_diff`, `reflection_check`, `header_baseline`, atau `timing_baseline`).
   - Catat `verdict`, `evidence_level`, `marker`, `summary`, dan `details`.
2. **Tentukan Kelayakan Pelaporan**:
   - Laporkan temuan ke tahap penutupan (`report_finding`) jika bukti minimal mencapai `L3` (atau `L2` bila secara eksplisit diklasifikasikan sebagai temuan hardening konfigurasi).
3. **Simpan Spesifikasi Uji Regresi**:
   - Untuk temuan terverifikasi, panggil `skrip uji regresi` dengan `action: "save"`, `id` unik (alfanumerik/`-`/`_`), `url`, `method`, `session`, serta minimal satu assertion: `expected_marker`, `baseline_session`, atau `expected_status`.
   - Untuk metode tulis (`POST`/`PUT`/`PATCH`/`DELETE`), set `allow_write: true` hanya bila aman dan disetujui secara eksplisit.
4. **Verifikasi Daftar & Putar Ulang Regresi**:
   - Gunakan `skrip uji regresi` (`action: "list"`) untuk memeriksa daftar spec tersimpan, lalu jalankan `action: "run"` dengan `id` terkait saat pengujian ulang.
   - Periksa `verdict` (`PASS`, `FAIL`, `INCONCLUSIVE`), `assertion`, `status_code`, dan `detail` untuk memastikan perbaikan benar-benar menutup temuan.
