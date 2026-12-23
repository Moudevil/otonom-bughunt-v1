# IKONA — primary technique & payload library (load on demand)

IKONA is the **breadth** layer of the stack: ~200 technique skills, a 72-category
payload bank, exploit-script templates and wordlists. It is **not** an
orchestrator or a state engine — the Bijibyte spine (`bb-orchestrator` +
`bb_state.py`) drives everything, and workers **open the relevant IKONA skill by
path on demand** (exactly like SuperElit's bibles), rather than auto-loading all
200 at once.

> **One door.** The single invokable IKONA skill is **`ikona`**
> (`skills/ikona/SKILL.md`). All ~200 sub-skills below are marked
> `disable-model-invocation: true` (reference-only), so the router sees **one**
> IKONA entry, not 201. Enter via `ikona` or this INDEX, then open the specific
> playbook / reference / payload **by path**.

Authorized testing only. Payloads/exploit scripts are offensive material — run
them only against in-scope targets you are permitted to test, non-destructively.

## Altitude model (why nothing here is a "duplicate")

A topic (say SQLi) legitimately appears at several altitudes, each a different job:

| Altitude | Owner | Use |
|---|---|---|
| Orchestration + state | Bijibyte `bb-orchestrator` / `bb_state.py` | plan, delegate, record |
| Worker audit module | Bijibyte `web2-*`/`web3-*`/`protocol-*` | spine-integrated per-intent audit |
| **Hunting playbook** | **IKONA `IKONA_BUGHUNTER/hunt-*`** | step-by-step bounty hunting for one class |
| **Technique reference** | **IKONA `IKONA_HACKSKILLS/*`** | deep technique knowledge (incl. non-web) |
| **Payloads / wordlists** | **IKONA `IKONA_PAYLOADS` / `wordlists`** | concrete payloads to try |
| Deep audit / web3 / formal | `superelit-v3` | code/contract/fintech evidence pipeline |

Load the **lowest altitude that answers the question**: start from the IKONA
playbook/reference for the target class, pull payloads from the bank, escalate to
SuperElit for code/web3 depth — all still passing the spine's verify gate.

## Map of this library

### Hunting playbooks — `IKONA_BUGHUNTER/` (83 skills)
`hunt-<class>/` playbooks for: sqli, xss, idor, ssrf, csrf, xxe, ssti, rce, lfi,
oauth, saml, jwt-crypto, graphql, grpc, websocket, race-condition, deserialization,
file-upload, host-header, http-smuggling, cors, open-redirect, cache-poison,
clickjacking, auth-bypass, mfa-bypass, forgot-password, brute-force, captcha-bypass,
session, subdomain, source-leak, shadow-api, api-misconfig, spa-api, fintech-graphql,
nextjs, nodejs, laravel, aspnet, springboot, sharepoint, k8s, cicd, cloud-misconfig,
llm-ai, rag-vector, nosqli, ldap, ntlm-info, tls-network, dom, html-injection …
plus methodology packs: `recon-scope-triage`, `web2-recon`, `web3-audit`,
`osint-methodology`, `IKONA_OSINT/`, `triage-validation`, `evidence-hygiene`,
`report-writing`, `bugcrowd-reporting`, `redteam-report-template`, `redteam-mindset`,
`bb-methodology`, `bb-local-toolkit`, `IKONA_arsenal/`, and infra/identity attack
packs (`cloud-iam-deep`, `enterprise-vpn-attack`, `m365-entra-attack`, `okta-attack`,
`vmware-vcenter-attack`, `supply-chain-attack-recon`, `apk-redteam-pipeline`,
`ios-redteam-pipeline`, `meme-coin-audit`, `mid-engagement-ir-detection`).

### Technique references — `IKONA_HACKSKILLS/` (102 skills)
Deeper, broader than web bounty — includes binary/heap/stack/ROP/format-string,
kernel & sandbox/container escape, Active Directory (ACL/ADCS/Kerberos/NTLM-relay),
Windows/Linux/macOS privesc & lateral movement, crypto attacks (RSA/lattice/hash/
cipher/type-juggling), mobile (iOS/Android, SSL-pinning), reversing & forensics,
plus the full web class set (sqli, xss, idor, ssrf, ssti, xxe, csrf, nosqli,
path-traversal, request-smuggling, waf-bypass, csp-bypass, cache-deception, …).

### Single-topic packs (one skill each)
`IKONA_MASTER` (security-master full-spectrum playbook + hunter.py/webtest.py/
race_test.py/jwt_test.py), `IKONA_ARSENAL` (bug-bounty-arsenal),
`IKONA_ADVANCED_HUNT` (advanced-bug-hunting), `IKONA_BUGHUNT` (bug-hunting),
`IKONA_BIZLOGIC` (business-logic-hunter), `IKONA_VULNAUDIT` (web-vulnerability-audit),
`IKONA_WEB_EXPLOIT` (web-exploit-test + scripts), `IKONA_APIGATEWAY`
(api-gateway-recon), `IKONA_BAAS` (baas-security-audit), `IKONA_SUPABASE_AUDIT`,
`IKONA_LARAVEL` / `IKONA_LARAVEL_AUDIT`, `IKONA_NEXTJS` (nextjs-app-audit),
`IKONA_TURNSTILE` (turnstile-auth), `IKONA_FORUMHACK`, `IKONA_PAYLOADBANKS`.

### Payloads, scripts, wordlists (data — not skills)
- `IKONA_PAYLOADS/` — 72-category payload bank (XSS, SQLi, SSTI, SSRF, XXE, CORS,
  CRLF, deserialization, GraphQL, upload, open-redirect, account-takeover, … incl.
  polyglot media files). Pull concrete payloads from here.
- `IKONA_EXPLOIT_SCRIPTS/` — 17 ready exploit templates (sqli/xss/ssrf/idor/jwt/
  ssti/lfi/xxe/cmdi/cors/csrf/graphql/nosqli/open-redirect/race/upload/waf-bypass).
- `IKONA_GENERATED/` — 185 per-skill Python helpers auto-generated from the skills
  (companions to the markdown; kept on request).
- `IKONA_STRIX/` — knowledge packs in the **Strix** agent format (not Hermes);
  kept as extra reference (vulnerabilities / recon / technologies / tooling /
  protocols). Read as knowledge; don't expect Hermes to auto-index these.
- `wordlists/` — common.txt, raft-medium-directories.txt, burp-parameter-names.txt,
  api-endpoints.txt, bypass-headers.txt.

## How the runner uses IKONA
Enter through the single `ikona` skill (or this INDEX). Then `autonomous-runner`
tells each `bb-worker` (per target class): open the matching `IKONA_BUGHUNTER/hunt-*`
playbook **by path**, pull payloads from `IKONA_PAYLOADS`, consult `IKONA_HACKSKILLS/*`
for depth, and only then escalate to `superelit-v3`. Load **one** playbook + at most
one technique reference per intent. Every hypothesis still goes through `bb-verifier`
/ the P4 evidence gate.
