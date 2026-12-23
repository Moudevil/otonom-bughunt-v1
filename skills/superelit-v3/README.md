# SuperElit V3.2 — VHS Primary · SuperElit Backing · Fintech Recon

SuperElit V3.2 fuses three security frameworks into one evidence-first, max-capability
assessment engine:

- **Primary execution spine** — VulnHunter-Superworkflow (VHS) P0–P6: evidence-driven,
  scope-guarded, resumable, with a 37-category severity taxonomy and a "never claim
  impact you didn't demonstrate" validation gate.
- **Backing attack brain** — SuperElit V2.2: 37 impact-class bibles, 10 specialized
  batteries, 31 toolchain masters, doctrine, and the Web2/Web3/APK/AD tool arsenal.
- **Mature-fintech recon** — a methodology module for well-secured fintech/neobank/crypto
  payments targets: Phase -1 (check your own prior work) + Phase 0 (program + policy intel)
  discipline, infra/stack fingerprinting, client-side surface mining, and 2 helper scripts.
  (Target-specific worked recipes are not part of this public build — see `NOTICE.md`.)

**Fusion contract:** *hunt like V2.2 (no angle skipped), prove like VHS (no finding
claimed without evidence).* This is the fix for the classic false-positive trap.

## Structure

```
superelit-v3.0/
├── SKILL.md                  # entry point (this skill)
├── MASTER-WORKFLOW.md        # orchestrator: phase router + skill registry
├── README.md                 # this file
├── references-vhs/           # PRIMARY: VHS P0-P6 guides + target modules
├── references/               # BACKING: SuperElit V2.2 doctrine/batteries/bibles/toolchain
│   ├── bibles/               # 37 bibles + GENERAL
│   └── toolchain/            # 31 toolchain masters + templates
├── fintech-recon/            # Mature-fintech recon module: SKILL (methodology) + 2 scripts
├── scripts/                  # VHS pipeline tools + V2.2 web3/APK/audit tools
│   ├── setup-vps.sh          # V3.2: one-shot FULL toolchain install (web3+recon+health check)
│   ├── setup-web3-tools.sh   # V3.2: hardened web3 audit stack installer
│   ├── setup-recon-tools.sh  # V3.2: recon/crawl/discovery/scan/mobile installer
│   ├── vulnhunter_orchestrator.py  # profile-aware resumable DAG
│   ├── new_engagement.py / gate_check.py / policy.py
│   ├── evidence_capture.py / triage_scan.py / redact_scan.py
│   ├── kill_chain_vhs.py / research_hacktivity.py
│   ├── scrapling_crawl.* / crawl4ai_crawl.* / wafw00f.sh / sqlmap.sh / ...
│   ├── apk_recon.sh
│   ├── audit-tools/          # 19 V2.2 audit/exploit tools
│   ├── mythril-detectors/    # custom detectors
│   ├── web3-pocs/            # drainer-evolusi, flash-arb, drills, PoCs
│   └── z3-proofs/            # Z3 fee/rounding proofs
├── config/                   # tools.json, ledger_schemas.json, nuclei-vhs.yaml
├── state/                    # engagement state + auth mode
├── tests/                    # offline test suite
└── vulnerability-rating-taxonomy.json  # 37-cat / 229-sub / 315-variant severity
```

## Toolchain install (V3.2)

One command installs the whole toolchain (web3 + recon + health check):

```bash
sudo bash scripts/setup-vps.sh
```

Or individually — `setup-web3-tools.sh` (Foundry, Slither, Semgrep, Mythril,
Halmos, Z3, web3.py, solc-select, Echidna, Medusa, Aderyn, Node) and
`setup-recon-tools.sh` (subfinder, amass, httpx, naabu, nuclei, katana, gau,
waymore, ffuf, gobuster, feroxbuster, arjun, gf, uro, sqlmap, nikto, wafw00f,
scrapling, crawl4ai, theHarvester, rustscan, paramspider, jadx/apktool/apkeep/adb/aapt).

V3.2 installer hardening (lessons from live Ubuntu 24.04 / Debian 12 deployments):

- Python 3.12 PEP 668 safe (`--break-system-packages`) with automatic
  `--ignore-installed --force-reinstall` retry for "RECORD file not found" errors.
- Old apt `websockets`/`urllib3`/`requests`/`chardet` that shadow pip versions and
  break `import web3` are force-replaced LAST.
- Release tarballs with subdir layouts (aderyn et al.) installed via extract+find,
  not naive `tar -C`.
- All go/foundry/venv binaries symlinked to `/usr/local/bin` so clean non-login
  shells (Claude Code's default environment) always resolve them.
- `check_tools.py` fixed: `~/tools/...` paths are now `.expanduser()`-ed (wafw00f,
  sqlmap, paramspider, nikto checks no longer report false "missing").
- paramspider auto-falls-back to `devanshbatham/ParamSpider` when
  `projectdiscovery/paramspider` (removed upstream, 404) is unreachable, with a
  graceful N/A note otherwise.

## Quick start

```bash
# verify (offline, no target traffic)
python3 scripts/check_tools.py --profile scanner-safe --verify
python3 -m unittest discover -s tests -v

# create an engagement (P0 auto-passes)
python3 scripts/new_engagement.py ./engagement \
  --title "Assessment" --target example.com --allowed-asset example.com
python3 scripts/gate_check.py ./engagement --phase P0 --advance

# run (least-invasive profile first)
python3 scripts/vulnhunter_orchestrator.py example.com \
  --engagement ./engagement --profile active-safe --rate-http 20 --max-hosts 5
```

## Profiles

| Profile | Target traffic | Purpose |
|---|---|---|
| `plan-only` | none | execution plan only |
| `passive-osint` | no direct probing | public sources |
| `active-safe` | low-noise | resolve, probe, crawl |
| `scanner-safe` | authorized scanning | discovery + nuclei/dalfox |

## Requirements

- Linux, Python 3.10+, Bash.
- Optional tools (subfinder, httpx, nuclei, dalfox, jadx, …) light up extra stages.

## License / attribution

- VHS pipeline: `github.com/tomzsh/Vulnhunter-Superworkflow` (see `LICENSE`).
- SuperElit V2.2 backing: Dendy RO.
- Fusion: Dendy RO.