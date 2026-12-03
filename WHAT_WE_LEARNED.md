# What We Learned — Actionable Product & DX Feedback for Cortensor & OpenMinion

Building **CorAudit** end-to-end on `openminion==0.1.25` (Python 3.12 on Windows 11) gave us deep, hands-on insight into what already shines in the OpenMinion runtime and where focused fixes will unlock dramatically smoother Cortensor builder workflows.

---

## What Impressed Us Most
1. **Risk-Tiered `@tool` + Action Policy Boundaries:** Declaring `@tool(min_scope="READ_ONLY", idempotent=True)` vs bare `@tool` vs `@tool(dangerous=True)` is remarkably ergonomic. Read-only diagnostics flow smoothly while report writes and config mutations pause for explicit operator approval (`approval_callback` or `RuntimeTurnHandle.resolve_approval`).
2. **Cortensor-Aware Runtime Primitives:** OpenMinion already anticipates real Cortensor network physics — automatically disabling non-idempotent retries on Cortensor Portal (`CORTENSOR_PORTAL_RETRY_DISABLED_REASON`), setting generous 480s Portal timeouts, and polling `offchain_result_pending` (`urn:blob`) router completions.
3. **Clean Application Ownership Boundary:** `docs/building-agentic-applications.md` clearly separates application records (our SQLite `AuditLedger`) from OpenMinion runtime IDs (`session_id`, `run_id`, `trace_id`, `thread_id`), avoiding state entanglement.
4. **Windows 11 Compatibility:** Core CLI (`20/21` entrypoints), SQLite state, `APIRuntime`, `openminion skill test`, and `uv` installation all worked smoothly on native Windows without WSL.

---

## Top 6 Actionable Improvements for Cortensor & OpenMinion Teams

### 1. Add a CI Smoke Test for Optional Extras Isolation (`pip install openminion` without `[dev]`/`[blockchain]`)
- **Why:** Because CI installs `openminion[dev]` (which includes `web3`), `OM-BUG-01` (`sessctl` crashing on clean installs without `[blockchain]`) went undetected.
- **Action:** Run a minimal CI job installing `pip install .` (no extras) and invoking `<cli> --help` for all 21 documented entrypoints in `API_COMPATIBILITY.md`.

### 2. Assert Resolved Request URLs & Retry-Exhaustion Metadata in `CortensorProvider` Tests
- **Why:** Upstream's own `test_providers_ir_regression.py:271` passed `/api/v2/chat/completions`, which silently produced `/api/v2/chat/chat/completions` (`OM-BUG-02`), and never tested full retry exhaustion (`OM-BUG-04`) or `empty_result_max_attempts <= 0` (`OM-BUG-03`).
- **Action:** Merge our `FIX_2` patch and assert `captured_url` + `exc.details["trace_id"]` + `exc.details["attempts"]` in `tests/llm/`.

### 3. Surface `X-Request-ID` & Router Correlation Diagnostics Directly on `ProviderError`
- **Why:** When Cortensor Portal returns `502 router_v4_correlation_mismatch` or FastAPI `422` (which currently omits `X-Request-ID`), builders need immediate clarity on whether to serialize requests (`session_parallel_requests=1`) vs check payload schema.
- **Action:** Include `cortensor_hint` (e.g., `"Serialize requests on this Cortensor session"`) inside `ProviderError.details` whenever `router_v4_correlation_mismatch` is detected, and add `X-Request-ID` headers to Cortensor Portal's FastAPI `422` validation exception handler.

### 4. Make `openminion doctor --json` Script-Friendly (Quiet Stderr + `--summary` Flag)
- **Why:** Currently `openminion doctor --json` emits ~274 KB of verbose tool schemas on stdout and ~10 KB of `INFO openminion.modules.tool.bootstrap` logs on stderr.
- **Action:** Suppress `INFO` bootstrap logs when `--json` is active (unless `--verbose` is set) and provide `--summary` to emit a compact `<5 KB` readiness check ideal for CI pipelines and monitoring agents like CorAudit.

### 5. Clarify `Handoff(name=...)` Naming vs `forced_tools` in SDK Docs
- **Why:** `Handoff(target=agent)` produces tool name `transfer_to_<agent.name>`, whereas `Handoff(target=agent, name="foo")` produces literal `"foo"` (no `transfer_to_` prefix). Builders combining `Handoff` with `forced_tools` easily hit silent mismatches.
- **Action:** Document this explicitly in `Handoff`'s docstring and `examples/sdk/delegation.py`, and consider validating at `Agent.__init__` when a `forced_tools` entry doesn't match any declared tool or handoff name.

### 6. Unify Serialization Guidance Between `sophiagraph.MemoryNamespace` and OpenMinion Pydantic Models
- **Why:** `openminion` uses Pydantic v2 (`model_dump()`), while `sophiagraph.models.MemoryNamespace` is a stdlib `dataclass` (`to_dict()` / `dataclasses.asdict()`).
- **Action:** Mention `ns.to_dict()` in `docs/memory-namespace-queries.md` or expose a small `openminion` helper for constructing `MemoryBundle` items from `MemoryNamespace`.
