# Discovery sources

All fetching is **passive/read-only** (public directories + `security.txt` +
public search APIs). No exploitation. Respect each source's rate limits.

## Passive / public (no API key) — `--source passive`

| Source | What it gives | Notes |
|---|---|---|
| **disclose.io diodb** | Curated directory of VDP/bounty programs (`program_name`, `policy_url`, `offers_bounty`, `safe_harbor`, contact, security.txt URL). Backbone for self-managed discovery + freshness. | `policy_url` host on a managed platform ⇒ marked `platform_hosted` and excluded from self-host lists. |
| **security.txt probe** (`--seed domains.txt`) | Fetches `https://<domain>/.well-known/security.txt` then `/security.txt`; parses `Contact`/`Policy`/`Expires`. | A self-hosted security.txt on the org's own domain is the strongest self-host signal. |
| **crt.sh expand** (`--expand <keyword>`) | Certificate-transparency lookup to turn an org/TLD keyword into candidate domains, which are then probed for security.txt. | Only expands the seed set; does not itself add programs. |

## Internet scan (API key required) — `--source shodan|censys|fofa`

Set keys in `~/.hermes/.env` on the VPS (never in the repo). Missing key ⇒ that
source is skipped and logged; the rest continue.

| Source | Env vars | Query used |
|---|---|---|
| Shodan | `SHODAN_API_KEY` | hosts advertising a `security.txt` component |
| Censys | `CENSYS_API_ID`, `CENSYS_API_SECRET` | HTTP bodies containing `security.txt` |
| FOFA | `FOFA_EMAIL`, `FOFA_KEY` | `body="security.txt" && body="Contact:"` |

Internet-scan hits start as `kind=unknown`; confirm they are self-managed (not a
platform) and read their policy before offering a hunt.

## GitHub / announcements — `--source github`

- GitHub code search for `security.txt` files containing a `Policy:` line; the
  repo `homepage` becomes the candidate domain. Works unauthenticated at a low
  rate; set `GITHUB_TOKEN` in `~/.hermes/.env` to raise it.
- You can add your own aggregator feeds the same way (fetch → `upsert`).

## Freshness model

The catalog stores each program by **registrable domain** with a content hash of
its `{name, policy_url, kind, authorized_hint, contact}`. A program is **fresh**
when:
- its domain is **new** to the catalog (`status=new`), or
- an already-onboarded/queued/skipped program **changed** (e.g. a VDP that just
  added a paid bounty) (`status=changed`).

`list --new` shows exactly those, self-host only. Re-running `scan` never
re-surfaces unchanged programs, so a cron job only ever brings you genuinely new
things to decide on.

## Privacy / etiquette

- Generic `User-Agent`; no operator identity, email, or engagement data is sent
  to any source.
- Reading a program's own `security.txt`/policy page is expected and welcome;
  keep it to a plain GET, honor `Expires`, and never probe beyond the policy.
