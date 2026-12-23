# 🌐 WEBAPP HOST CONFUSION · UNRESTRICTED FILE UPLOAD BATTERY
# HC-0..HC-12 — 2 under-covered classes (Host Confusion, File Upload → often RCE)
# Closes benchmark GAP: Host Confusion, Unrestricted File Upload

---

## WHY THIS FILE
Both classes are high-payout and commonly auto-missed (no single obvious request). On Security-Pass QC, missing = fined.

---

# PART 1 — HOST CONFUSION / HOST-HEADER ATTACK (HC-0..HC-5)

## HC-0 — THE CONCEPT
App trusts client-supplied Host/X-Forwarded-* header to build URLs (redirects, password-reset links, cache keys, SSRF targets). Attacker sets a hostile Host → app routes victim data/mail to attacker.

## HC-1 — HUNT
- [ ] **Password-reset link poisoning** — request reset with `Host: evil.com` → reset link `https://evil.com/reset?token=...` → attacker intercepts token → ATO.
- [ ] **Redirect/Open-redirect** — app builds redirect from Host → `https://evil.com` after login/checkout.
- [ ] **Absolute URL injection** — app uses Host in absolute URLs (cache poisoning) → cache serves attacker content (see Web Cache Poisoning).
- [ ] **SSRF via Host** — app fetches URL derived from Host header → internal fetch to attacker-controlled (metadata).
- [ ] **Route/`X-Forwarded-Host` prio** — app uses `X-Forwarded-Host`/`X-Forwarded-Proto` over Host → attacker sets proxy headers.
- [ ] **Duplicate Host** — two Host headers → proxy vs app resolve differently (SMUGGLING-adjacent).
- [ ] **Host whitelist bypass** — `evil.com` vs `victim.com.evil.com`, `victim.com@evil.com`, trailing dot `victim.com.`, newline injection `Host: victim.com\nX-Evil: 1`.

## HC-2 — THE MONEY FLOW
- Reset-link poisoning → steal reset token → ATO (victim).
- Host-influenced SSRF → metadata/169.254 → cloud creds → PII/DB dump.
- Cache poisoning via Host → malicious JS served to all users → stored XSS → ATO.

## HC-3 — VERIFY
- PoC: `Host: evil.com` on password reset → reset mail/URL points to evil domain (log the URL).
- PoC: `X-Forwarded-Host: evil.com` → served redirect/cache key uses evil.

## HC-4 — QUICK CHECKLIST
```
[ ] Host header used in URL building (reset/redirect/cache/SSRF)?
[ ] X-Forwarded-Host/Proto honored over Host?
[ ] Host whitelist bypass variants tried?
[ ] Duplicate/newline-injected Host?
[ ] Reset-link poisoning → ATO chain?
[ ] Host→SSRF→metadata creds?
```

---

# PART 2 — UNRESTRICTED / MALICIOUS FILE UPLOAD (HC-5..HC-12)

## HC-5 — THE CONCEPT
App accepts user file uploads; validation is weak → attacker uploads webshell/executable/abusive file → RCE, XSS, SSRF, storage abuse.

## HC-6 — HUNT (validation bypass)
- [ ] **Extension bypass** — `.php`, `.php5`, `.phtml`, `.pht`, `.asp`, `.aspx`, `.jsp`, `.jspx`, double-ext `.jpg.php`, `.php.jpg`, case `.pHp`, null-byte `.php%00.jpg`, trailing-space/dot `.php  `, `.php.`.
- [ ] **Content-type spoof** — set `Content-Type: image/png` on PHP body; app checks MIME not content.
- [ ] **Magic-byte trick** — prefix `GIF89a` / `%PDF` to pass signature check, payload after → polyglot.
- [ ] **Server misconfig** — upload dir has `+ExecCGI`/php handler; `.htaccess` / `web.config` upload to enable execution; symlink.
- [ ] **Filename traversal** — `../../shell.php` in filename → write outside upload dir.
- [ ] **SVG/XML upload** → stored XSS (SVG script) or XXE.
- [ ] **Image upload → SSRF** — image-processing endpoint fetches URL (SVG/parsing) → SSRF.
- [ ] **ZIP/rar upload** → zip-slip (path traversal on extract), zip-bomb (resource exhaustion).
- [ ] **Unrestricted size/type** → storage exhaustion / malware distribution.

## HC-7 — THE RCE PATH (most valuable)
1. Upload PHP with extension bypass or `.htaccess` → webshell → RCE.
2. Upload polyglot (valid image header + PHP payload) → server runs as PHP.
3. Upload `web.config`/`.htaccess` to enable script execution in upload dir → then shell.
4. If app executes uploaded file (avatar as PHP) → direct RCE.

**PoC:** upload `shell.php` disguised → access `/uploads/shell.php?cmd=id` → command output.

## HC-8 — XSS / SSRF VIA UPLOAD
- **SVG XSS:** `<svg onload=alert(document.cookie)>` → stored XSS when rendered.
- **HTML XSS:** upload `.html` with script → served on same origin.
- **Image SSRF/XXE:** upload crafted SVG/XML/image → parser fetches/internal-entity → SSRF/XXE.

## HC-9 — ZIP-SLIP / RESOURCE ABUSE
- Zip with `../../file` entries → write arbitrary file → RCE/overwrite.
- Zip-bomb / huge file → resource exhaustion (DoS).

## HC-10 — HUNT TOOLS
- **Burp** — fuzz extension list, content-type, filename traversal.
- **ffuf** — discover upload endpoint + storage path (`/uploads`, `/images`, `/files`, `/static`).
- **Magic-byte crafting** — combine valid image header + payload.
- **Custom script** — enumerate which extensions execute in the storage path.

## HC-11 — VERIFY
- PoC: upload bypass-ext shell → execute `id`/read `/etc/passwd` → screenshot output.
- PoC: SVG XSS → alert/payload fires (screenshot).
- PoC: zip-slip → file written outside upload dir.

## HC-12 — QUICK CHECKLIST
```
[ ] Extension whitelist/blacklist bypass (double/case/null/space/dot)?
[ ] Content-type vs content (magic-byte) mismatch?
[ ] Upload dir executes scripts? .htaccess/web.config enable?
[ ] Filename traversal (../../)?
[ ] SVG/HTML stored XSS?
[ ] Image/SVG parser SSRF/XXE?
[ ] Zip-slip / zip-bomb?
[ ] RCE via webshell proven at P6?
```

---

## LINK
- Host→SSRF ↔ `injection-battery` (SSRF), `webapp-ato-idor-bizlogic` (ATO via reset poisoning).
- Host→cache poisoning ↔ Web Cache Poisoning battery.
- File upload→RCE ↔ `webapp-deser-race-privesc` (RCE), `injection-battery` (CMDi).
- SVG XSS ↔ XSS battery; XXE ↔ `injection-battery` (XXE).
