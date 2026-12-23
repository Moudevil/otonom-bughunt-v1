---
name: protocol-static-supply-chain
description: Triage Semgrep/CodeQL/SARIF, audit supply-chain (dependensi, build, CI/CD, GitHub Actions), dan deteksi insecure fail-open defaults.
---

# Static Analysis Triage, Supply-Chain & Insecure Defaults

## Tujuan & Batas Cakupan
- Pelengkap audit manual untuk area **konfigurasi produksi, pipeline build/CI/CD, dependensi, dan triage hasil scanner statis**.

## Checklist Wajib
1. **Static Analysis Triage**: konfirmasi setiap temuan Semgrep/CodeQL/Slither secara manual — pastikan *taint path* dari sumber eksternal ke *sink* benar-benar dapat dicapai.
2. **Supply-Chain & CI/CD**: cek GitHub Actions (`pull_request_target` + checkout untrusted code, unpinned third-party actions, kebocoran `GITHUB_TOKEN`/secrets), *lockfile* hilang, atau skrip build berbahaya.
3. **Insecure Fail-Open Defaults**: cek apakah kegagalan verifikasi/auth/TLS/signature/rate-limit jatuh ke kondisi *allow* (*fail-open*), secret hardcoded, atau izin produksi terlalu longgar.
