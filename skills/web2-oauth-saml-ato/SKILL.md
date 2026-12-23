---
name: web2-oauth-saml-ato
description: Audit alur autentikasi lanjutan (OAuth/OIDC state/PKCE/redirect_uri/account-linking, SAML, reset password, invite, MFA, dan lifecycle sesi) antar akun QA.
---

# Audit OAuth, SAML & Lifecycle Autentikasi

Gunakan panduan ini untuk memverifikasi integritas alur login federasi, penautan akun, pemulihan kata sandi, dan MFA menggunakan dua akun uji terpisah (`qa_user_a` dan `qa_user_b` dari `email QA / mailbox MCP pengguna`). Tidak tumpang tindih dengan `web2-auth-access-control` (BOLA/BFLA resource).

## Langkah Pemeriksaan
1. **OAuth 2.0 / OIDC**:
   - Periksa parameter `state` (wajib ada, acak, terikat sesi) dan `PKCE` (`code_challenge` diverifikasi di server) memakai `HTTP client (curl/httpx)` (`follow_redirects: false`).
   - Uji validasi `redirect_uri` (perbedaan path, subdomain, atau host) — hanya laporkan jika terbukti token/authorization code benar-benar bocor ke tujuan tidak sah.
   - Uji *account linking*: apakah login OAuth dengan email yang sama menimpa atau menautkan akun lokal tanpa verifikasi kepemilikan email sebelumnya.
2. **SAML & SSO Enterprise**:
   - Periksa apakah assertion SAML memvalidasi tanda tangan XML dengan ketat, `Audience`/`Recipient`, masa berlaku (`NotBefore`/`NotOnOrAfter`), dan pengikatan tenant/organisasi (mencegah login lintas-tenant).
3. **Reset Password, Invite & MFA Lifecycle**:
   - Periksa apakah token reset/invite bersifat sekali pakai, kadaluwarsa saat dipakai, dan tidak terikat ke email/host yang salah (`mailbox QA` untuk memantau alur email QA).
   - Verifikasi apakah sesi lama/refresh token tetap valid setelah ganti password atau pencabutan MFA, serta apakah langkah MFA dapat dilewati dengan memanggil endpoint tujuan secara langsung.
4. **Syarat Konfirmasi (Anti-FP)**:
   - Wajib terbukti pengambilalihan/akses sesi akun QA kedua (`qa_user_b`) oleh `qa_user_a` secara deterministik, bukan sekadar *open redirect* tanpa token atau *user enumeration*.
