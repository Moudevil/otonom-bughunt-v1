#!/usr/bin/env bash
# Install the merged autonomous bug-bounty stack into your Hermes install.
#
#   Spine        : Bijibyte  (bb-orchestrator / bb-worker / bb-verifier / bb-reporter
#                              + 31 domain skills) with bb_state.py as the state engine
#   Attack-brain : SuperElit V3.2 (VHS P0-P6 deep-audit + 37 bibles + batteries + toolchain)
#   Autonomy     : autonomous-runner (never-stop loop + cron/goal launch + approvals)
#
# Safe to re-run. It OVERLAYS skills (same-named skills are refreshed; your other
# skills are left alone) and never edits your config.yaml for you.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
SKILLS_DST="$HERMES_HOME/skills"
TOOLS_DST="$HERMES_HOME/bb-tools"

echo ">> Hermes home: $HERMES_HOME"
mkdir -p "$SKILLS_DST" "$TOOLS_DST"

echo ">> [1/3] Installing skills into $SKILLS_DST ..."
cp -R "$HERE/skills/." "$SKILLS_DST/"

echo ">> [2/3] Installing state engine bb_state.py into $TOOLS_DST ..."
cp "$HERE/tools/bb_state.py" "$TOOLS_DST/bb_state.py"
chmod +x "$TOOLS_DST/bb_state.py"

echo ">> [3/4] Making SuperElit + SUPERAGENT + discovery scripts executable ..."
find "$SKILLS_DST/superelit-v3" "$SKILLS_DST/superagent" "$SKILLS_DST/program-discovery" -type f \( -name '*.sh' -o -name '*.py' \) -exec chmod +x {} + 2>/dev/null || true

echo ">> [4/4] Installing tools (turnstile solver) into $TOOLS_DST/turnstile ..."
if [ -d "$HERE/tools/turnstile" ]; then
  mkdir -p "$TOOLS_DST/turnstile"
  cp -R "$HERE/tools/turnstile/." "$TOOLS_DST/turnstile/"
  chmod +x "$TOOLS_DST/turnstile/"*.sh "$TOOLS_DST/turnstile/challenge" 2>/dev/null || true
fi

# ---- verify ----
TOP_SKILLS="$(find "$SKILLS_DST" -maxdepth 2 -name SKILL.md | wc -l | tr -d ' ')"
IKONA_SKILLS="$(find "$SKILLS_DST/ikona" -name SKILL.md 2>/dev/null | wc -l | tr -d ' ')"
SA_FILES="$(find "$SKILLS_DST/superagent" -type f 2>/dev/null | wc -l | tr -d ' ')"
echo ">> Installed. $TOP_SKILLS top-level SKILL.md + IKONA ($IKONA_SKILLS files: 1 door 'ikona' + reference-only sub-skills) + SUPERAGENT library ($SA_FILES files), all loaded on demand."
if command -v python3 >/dev/null 2>&1; then
  python3 -m py_compile "$TOOLS_DST/bb_state.py" && echo "   bb_state.py compiles OK"
  python3 "$TOOLS_DST/bb_state.py" --help >/dev/null 2>&1 && echo "   bb_state.py --help OK"
else
  echo "!! python3 not found on PATH — bb_state.py needs it." >&2
fi

cat <<EOF

Next steps
----------
1) Merge the config into ~/.hermes/config.yaml (merge key-by-key, do not replace):
     less "$HERE/config/hermes-autonomous.config.yaml"   # approvals + sandbox + never-stop
     less "$HERE/config/config.mcp.example.yaml"          # browser MCP (Playwright)
   The critical keys:
     approvals.cron_mode / unattended_mode / single_query_mode : approve
     terminal.backend: docker          # safe sandbox
     security.allow_private_urls: false # anti-SSRF floor

2) Launch 100% autonomously (survives reboots). See docs/RUNBOOK.md:
     hermes gateway install
     hermes cron create "every 10m" \\
       "Advance the autonomous bug-bounty engagement for program acme by one step per the autonomous-runner skill. ORIENT from bb_state.py first. Never ask questions; pick safe in-scope defaults, log, keep going." \\
       --skill autonomous-runner --name bb-acme

   Or, in a session:  /goal ... via autonomous-runner  (RUNBOOK §B)

3) Technique library (breadth): workers load IKONA on demand — playbooks,
   payloads and wordlists. Start at:
     skills/ikona/INDEX.md

4) Deep-audit a codebase / smart contract instead of blackbox hunting:
     load the superelit-v3 skill and follow skills/superelit-v3/MASTER-WORKFLOW.md

How the pieces fit (anti-duplicate, altitude model):
   skills/autonomous-runner/references/fusion-map.md
EOF
echo ">> Done."
