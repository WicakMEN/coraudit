# OpenMinion 0.1 Building Blocks Tested & Engineering Findings (`CorAudit`)

- **SDK Tested:** `openminion==0.1.25` (PyPI release, audited alongside upstream `OpenMinion/openminion` source)
- **Runtime Environment:** Python `3.12.10`, `uv 0.12.17`, Windows 11 (`Windows-11-10.0.26300-SP0`)
- **Automated Verification Command:** `coraudit selftest --out .coraudit/selftest-report.json`
- **Summary Result:** **10 / 10 building blocks exercised & verified**, **4 original reproducible upstream SDK bugs confirmed** (`OM-BUG-01` through `OM-BUG-04`), with **2 surgical fix patches** prepared in [`upstream-patches/`](./upstream-patches/).

---

## 1. Ten Building Blocks Coverage Matrix

| # | Building Block | OpenMinion Surface Exercised | Status | What Worked | What Broke / Rough Edges |
| --- | --- | --- | --- | --- | --- |
| 01 | **Agent Execution** | `Agent`, `Agent.run()`, `Agent.run_stream()`, Pydantic `output_type=AuditVerdict`, `AgentOutputValidationError`, `ProviderError`, `TurnTimeoutError` | **Passed** | Structured Pydantic validation worked cleanly (including prose-wrapped JSON recovery); `run_stream()` delivered 9 ordered delta callbacks; `AgentOutputValidationError` fired cleanly on non-JSON prose. | Multi-agent `agents.json` raises `UnknownProfileError` unless root `"default_agent"` is set (helpful error message, worth highlighting earlier in SDK quickstart). |
| 02 | **Models** | Provider-neutral `agents.json` presets (`cortensor-portal`, `cortensor-router`, `gemini`, `groq`, `openrouter`, `openai`, `ollama`, `echo`) + direct `CortensorProvider.complete()` | **Passed (with 3 upstream adapter bugs)** | Zero-code provider switching across Portal & Router; `CortensorProvider` automatically retried and recovered over an `offchain_result_pending` (`urn:blob`) router response! | Found **3 reproducible bugs** inside `CortensorProvider` (`OM-BUG-02`, `OM-BUG-03`, `OM-BUG-04`): `/chat/chat/completions` URL mangling, `AssertionError` crash on `empty_result_max_attempts <= 0`, and dead-code retry exhaustion telemetry. |
| 03 | **Tools** | `@openminion.tool(min_scope="READ_ONLY", idempotent=True)`, bare `@tool`, `@tool(dangerous=True)`, `forced_tools` | **Passed** | Read-only idempotent tools (`probe_cortensor_endpoint`, `inspect_openminion_config`, `audit_poi_consensus`, `read_audit_history`) executed smoothly without operator prompts under default Action Policy. | Custom tool names are bound cleanly via `temporary_registration_scope()`. When testing with mocked/minimal endpoints, OpenMinion's internal `ClosureJudgment` loop requires strict JSON (`satisfied`, `next_action`, `final_answer`) or marks the turn unverified. |
| 04 | **Permissions** | Default `action_policy` (`mode="auto"`, `allow_read_only_without_prompt=true`), `approval_callback`, `RuntimeTurnHandle.resolve_approval()` | **Passed** | Bare `@tool` (`write_diagnostic_report`) and `@tool(dangerous=True)` (`apply_config_patch`) reliably triggered policy confirmation before execution. Returning `False` kept disk untouched (`file_exists=False`); returning `True` wrote the report once (`file_exists=True`). | No rough edge in runtime enforcement — this is one of OpenMinion 0.1's strongest features. |
| 05 | **Sessions** | `Agent(session_id=...)`, per-call `session_id` isolation, `sessctl` CLI | **Passed with caveat** | Python SDK session continuity (`selftest-shared-sess`) and isolated `session_id` overrides worked reliably and persisted distinct `run_id`s to SQLite. | **Critical CLI packaging bug (`OM-BUG-01`):** running `sessctl --help` on a clean `pip install openminion` crashes immediately with `ModuleNotFoundError: No module named 'web3'` because `modules/session/cli.py:32` triggers an eager `web3` import via `tools/blockchain/__init__.py`. |
| 06 | **Memory** | `openminion.MemoryBundle` (`to_json`/`from_json`) + `sophiagraph.models.MemoryNamespace` | **Passed** | Typed 8-dimension `MemoryNamespace` records serialized cleanly into portable `MemoryBundle` JSON snapshots (712 bytes) and round-tripped with idempotent deduplication across stores. | `MemoryNamespace` in `sophiagraph==0.0.12` is a `dataclass` (`to_dict()` / `dataclasses.asdict()`), whereas OpenMinion models use Pydantic v2 (`model_dump()`). Documenting that distinction saves SDK users an immediate `AttributeError`. |
| 07 | **Skills** | Repository-authored Markdown `SKILL.md` bundles under `.agents/skills/` + `openminion skill test` | **Passed** | Both `cortensor-router-doctor` and `poi-consensus-audit` bundles validated with `{"ok": true}` via `openminion skill test` on Windows 11 with zero path errors. | Ingest + admission requires explicit multi-step CLI flags (`--verification-check`, `--verification-result`, `--verification-evidence-ref`); a single `openminion skill verify-and-admit` helper would streamline project onboarding. |
| 08 | **Tasks** | `APIRuntime.submit_turn()`, `RuntimeTurnHandle.stream()`, `TurnChunk` sequence ordering, `idempotency_key` deduplication & conflict rejection | **Passed** | `submit_turn` streamed 12 strictly monotonic `TurnChunk` events (`sequences=[1..12]`, `status` + `final_text`), replayed exact `idempotency_key` requests cleanly, and rejected conflicting payloads reusing the same key. | Active turn handles remain process-local (clearly documented in `docs/building-agentic-applications.md`). |
| 09 | **Delegation** | `openminion.subagent(parent, name="poi_analyst", timeout_seconds=...)` + `openminion.Handoff(target=remediation_engineer)` | **Passed** | Bounded `subagent()` ran with strict timeout and isolated context (`parent_transcript_inherited=False`). `Handoff` automatically exposed `transfer_to_remediation_engineer` and enforced policy approval before transferring! | Subtle API trap: passing `Handoff(target=agent, name="foo")` sets the tool name to `"foo"`, whereas omitting `name` prefixes `"transfer_to_<target.name>"`. Matching `forced_tools` requires knowing this distinction. |
| 10 | **Diagnostics** | `APIRuntime.runtime_posture()`, `capability_report()`, `tool_inventory_report()`, `model_connection_catalog()`, `AgentRunResult.stats`, `openminion doctor --json` | **Passed** | `APIRuntime` exposes deep structured self-introspection (106 inventory entries, 7 capability domains, live posture) and `openminion doctor --json` emits valid JSON on stdout. | `openminion doctor --json` emits ~274 KB of JSON on stdout and ~10.4 KB of noisy `INFO openminion.modules.tool.bootstrap` logs on stderr even when `--json` is requested. Adding `--summary` or suppressing bootstrap INFO logs under `--json` would greatly improve scriptability. |

---

## 2. Four Original Reproducible Upstream Bugs Found in `openminion==0.1.25`

Every bug below can be reproduced in one command via `coraudit bugs` or `pytest tests/test_upstream_bug_repros.py`.

### `OM-BUG-01` (HIGH): `sessctl` CLI crashes with `ModuleNotFoundError: No module named 'web3'` on default install
- **Location:** `src/openminion/modules/session/cli.py:32` -> `src/openminion/tools/blockchain/__init__.py:1` -> `resolution.py:10`
- **Repro:** Fresh venv -> `pip install openminion` -> `sessctl --help`
- **Expected:** Exits `0` and displays session commands (`web3` is an optional extra under `[blockchain]`).
- **Actual:** Immediate `ModuleNotFoundError: No module named 'web3'` — even though `preparations.py` itself never imports `web3`! Out of all 21 core CLIs we smoke-tested, `sessctl` is the exact one broken by eager package-level import of `REGISTRAR`.
- **Ready Patch:** [`upstream-patches/FIX_1_sessctl_web3_optional_import.patch`](./upstream-patches/FIX_1_sessctl_web3_optional_import.patch) (converts `tools/blockchain/__init__.py` to lazy `__getattr__("REGISTRAR")`).

### `OM-BUG-02` (HIGH): `CortensorProvider` mangles `/v1/chat/completions` into `/v1/chat/chat/completions` & misroutes `api_mode="auto"`
- **Location:** `src/openminion/modules/llm/providers/cortensor/adapter.py:818-845`
- **Repro:**
  ```python
  from openminion.modules.llm.providers.cortensor.adapter import CortensorProvider
  p = CortensorProvider()
  p._resolve_openai_chat_url("https://api.cortensor.app/v1/chat/completions")
  # Actual:   'https://api.cortensor.app/v1/chat/chat/completions'
  # Expected: 'https://api.cortensor.app/v1/chat/completions'

  p._resolve_api_mode(configured_mode="auto", base_url="https://api.cortensor.app/v1/chat/completions")
  # Actual:   'cortensor_completion'
  # Expected: 'openai_chat'
  ```
- **Why it escaped upstream tests:** `tests/llm/test_providers_ir_regression.py:271` passes `"base_url": "http://localhost:8080/api/v2/chat/completions"`, mocks `urlopen`, and never asserts the requested URL!
- **Ready Patch:** [`upstream-patches/FIX_2_cortensor_adapter_url_and_retry_bugs.patch`](./upstream-patches/FIX_2_cortensor_adapter_url_and_retry_bugs.patch)

### `OM-BUG-03` (MEDIUM): `CortensorProvider.complete()` crashes with unhandled `AssertionError` when `empty_result_max_attempts <= 0`
- **Location:** `src/openminion/modules/llm/providers/cortensor/adapter.py:84-87, 112-198`
- **Repro:** `CortensorProvider().complete(req, {"api_mode": "openai_chat", "empty_result_max_attempts": 0})`
- **Expected:** Clamp to `>= 1` via `_resolve_positive_int(...)` (consistent with `result_wait_attempts` and `session_retry_rounds` in the same class).
- **Actual:** `while attempt < 0:` never executes -> hits `assert parsed is not None` -> unhandled `AssertionError`, bypassing `ProviderError`/`LLMCtlError` error envelopes.
- **Ready Patch:** Included in [`FIX_2_cortensor_adapter_url_and_retry_bugs.patch`](./upstream-patches/FIX_2_cortensor_adapter_url_and_retry_bugs.patch).

### `OM-BUG-04` (MEDIUM): `CortensorProvider` retry-exhaustion telemetry (`trace_id`, `attempts`, enhanced message) is unreachable dead code
- **Location:** `src/openminion/modules/llm/providers/cortensor/adapter.py:143-196`
- **Repro:** Return `{"choices": [{"message": {"content": ""}}]}` for all `empty_result_max_attempts=2` attempts in `openai_chat` mode.
- **Expected:** Raises `LLMCtlError` with `"(provider empty response after 2 attempts, trace_id=...)"` and `details` containing `trace_id` and `attempts`.
- **Actual:** On the final attempt (`attempt == empty_result_max_attempts`), `attempt < empty_result_max_attempts` is `False`, so line 183 immediately re-raises the bare `LLMCtlError` with `details={'retryable': True}` — lines 185–196 are never reached.
- **Ready Patch:** Included in [`FIX_2_cortensor_adapter_url_and_retry_bugs.patch`](./upstream-patches/FIX_2_cortensor_adapter_url_and_retry_bugs.patch).
