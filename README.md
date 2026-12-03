![CorAudit — Cortensor Router Doctor & OpenMinion 0.1 Control Center](./docs/coraudit-cover.png)

# CorAudit — Cortensor Router/Portal Doctor & OpenMinion 0.1 Diagnostic Workbench

> Built for **Cortensor Hackathon #5** (OpenMinion 0.1 Python SDK Builder Round)

**CorAudit** is an autonomous diagnostic, Proof-of-Inference (PoI) consensus auditing, and SDK verification agent built directly on the **`openminion==0.1.25` Python SDK**. It solves a concrete problem for Cortensor builders and node/session operators: verifying whether Cortensor Portal, Cortensor Router v2, or OpenAI-compatible inference endpoints are healthy, consistent, properly configured, and free of silent session/retry failure modes — while enforcing OpenMinion's human-in-the-loop **Action Policy** before mutating reports or configs.

---

## Why CorAudit Stands Out

- **Exercises ALL 10 OpenMinion 0.1 Building Blocks** end-to-end (`Agent Execution`, `Models`, `Tools`, `Permissions`, `Sessions`, `Memory`, `Skills`, `Tasks`, `Delegation`, `Diagnostics`) — verifiable in one command via `coraudit selftest` (**10/10 passing**).
- **4 Original, Reproducible Upstream Bugs Found in `openminion==0.1.25`** (`OM-BUG-01`..`OM-BUG-04`), with surgical `git apply`-verified fix patches and GitHub issue drafts ready in [`upstream-patches/`](./upstream-patches/).
- **Provider-Neutral + Cortensor-Native:** Switch effortlessly across `cortensor-portal`, `cortensor-router`, `gemini`, `groq`, `openrouter`, `openai`, `ollama`, or our built-in **Cortensor Portal & Router Simulator** (`coraudit mock-router`, supporting `healthy`, `poi_drift`, `correlation_mismatch` HTTP 502, `empty_payload`, and `offchain_pending_once` URN polling).
- **Both Rich CLI & Interactive Local Web Workbench (`coraudit web`):** Run serial probes, inspect live PoI consensus + SHA-256 evidence digests, test policy `allow_once` vs `deny`, and verify all 10 OpenMinion building blocks from either terminal or browser.

---

## Architecture & OpenMinion SDK Workflow

```mermaid
flowchart TD
    UI["CorAudit CLI (Typer + Rich) & Web Ops Workbench (FastAPI)"] --> COORD["CorAuditCoordinator (OpenMinion APIRuntime)"]
    COORD --> CFG["Read-Only @tool: inspect_openminion_config"]
    COORD --> PROBE["Read-Only @tool: probe_cortensor_endpoint (Serial)"]
    PROBE --> POI["Read-Only @tool: audit_poi_consensus (Jaccard + p50/p95 + SHA-256)"]
    COORD --> SUB["Bounded subagent(): poi_analyst (Isolated Context)"]
    COORD --> AGENT["Typed Agent[str, AuditVerdict] (Pydantic Output Validation)"]
    AGENT --> POLICY{"OpenMinion Action Policy Gate"}
    POLICY -- "allow_once" --> WRITE["Write @tool: write_diagnostic_report / apply_config_patch (dangerous=True)"]
    POLICY -- "deny" --> BLOCKED["Disk Untouched (Zero Side Effects)"]
    COORD --> HANDOFF["Policy-Gated Handoff(): transfer_to_remediation_engineer"]
    COORD --> LEDGER["App SQLite Ledger (audit_id <-> session_id / run_id / trace_id)"]
    COORD --> MEM["OpenMinion MemoryBundle + SophiaGraph MemoryNamespace"]
```

---

## Quick Start (Reproducible in 60 Seconds)

### 1. Install with `uv` (recommended) or `pip`
```bash
git clone https://github.com/WicakMEN/coraudit.git
cd coraudit
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -e ".[dev]"   # Windows: .venv\Scripts\python.exe
```

### 2. Run the 10-Building-Block Self-Test + 4 Upstream Bug Verifier (Zero API Key Required)
```bash
coraudit selftest --out .coraudit/selftest-report.json
```
This spins up the local Cortensor Portal & Router simulator, exercises all 10 OpenMinion 0.1 building blocks (`Agent`, `CortensorProvider` URN retry, `@tool`, `ActionPolicy` deny/allow, `session_id` isolation, `MemoryBundle`, `openminion skill test`, `submit_turn` + `idempotency_key`, `subagent` + `Handoff`, `APIRuntime` diagnostics), and reproduces all 4 verified upstream bugs.

### 3. Run a Real Model-Backed Audit (Cortensor Portal, Router, Gemini, Groq, OpenRouter, or OpenAI)
Copy `.env.example` to `.env` (or export one provider key) and run:
```bash
# Example with Google Gemini (OpenAI-compatible preset)
export GEMINI_API_KEY="your-key"
coraudit audit --profile gemini --target local-sim --mode cortensor_router --probes 3 --approval allow_once

# Example with Cortensor Portal (when access is available)
export CORTENSOR_API_KEY="your-key"
coraudit audit --profile cortensor-portal --target https://api.cortensor.app/v1 --mode cortensor_portal --model oss-20b --probes 3

# Example proving Action Policy DENY keeps disk untouched
coraudit audit --profile auto --target local-sim --sim-fault poi_drift --approval deny
```

### 4. Launch the Live Ops Workbench UI
```bash
coraudit web --port 8790
# Open http://127.0.0.1:8790
```

### 5. Run the Automated Test Suite
```bash
pytest -v
```

---

## Hackathon #5 Submission Checklist Map

| Requirement | Location in Repository |
| --- | --- |
| Public source repository & setup/run instructions | [`README.md`](./README.md), [`pyproject.toml`](./pyproject.toml), [`configs/`](./configs/) |
| Explanation of OpenMinion SDK workflow | Architecture section above + [`src/coraudit/agent.py`](./src/coraudit/agent.py) |
| Working example + automated tests | `coraudit audit`, `coraudit selftest`, `coraudit web`, [`tests/`](./tests/) (`9/9` passing) |
| **Building Blocks Tested** note (what worked & what did not) | [`FINDINGS.md`](./FINDINGS.md) (10/10 building blocks + 4 reproducible SDK bugs) |
| **What We Learned** note (actionable product feedback) | [`WHAT_WE_LEARNED.md`](./WHAT_WE_LEARNED.md) |
| **Bonus:** Original reproducible bug reports & surgical Fix PR patches | [`upstream-patches/`](./upstream-patches/) (`FIX_1` & `FIX_2` verified with `git apply --check`) |
| Repository-authored OpenMinion Skills (`openminion skill test` passing) | [`.agents/skills/cortensor-router-doctor/SKILL.md`](./.agents/skills/cortensor-router-doctor/SKILL.md) & [`.agents/skills/poi-consensus-audit/SKILL.md`](./.agents/skills/poi-consensus-audit/SKILL.md) |

---

## Security & Secret Hygiene
- Zero API keys or credentials are stored in source code or `configs/`. All provider profiles reference environment variables (`CORTENSOR_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`).
- Write tools (`write_diagnostic_report`, `apply_config_patch`) enforce path confinement, `.bak` backups, and OpenMinion Action Policy approval gates.

## License
MIT
