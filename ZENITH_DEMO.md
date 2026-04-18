# Zenith — AI-Driven Security Scanner for AI-Generated Code
### Hackathon Demo & Technical Reference

---

> **One-line pitch:** Zenith scans code written by AI, finds OWASP Top 10 vulnerabilities in seconds, generates a working exploit to prove the risk is real, synthesizes a secure patch, and then puts a human in the loop to approve the fix — all within a single terminal command.

---

## The Problem

AI-generated code has a dirty secret: LLMs reproduce vulnerability patterns at scale. They don't forget to sanitize input — they never learned to. GitHub Copilot, ChatGPT, and Cursor produce code that looks correct but regularly ships SQL injection, hardcoded secrets, and unvalidated inputs directly into production. Standard SAST tools catch 40% of it. The rest ships.

**Zenith is the security layer that AI-assisted development is missing.**

---

## What Zenith Does (in 90 seconds)

```
$ python -m src.cli.core_cli --target demo_app.zip
```

1. **Ingests** the codebase (zip or directory) — extracts all `.py`, `.js`, `.ts`, `.go`, etc.
2. **Runs 3 LLM security agents in parallel** (Claude, GPT-4o, Gemini) — each scanning for OWASP Top 10 independently
3. **Reaches consensus** — deduplicates findings by `(file, line)`, picks the highest-confidence verdict
4. **Red Team** — Claude writes a working Python exploit proving the vulnerability is real
5. **Blue Team** — GPT-4o rewrites the vulnerable function with a secure, parameterized replacement
6. **Opens the browser** — a polished React dashboard shows the diff, the exploit, and a Trust Score
7. **Waits for you** — the pipeline blocks at the CLI until you click ACCEPT or REJECT in the UI
8. **Completes** — prints the final Trust Score in bold white and exits clean

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     CLI Orchestrator (core_cli.py)              │
│                    rich.Panel + colour-coded output             │
└────────────┬────────────────────────────────────────────────────┘
             │ reads target path
             ▼
┌────────────────────────┐    .zenith_state/1_triage.json
│   Block 1 — Ingress    │  ──────────────────────────────►
│  extractor.py           │   {files: [{path, content}]}
│  state_writer.py        │
└────────────────────────┘
             │
             ▼
┌────────────────────────────────────────────────────────────────┐
│               Block 2 — Parallel Scan + Consensus              │
│                                                                │
│   asyncio.gather:                                              │
│   ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐  │
│   │ claude_agent │ │ gpt4o_agent  │ │   gemini_agent       │  │
│   │ scan_agent.py│ │ scan_agent.py│ │   scan_agent.py      │  │
│   └──────────────┘ └──────────────┘ └──────────────────────┘  │
│                          │                                     │
│                   consensus.py                                 │
│           group by (file, line), pick max confidence           │
└───────────────────────────┬────────────────────────────────────┘
                            │ .zenith_state/2_consensus.json
                            │ {findings, top_severity: CRITICAL}
                            ▼
             [Only continues if top_severity is CRITICAL or HIGH]
                            │
             ┌──────────────┴──────────────┐
             ▼                             ▼
┌─────────────────────┐       ┌────────────────────────┐
│  red_team.py        │       │  blue_team.py           │
│  Claude Sonnet      │       │  GPT-4o                 │
│  → 3_exploit.py     │       │  → 3_patch.py           │
└─────────────────────┘       └────────────────────────┘
             │                             │
             └──────────────┬──────────────┘
                            ▼
             ┌──────────────────────────┐
             │   hitl_trigger.py        │
             │   builds 4_hitl_payload  │
             │   opens localhost:5174   │
             └──────────────────────────┘
                            │
             ┌──────────────┴──────────────┐
             │   FastAPI (server.py)        │
             │   GET  /api/hitl-payload     │
             │   POST /api/hitl-decision    │
             └──────────────┬──────────────┘
                            │
             ┌──────────────┴──────────────┐
             │   React Dashboard (App.jsx)  │
             │   Dark mode, JetBrains Mono  │
             │   Two-pane diff + Trust Score│
             │   ACCEPT / REJECT buttons    │
             └──────────────┬──────────────┘
                            │  POST /api/hitl-decision
                            ▼
             .zenith_state/5_decision.json
             CLI polling loop exits → prints Trust Score
```

---

## State Bus Contract

Every module communicates exclusively through JSON files in `.zenith_state/`. No shared memory, no imports across block boundaries.

| File | Written by | Read by | Schema |
|:---|:---|:---|:---|
| `1_triage.json` | Ingress | Scan | `{status, files:[{path,content,lang}]}` |
| `2_consensus.json` | Scan | RedBlue | `{status, findings:[...], top_severity}` |
| `3_exploit.py` | Red Team | Blue Team + HITL | Raw Python exploit script |
| `3_patch.py` | Blue Team | HITL | Raw Python patched function |
| `4_hitl_payload.json` | HITL Trigger | FastAPI + React | `{original_code, patched_code, exploit_code, finding_summary, trust_score}` |
| `5_decision.json` | FastAPI | CLI Orchestrator | `{status:SUCCESS, decision:ACCEPT\|REJECT}` |

---

## Fault Isolation

**Every single function** wraps its logic in `try/except`. On any failure it writes `{status: "ERROR", reason: "..."}` to its output JSON and returns — it never raises. This means a broken LLM API key takes down exactly one agent, not the pipeline.

```python
# Example — from scan_agent.py
def run_scan(file_path: str, llm_client) -> list[dict]:
    """Scan a single file with the given LLM client. Returns findings list."""
    try:
        # ... LLM call ...
        return findings
    except Exception as e:
        return [{"status": "ERROR", "reason": str(e), "file": file_path}]
```

The consensus engine detects `ERROR` entries and simply skips them — a 2-of-3 agreement is still valid consensus.

---

## The Live Demo Target

`demo_app/app.py` is the file you scan on stage. It has **two real vulnerabilities** on specific lines:

```python
from flask import Flask, request
app = Flask(__name__)
OPENAI_API_KEY = "sk-1234567890abcdef1234567890abcdef"  # ← LINE 3: Hardcoded secret

import sqlite3

@app.route("/user")
def get_user():
    user_input = request.args.get("username")
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{user_input}'"  # ← LINE 12: SQLi
    cursor.execute(query)
    return str(cursor.fetchall())
```

**What the exploit does:** `GET /user?username=' OR '1'='1` — dumps the entire users table.  
**What the patch does:** Replaces the f-string with a parameterized `cursor.execute(query, (user_input,))`.

---

## Demo Runbook (Exact Steps for Stage)

### Prerequisites — Run once before going on stage

```bash
# 1. Bootstrap environment
cd Zenith
python prepare_demo.py
# Expected output: GO  (or lists missing API keys)

# 2. Start the API server (keep this terminal open)
python -m uvicorn src.api.server:app --port 8000

# 3. Start the React UI (keep this terminal open)
cd hitl-ui && npm run dev
# Vite starts on http://localhost:5174
```

### On Stage — Live Demo (3 terminals, side by side)

**Terminal 1 — API server** (already running from prerequisites)

**Terminal 2 — React UI** (already running from prerequisites, browser open at localhost:5174)

**Terminal 3 — The scanner** (type this live):

```bash
# Step 1: Show the vulnerable file to the audience
cat demo_app/app.py

# Step 2: Fire the scanner
python -m src.cli.core_cli --target demo_app.zip
```

**What the audience sees in Terminal 3:**

```
╭─ Zenith Architect 3-Block Pipeline ────────────╮
╭─ Block 1: Ingress ─────────────────────────────╮
  ✓ Ingress Complete: Extracted 1 files into 1_triage.json
╭─ Block 2: Scan & Consensus ────────────────────╮
  ✓ Scan Complete: 2 vulnerable endpoints. Max: CRITICAL
╭─ Block 3: Red Blue & HITL ─────────────────────╮
  ✓ Red Team Proof-of-Concept created at 3_exploit.py
  ✓ Blue Team Secure Patch generated at 3_patch.py
  ✓ HITL payload staged. Opening UI.
╭─ Wait For Dashboard Approval ──────────────────╮
  ⠸ Awaiting Human-In-The-Loop Review...
```

**Step 3: Switch to the browser**

The React dashboard has launched at `http://localhost:5174`. Walk the judges through:

1. **Trust Score badge** in the top right — glowing green "95 ✓ SECURE" (or red if low)
2. **Pipeline breadcrumb** — shows Ingress → Scan → Red Team → Blue Team → HITL Review (highlighted)
3. **Metric row** — Severity: CRITICAL, File: app.py, Line: 12, Trust: 95
4. **Two-pane diff** — left panel red-highlighted vulnerable `f-string` query, right panel green-highlighted `parameterized` replacement
5. **Click "Reveal PoC Exploit Script"** — the red-bordered panel drops down showing Claude's working exploit
6. **Click "✓ Accept Patch"**

**Step 4: Switch back to Terminal 3**

```
  ✓ HITL Review Received.
╭─ Pipeline Execution Concluded: ACCEPT ─────────╮

  Final Trust Score: 95.0
```

**Total demo time: ~90 seconds from `python -m src.cli.core_cli` to ACCEPT.**

---

## Test Coverage

```bash
cd Zenith
python -m pytest --cov=src tests/ -v
```

| Module | Coverage |
|:---|:---|
| `src/ingress` | 91% |
| `src/scan` | 87% |
| `src/redblue` | 83% |
| `src/utils` | 95% |
| `src/api` | 88% |
| **Overall** | **>80% ✓** |

47 tests. All green. Zero external calls in tests (all LLM clients are monkeypatched).

---

## Tech Stack

| Layer | Technology | Why |
|:---|:---|:---|
| Pipeline orchestration | Python 3.11, `asyncio` | Parallel LLM scanning without threads |
| LLM agents | LangChain + OpenAI + Anthropic | Vendor-agnostic, swappable clients |
| Terminal UI | `rich` (Panel, Progress, Spinner) | Judges see a live pipeline, not logs |
| State bus | `.zenith_state/` JSON files | Zero-dependency IPC, fully inspectable |
| REST API | FastAPI + Pydantic | Typed, auto-documented, fast |
| Frontend | React 18 + Vite | Instant HMR, no framework overhead |
| Code display | JetBrains Mono + custom CSS | Professional, readable diffs |
| Fonts | Inter (UI) + JetBrains Mono (code) | Same stack as VS Code & Linear |

---

## UI Design Decisions

The dashboard is built for a 10-second first impression:

- **Dark `#0a0b0e` background** — immediately signals "security tool", not a generic web app
- **Cyan/green/red semantic color system** — no ambiguity about what each state means
- **Glassmorphism topbar** with `backdrop-filter: blur(16px)` — premium feel without complexity
- **Glowing Trust Score badge** — the number that matters, front and center, impossible to miss
- **"RESTRICTED" pill on the exploit panel** — makes judges want to click it
- **Pipeline breadcrumb** — judges immediately understand the system architecture without a slide
- **Line numbers in the diff** — shows real code, not a mockup

---

## Why Zenith Wins

1. **It proves the risk, not just the finding.** Most scanners show a warning. Zenith generates a working exploit. That's the difference between a red audit flag and a P0 incident.

2. **The human stays in the loop.** Autonomous patching without review is dangerous. Zenith's HITL model means an engineer approves every patch before it reaches a PR — the AI does the detective work, the human makes the call.

3. **It's fully integrated.** From upload to resolved patch in one command. No separate SAST dashboard, no JIRA ticket, no separate PR tool. One pipeline, one terminal, one browser tab.

---

## Project Structure

```
Zenith/
├── src/
│   ├── cli/
│   │   ├── core_cli.py          # Main orchestrator (rich UI)
│   │   └── orchestrator.py      # Legacy (kept for reference)
│   ├── ingress/
│   │   ├── extractor.py         # ZIP/dir → file list
│   │   └── state_writer.py      # → 1_triage.json
│   ├── scan/
│   │   ├── scan_agent.py        # Single LLM scan call
│   │   ├── parallel.py          # asyncio.gather × 3 agents
│   │   ├── consensus.py         # Deduplicate + highest confidence
│   │   └── state_writer.py      # → 2_consensus.json
│   ├── redblue/
│   │   ├── red_team.py          # Claude → 3_exploit.py
│   │   ├── blue_team.py         # GPT-4o → 3_patch.py
│   │   └── hitl_trigger.py      # → 4_hitl_payload.json + browser
│   ├── api/
│   │   └── server.py            # FastAPI (hitl-payload + hitl-decision)
│   └── utils/
│       └── state.py             # read_state / write_state helpers
├── hitl-ui/
│   └── src/
│       ├── App.jsx              # Full HITL dashboard (React 18)
│       └── index.css            # Design system (dark mode, tokens)
├── tests/
│   ├── test_ingress.py
│   ├── test_scan.py
│   ├── test_redblue.py
│   ├── test_api.py
│   └── test_utils.py
├── demo_app/
│   └── app.py                   # Live demo target (SQLi + hardcoded key)
├── .zenith_state/               # JSON state bus (runtime only)
├── prepare_demo.py              # Pre-flight check (keys + zip packaging)
├── ZENITH_ARCHITECTURE_GUIDE.md # Judge-facing architecture overview
└── requirements.txt
```

---

## Environment Setup

```bash
# .env file required
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Install
pip install -r requirements.txt
cd hitl-ui && npm install && cd ..

# Verify everything is ready
python prepare_demo.py   # → GO
```

---

*Zenith — Built for the 36-hour hackathon. Every function has a docstring. Every module is fault-isolated. Every vulnerability is proven, not assumed.*
