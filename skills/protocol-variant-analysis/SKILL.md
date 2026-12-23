---
name: protocol-variant-analysis
description: Pencarian bug kembaran (sibling/variant bugs) di seluruh repositori segera setelah satu pola kerentanan nyata terkonfirmasi.
---

# Variant & Sibling Bug Analysis

## Tujuan & Batas Cakupan
- Dipicu **setelah 1 bug nyata terkonfirmasi** untuk menemukan seluruh kembarannya di kontrak/modul/endpoint lain sebelum laporan ditutup.

## Langkah Kerja
1. **Abstraksi Pola Akar Masalah**: rumuskan pola spesifik bug yang baru ditemukan (mis. missing check, salah urutan pembulatan, sink berbahaya, validasi input lemah).
2. **Pindai Seluruh Repo**: cari seluruh pemanggil, fungsi serupa, cabang logika paralel, atau kontrak turunan yang memiliki pola identik.
3. **Uji Setiap Kandidat**: verifikasi mana yang benar-benar *reachable* dan *exploitable* dalam produksi; jangan gabungkan kandidat spekulatif tanpa bukti.
4. **Laporkan Terstruktur**: catat seluruh lokasi terdampak agar perbaikan menutup akar masalah secara menyeluruh.
