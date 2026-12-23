#!/usr/bin/env bash
# Shodan P1 driver: domain -> TLS-cert/cert-reuse hosts -> favicon pivots -> IP enrichment -> service classifier -> vuln hints
# Usage: scripts/shodan_p1.sh <domain> [outdir=recon]
# Requires: SHODAN_API_KEY env var (source state/shodan.env first) + `shodan` CLI initialized.
set -euo pipefail

DOMAIN="${1:?usage: shodan_p1.sh <domain> [outdir]}"
OUT="${2:-recon}"
SHD="$OUT/shodan"
mkdir -p "$SHD"

# 1) Key MUST come from env, never hardcoded in repo
: "${SHODAN_API_KEY:?missing SHODAN_API_KEY - put it in state/shodan.env (chmod 600) and source it}"

command -v shodan >/dev/null 2>&1 || { echo "[!] shodan CLI not found: pip install shodan"; exit 1; }
command -v jq >/dev/null 2>&1 || { echo "[!] jq not found"; exit 1; }

CREDITS=$(shodan info 2>/dev/null | grep -oE 'Query credits: [0-9]+' | grep -oE '[0-9]+' || echo "?")
echo "[shodan] query credits: $CREDITS"

# 2) Domain overview
echo "[1/6] domain overview"
shodan domain "$DOMAIN" > "$SHD/domain_${DOMAIN}.json" 2>/dev/null || echo "  (domain query failed/empty)"
jq -r '.data[]? | [.subdomain + "." + .domain, (.ip // "")] | @tsv' "$SHD/domain_${DOMAIN}.json" 2>/dev/null \
  | sort -u > "$SHD/subdomains_shodan.tsv" || true

# 3) TLS certificate reuse pivot -> sibling hosts not in DNS
echo "[2/6] ssl.cert.subject.CN pivot"
shodan search "ssl.cert.subject.CN:${DOMAIN}" \
  --fields ip_str,port,hostnames,ssl.cert.subject.CN,http.title,http.server,product,version \
  --limit 200 > "$SHD/ssl_cn_${DOMAIN}.tsv" 2>/dev/null || true

# 4) Favicon-hash pivots (needs hashes computed during P1 HTTP probing)
echo "[3/6] favicon pivots"
touch "$SHD/favicon_pivots.tsv"
if [[ -f "$OUT/favicon_hashes.txt" ]]; then
  while read -r h; do
    [[ -z "$h" ]] && continue
    shodan search "http.favicon.hash:${h}" --fields ip_str,port,hostnames,http.title --limit 200 \
      >> "$SHD/favicon_pivots.tsv" 2>/dev/null || true
  done < "$OUT/favicon_hashes.txt"
fi

# 5) Resolve target IPs (from infra.json if present, else DNS of domain+subs) then per-host enrichment
echo "[4/6] host enrichment"
IPS_FILE="$SHD/_ips.txt"
: > "$IPS_FILE"
if [[ -f "$OUT/infra.json" ]]; then
  jq -r '.ips[]? // empty' "$OUT/infra.json" >> "$IPS_FILE" 2>/dev/null || true
fi
{ getent ahostsv4 "$DOMAIN" | awk '{print $1}'; cat "$SHD/subdomains_shodan.tsv" 2>/dev/null | cut -f1 | getent hosts 2>/dev/null | awk '{print $1}'; } >> "$IPS_FILE" 2>/dev/null || true
sort -u "$IPS_FILE" -o "$IPS_FILE"

mkdir -p "$SHD/hosts"
while read -r ip; do
  [[ -z "$ip" ]] && continue
  [[ -f "$SHD/hosts/${ip}.json" ]] && continue   # resume-safe, save credits
  shodan host "$ip" > "$SHD/hosts/${ip}.json" 2>/dev/null || true
  sleep 1   # stay polite, avoid 429
done < "$IPS_FILE"

# 6) Service classifier -> attack-queue hints + vuln hints (LEADS ONLY, must be P6-verified)
echo "[5/6] service classifier"
: > "$SHD/services.tsv"
for f in "$SHD/hosts/"*.json; do
  [[ -f "$f" ]] || continue
  jq -r '.data[]? | [.ip_str, (.port|tostring), (.product // ""), (.version // ""), (.http.title // ""), ((.vulns // []) | join(","))] | @tsv' "$f" >> "$SHD/services.tsv" 2>/dev/null || true
done
awk -F'\t' 'BEGIN{OFS="\t"}
    tolower($3) ~ /redis|memcached/       {print $0, "P3.C: cache exposure -> data"}
    tolower($3) ~ /elasticsearch|kibana/  {print $0, "P3.C: ES/Kibana -> data leak"}
    tolower($3) ~ /jenkins|sonar|gitlab/  {print $0, "P3.C: CI/CD -> code/creds (34)"}
    tolower($3) ~ /kubernetes/            {print $0, "P5.3: k8s escape candidate"}
    tolower($3) ~ /ssh|rdp|openvpn/       {print $0, "P5.3: post-exploitation foothold"}
    tolower($3) ~ /minio|s3/              {print $0, "P1.5/P3.A: object storage battery"}
    tolower($3) ~ /mongo/                 {print $0, "P3.C: NoSQL exposure (also NoSQLi)"}
    tolower($3) ~ /nginx|apache|iis/      {print $0, "P2/P3: HTTP battery, check vhosts"}
    ' "$SHD/services.tsv" > "$SHD/services_classified.tsv" 2>/dev/null || true
cut -f6 "$SHD/services.tsv" 2>/dev/null | tr ',' '\n' | grep -E '^CVE-' | sort -u > "$SHD/vulns_hint_LEADS_ONLY.txt" || true

# Banner raw evidence (for any claim later): fetch top HTTP services directly
echo "[6/6] banner capture (evidence-grade)"
mkdir -p "$SHD/raw"
awk -F'\t' '$5 != "" {print $1 ":" $2}' "$SHD/services.tsv" 2>/dev/null | head -20 | while read -r hp; do
  ip="${hp%%:*}"; port="${hp##*:}"
  curl -sk --max-time 8 -D - "https://${ip}:${port}/" -o /dev/null > "$SHD/raw/${ip}_${port}_banner.txt" 2>/dev/null \
    || curl -s --max-time 8 -D - "http://${ip}:${port}/" -o /dev/null > "$SHD/raw/${ip}_${port}_banner.txt" 2>/dev/null || true
done

echo "done -> $SHD/  (spent credits? check: shodan info)"
echo "NOTE: vulns_hint_LEADS_ONLY.txt are LEADS - P6 rule: no report without live verification."
