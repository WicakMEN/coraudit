# Bug Report: `CortensorProvider` URL mangling (`/chat/chat/completions`), `empty_result_max_attempts <= 0` crash, and unreachable retry-exhaustion telemetry

## Environment
- Package: `openminion==0.1.25`
- File: `src/openminion/modules/llm/providers/cortensor/adapter.py`
- Python: `3.12.10`

## Summary of 3 Related Bugs in `CortensorProvider`

### 1. `_resolve_openai_chat_url` mangles `/chat/completions` -> `/chat/chat/completions` & `_resolve_api_mode("auto")` misroutes it
When `base_url` already ends with `/chat/completions` (e.g. `https://api.cortensor.app/v1/chat/completions`, which is even used in `tests/llm/test_providers_ir_regression.py:271`):
- `_resolve_openai_chat_url` checks `normalized.lower().endswith("/completions")` **before** checking `/chat/completions`, stripping `/completions` to leave `.../v1/chat`, then appending `/chat/completions` -> **`https://api.cortensor.app/v1/chat/chat/completions`**.
- `_resolve_api_mode(configured_mode="auto", base_url="https://api.cortensor.app/v1/chat/completions")` matches `path.endswith("/completions")` and misclassifies it as **`cortensor_completion`** instead of `openai_chat`.
- `_resolve_completion_url("http://127.0.0.1:8080/api/v2/chat/completions")` returns `.../chat/completions` unchanged because it ends with `/completions`.

### 2. `empty_result_max_attempts <= 0` crashes with unhandled `AssertionError`
Line 84 parses `empty_result_max_attempts` with `_as_int(...)` instead of `self._resolve_positive_int(...)`. Passing `empty_result_max_attempts: 0` skips the `while attempt < empty_result_max_attempts:` loop completely and hits `assert parsed is not None` at line 198, raising a raw `AssertionError` instead of running 1 attempt or raising a typed `LLMCtlError`.

### 3. Exhausted empty-response retries bypass `trace_id` / `attempts` enhanced error (dead code)
In `complete()` (lines 143–196), when `EMPTY_PAYLOAD` or `EMPTY_URN_CONTENT` occurs on the final attempt (`attempt == empty_result_max_attempts`) in `openai_chat` mode, `attempt < empty_result_max_attempts` evaluates `False` and line 183 immediately executes bare `raise`. As a result, lines 185–196 (`"(provider empty response after N attempts, trace_id=...)"` with `details["trace_id"]` and `details["attempts"]`) are unreachable dead code.

## Minimal Reproduction
```python
from openminion.modules.llm.providers.cortensor.adapter import CortensorProvider
from openminion.modules.llm.schemas import LLMRequest, Message
from openminion.modules.llm.errors import LLMCtlError

p = CortensorProvider()
url = "https://api.cortensor.app/v1/chat/completions"

# 1. URL mangling & mode misclassification
assert p._resolve_openai_chat_url(url) == "https://api.cortensor.app/v1/chat/chat/completions"
assert p._resolve_api_mode(configured_mode="auto", base_url=url) == "cortensor_completion"

# 2. AssertionError crash on empty_result_max_attempts=0
req = LLMRequest(messages=[Message(role="user", content="ping")])
try:
    p.complete(req, {"api_mode": "openai_chat", "empty_result_max_attempts": 0})
except AssertionError:
    print("Reproduced: unhandled AssertionError")

# 3. Dead code skipping trace_id & attempts on exhausted retries
p._complete_via_openai_chat_mode = lambda **kw: {"choices": [{"message": {"content": ""}}]}
try:
    p.complete(req, {"api_mode": "openai_chat", "empty_result_max_attempts": 2, "empty_result_backoff_ms": 1})
except LLMCtlError as exc:
    print("details keys:", sorted(exc.details.keys()))  # ['retryable'] — missing trace_id & attempts!
```

## Proposed Fix
1. Check `/chat/completions` **before** `/completions` in `_resolve_api_mode`, `_resolve_openai_chat_url`, and `_resolve_completion_url`.
2. Parse `empty_result_max_attempts` with `self._resolve_positive_int(..., default_value=self._DEFAULT_EMPTY_RESULT_MAX_ATTEMPTS)`.
3. On final-attempt `EMPTY_PAYLOAD`/`EMPTY_URN_CONTENT` in `openai_chat` mode, record `last_error = exc` and `break` so the enhanced error with `trace_id` and `attempts` is raised as intended.

*(I have a minimal surgical patch + unit tests ready to submit as a PR once confirmed in scope!)*
