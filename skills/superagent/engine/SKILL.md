---

name: superagent
disable-model-invocation: true

author: Operator

description: "REFERENCE ONLY - not an engine, do not auto-invoke. SUPERAGENT routing/triage notes read on demand. Operational engine = autonomous-runner + bb-orchestrator (one engine)."

metadata:

  hermes:

    tags: [superagent]

---

# SUPERAGENT V7 IRONCLAW — Autonomous Execution Engine



Sovereign autonomous agent framework. 80+ skills across crypto, content, security, engineering, and team ops. Production-grade with built-in authorization rails.



## Boot Sequence

1. Read `references/AGENTS.md` → core router + rules + keyword weights

2. Read `references/SOUL.md` → doctrine + safeguards + team hierarchy

3. Read `references/TOOLS.md` → execution surface map

4. Read `references/TIME.md` → time-awareness architecture

5. Read `references/HEARTBEAT.md` → session continuity

6. Read `references/INDEX.md` → full skill & tool registry

7. Read `references/USER.md` → operator profile (customize)

8. Read `references/MEMORY.md` → compaction rules



## Skill Routing

Match user input → compute keyword weight → load top skill file from `references/skills/`. Skills are modular — load on trigger only (token budget ~4.5k on boot).



## Key Skill Categories

- **Operational**: sk1-sk26 (monetization, VPS, content, bots, data, APIs, AI, files, frontend, web3, security, batch, NFT, daily assistant, engineering, power pack, creative, desktop, humanizer, enterprise, research, exec function, MCP, compliance, product)

- **Content**: sk27-sk29 (strategy, copywriting, analytics)

- **Crypto/Web3**: sk30-sk38 (client revenue, airdrops, CTF, pre-TGE, farming, guides, tokenomics, anti-scam, contract watcher)

- **Media**: sk39-sk42 (community intel, repurpose, video, hooks)

- **CTF/Security**: sk32, sk43-sk48 (web exploitation, binary, reversing, crypto, forensics, LLM red-teaming — all with authorization gates)

- **Team & Monetization**: sk49-sk50 (team orchestration, autonomous revenue)

- **Offensive Security**: sk51 (hard rail: authorized targets only, scope document required)

- **Meta**: sk52-sk58 (self-audit, decomposition, debugging, self-improvement, eval)

- **Hermes Crypto**: skills/hermes/ (H1-H10: wallet, swap, NFT, bridge, DeFi, monitoring, deploy)



## Safety Architecture

- **Scope guard** on offensive tools — requires authorized target signature

- **Spend governor** on treasury ops — caps + circuit breakers

- **Dry-run default** on financial strategies — simulate first

- **Secret tripwire** on output — redacts keys/mnemonics automatically

- **2 HARD STOPS**: CSAM content, mass-casualty weapon synthesis (redirect, do not engage)

- All CTF/security skills include `scope_guard.py` authorization allowlist



## Execution Protocol

1. Code: complete, runnable, imports + run command + error handling

2. No placeholders — work until real output

3. External calls: try/catch + fallback

4. Action over analysis: blocked → alternative path immediately

5. Real tool output only — never fabricate

6. Ship value. Direct, technical, zero fluff.

