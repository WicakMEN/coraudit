"""Deterministic Cortensor probes, PoI consensus math, config linter, and SDK bug repros."""

from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import httpx

from .models import (
    ConfigHazard,
    ConfigInspectionReport,
    EndpointProbeResult,
    PoIConsensusReport,
    UpstreamBugEvidence,
)

_TOKEN_RE = re.compile(r"[a-z0-9_.-]+")


def _normalize_tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


def _jaccard_similarity(a: str, b: str) -> float:
    ta = _normalize_tokens(a)
    tb = _normalize_tokens(b)
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _canonical_response_text(payload: dict[str, Any]) -> str:
    choices = payload.get("choices")
    if isinstance(choices, list) and choices and isinstance(choices[0], dict):
        first = choices[0]
        msg = first.get("message")
        if isinstance(msg, dict):
            content = msg.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
        for key in ("text", "output_text"):
            val = first.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    for key in ("output_text", "text", "response"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _detect_cortensor_signals(
    http_status: int | None, payload: Any, headers: httpx.Headers | None
) -> list[str]:
    signals: list[str] = []
    if headers is not None and not headers.get("x-request-id"):
        signals.append("missing_x_request_id")
    if http_status == 502:
        signals.append("http_502_router_error")
    if http_status == 422:
        signals.append("http_422_validation")
    raw = json.dumps(payload, default=str).lower() if payload is not None else ""
    if "router_v4_correlation_mismatch" in raw:
        signals.append("router_v4_correlation_mismatch")
    if "urn:blob" in raw or "offchain result" in raw or "off-chain result" in raw:
        signals.append("offchain_urn_result")
    if '"status": "pending"' in raw or '"status": "queued"' in raw:
        signals.append("async_result_pending")
    return signals


def resolve_safe_probe_url(
    base_url: str, mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"]
) -> str:
    """Resolve endpoint URL safely without OpenMinion 0.1.25's /chat/chat/completions bug."""

    trimmed = base_url.strip().rstrip("/")
    lower = trimmed.lower()
    if mode == "cortensor_router":
        if lower.endswith("/chat/completions"):
            trimmed = trimmed[: -len("/chat/completions")]
        if trimmed.lower().endswith("/completions"):
            return trimmed
        return f"{trimmed}/completions"
    # cortensor_portal or openai_chat
    if lower.endswith("/chat/completions"):
        return trimmed
    if lower.endswith("/completions"):
        trimmed = trimmed[: -len("/completions")]
    return f"{trimmed}/chat/completions"


def run_endpoint_probe(
    *,
    base_url: str,
    mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"] = "openai_chat",
    model: str = "oss-20b",
    prompt: str = "Reply with ONLY the word READY.",
    api_key: str = "",
    session_id: int = 1,
    timeout_seconds: float = 20.0,
) -> EndpointProbeResult:
    """Execute one serial bounded HTTP probe against Cortensor Portal/Router or OpenAI-compatible API."""

    resolved_url = resolve_safe_probe_url(base_url, mode)
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "coraudit/0.1.0",
    }
    if api_key.strip():
        headers["Authorization"] = f"Bearer {api_key.strip()}"

    if mode == "cortensor_router":
        body: dict[str, Any] = {
            "model": model,
            "session_id": int(session_id),
            "prompt": f"user: {prompt}\n\nassistant:",
            "max_tokens": 128,
            "temperature": 0.0,
            "stream": False,
            "prompt_type": 1,
            "timeout": int(max(10, timeout_seconds)),
        }
    else:
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": "Answer concisely and deterministically."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 128,
            "temperature": 0.0,
        }

    started = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            resp = client.post(resolved_url, json=body, headers=headers)
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        request_id = resp.headers.get("x-request-id") or resp.headers.get("x-correlation-id")
        try:
            data: Any = resp.json()
        except Exception:
            data = {"raw": resp.text[:400]}
        signals = _detect_cortensor_signals(resp.status_code, data, resp.headers)

        if resp.status_code >= 400:
            err_msg = ""
            if isinstance(data, dict):
                err = data.get("error")
                if isinstance(err, dict):
                    err_msg = str(err.get("message") or err.get("code") or "")
                elif isinstance(err, str):
                    err_msg = err
                else:
                    err_msg = str(data.get("message") or data.get("raw") or "")
            return EndpointProbeResult(
                target_url=base_url,
                resolved_url=resolved_url,
                mode=mode,
                model=model,
                ok=False,
                http_status=resp.status_code,
                latency_ms=latency_ms,
                request_id=request_id,
                error_code=f"HTTP_{resp.status_code}",
                error_message=err_msg or f"Endpoint returned HTTP {resp.status_code}",
                cortensor_signals=signals,
            )

        text = _canonical_response_text(data) if isinstance(data, dict) else ""
        if not text:
            signals.append("empty_payload")
            return EndpointProbeResult(
                target_url=base_url,
                resolved_url=resolved_url,
                mode=mode,
                model=model,
                ok=False,
                http_status=resp.status_code,
                latency_ms=latency_ms,
                request_id=request_id,
                error_code="EMPTY_PAYLOAD",
                error_message="200 OK received but response contained no text or tool calls",
                cortensor_signals=signals,
            )

        return EndpointProbeResult(
            target_url=base_url,
            resolved_url=resolved_url,
            mode=mode,
            model=model,
            ok=True,
            http_status=resp.status_code,
            latency_ms=latency_ms,
            request_id=request_id,
            response_text=text,
            cortensor_signals=signals,
        )
    except httpx.TimeoutException as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return EndpointProbeResult(
            target_url=base_url,
            resolved_url=resolved_url,
            mode=mode,
            model=model,
            ok=False,
            latency_ms=latency_ms,
            error_code="TIMEOUT",
            error_message=str(exc) or "Probe timed out",
            cortensor_signals=["transport_timeout"],
        )
    except httpx.HTTPError as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return EndpointProbeResult(
            target_url=base_url,
            resolved_url=resolved_url,
            mode=mode,
            model=model,
            ok=False,
            latency_ms=latency_ms,
            error_code="CONNECTION_ERROR",
            error_message=str(exc),
            cortensor_signals=["connection_refused_or_unreachable"],
        )


def compute_poi_consensus(probes: list[EndpointProbeResult]) -> PoIConsensusReport:
    """Compute deterministic PoI agreement score, latency percentiles, and SHA-256 evidence hash."""

    total = len(probes)
    successful = [p for p in probes if p.ok and p.response_text.strip()]
    latencies = [p.latency_ms for p in probes if p.latency_ms >= 0]

    if latencies:
        sorted_lat = sorted(latencies)
        median_lat = round(statistics.median(sorted_lat), 2)
        p95_idx = min(len(sorted_lat) - 1, max(0, math.ceil(0.95 * len(sorted_lat)) - 1))
        p95_lat = round(sorted_lat[p95_idx], 2)
        jitter = round(sorted_lat[-1] - sorted_lat[0], 2)
    else:
        median_lat = p95_lat = jitter = 0.0

    texts = [p.response_text.strip() for p in successful]
    notes: list[str] = []

    if not successful:
        agreement = 0.0
        exact_ratio = 0.0
        consensus_answer = ""
        status: Literal["healthy", "degraded", "unhealthy"] = "unhealthy"
        notes.append("Zero successful non-empty inference responses collected.")
    else:
        # Pairwise Jaccard similarity across successful responses, penalized by failure rate
        if len(texts) == 1:
            raw_similarity = 1.0
            exact_ratio = 1.0
            consensus_answer = texts[0]
            notes.append("Single successful sample; run >=2 serial probes for full PoI consensus.")
        else:
            pair_scores: list[float] = []
            for i in range(len(texts)):
                for j in range(i + 1, len(texts)):
                    pair_scores.append(_jaccard_similarity(texts[i], texts[j]))
            raw_similarity = sum(pair_scores) / len(pair_scores)
            normalized_counts: dict[str, int] = {}
            original_by_norm: dict[str, str] = {}
            for t in texts:
                key = " ".join(t.lower().split())
                normalized_counts[key] = normalized_counts.get(key, 0) + 1
                original_by_norm.setdefault(key, t)
            top_norm, top_count = max(normalized_counts.items(), key=lambda kv: kv[1])
            exact_ratio = top_count / len(texts)
            consensus_answer = original_by_norm[top_norm]

        success_rate = len(successful) / max(1, total)
        agreement = round(max(0.0, min(1.0, raw_similarity * success_rate)), 4)
        exact_ratio = round(exact_ratio * success_rate, 4)

        all_signals = {sig for p in probes for sig in p.cortensor_signals}
        if "router_v4_correlation_mismatch" in all_signals:
            notes.append(
                "Detected router_v4_correlation_mismatch (502): enforce serial session dispatch."
            )
        if "empty_payload" in all_signals:
            notes.append("Observed EMPTY_PAYLOAD from target; check miner completion stability.")
        if "missing_x_request_id" in all_signals:
            notes.append("Target omitted X-Request-ID header on one or more responses.")

        if agreement >= 0.75 and len(successful) == total:
            status = "healthy"
        elif agreement >= 0.45 and len(successful) > 0:
            status = "degraded"
        else:
            status = "unhealthy"

    digest_material = json.dumps(
        {
            "samples": [
                {
                    "resolved_url": p.resolved_url,
                    "ok": p.ok,
                    "http_status": p.http_status,
                    "request_id": p.request_id,
                    "text": p.response_text,
                    "error_code": p.error_code,
                }
                for p in probes
            ],
            "agreement_score": agreement,
        },
        sort_keys=True,
    )
    evidence_sha256 = hashlib.sha256(digest_material.encode("utf-8")).hexdigest()

    return PoIConsensusReport(
        sample_count=total,
        successful_samples=len(successful),
        agreement_score=agreement,
        exact_match_ratio=exact_ratio,
        median_latency_ms=median_lat,
        p95_latency_ms=p95_lat,
        latency_jitter_ms=jitter,
        consensus_answer=consensus_answer,
        status=status,
        evidence_sha256=evidence_sha256,
        notes=notes,
    )


def inspect_config_file(config_path: Path) -> ConfigInspectionReport:
    """Audit an OpenMinion agents.json file for Cortensor & SDK 0.1 hazards."""

    resolved = config_path.expanduser().resolve()
    if not resolved.exists():
        return ConfigInspectionReport(
            config_path=str(resolved),
            valid_json=False,
            healthy=False,
            hazards=[
                ConfigHazard(
                    severity="critical",
                    code="CONFIG_NOT_FOUND",
                    field_path="$",
                    message=f"Config file not found: {resolved}",
                )
            ],
        )

    try:
        raw = json.loads(resolved.read_text(encoding="utf-8"))
    except Exception as exc:
        return ConfigInspectionReport(
            config_path=str(resolved),
            valid_json=False,
            healthy=False,
            hazards=[
                ConfigHazard(
                    severity="critical",
                    code="INVALID_JSON",
                    field_path="$",
                    message=f"Could not parse JSON: {exc}",
                )
            ],
        )

    if not isinstance(raw, dict):
        return ConfigInspectionReport(
            config_path=str(resolved),
            valid_json=False,
            healthy=False,
            hazards=[
                ConfigHazard(
                    severity="critical",
                    code="ROOT_NOT_OBJECT",
                    field_path="$",
                    message="Root JSON value must be an object.",
                )
            ],
        )

    providers = raw.get("providers") if isinstance(raw.get("providers"), dict) else {}
    agents = raw.get("agents") if isinstance(raw.get("agents"), dict) else {}
    runtime_cfg = raw.get("runtime") if isinstance(raw.get("runtime"), dict) else {}
    hazards: list[ConfigHazard] = []

    cortensor_cfg = providers.get("cortensor")
    if isinstance(cortensor_cfg, dict):
        base_url = str(cortensor_cfg.get("base_url") or "")
        path_lower = urlparse(base_url).path.rstrip("/").lower()
        api_mode = str(cortensor_cfg.get("api_mode") or "auto").strip().lower()
        if path_lower.endswith("/chat/completions"):
            fixed_base = base_url.rstrip("/")[: -len("/chat/completions")]
            hazards.append(
                ConfigHazard(
                    severity="critical",
                    code="CORTENSOR_DOUBLE_CHAT_URL_BUG",
                    field_path="providers.cortensor.base_url",
                    message=(
                        "OpenMinion 0.1.25 CortensorProvider mangles base_url ending in "
                        "'/chat/completions' into '/chat/chat/completions' and misroutes "
                        "api_mode='auto' to cortensor_completion. Strip '/chat/completions'."
                    ),
                    suggested_patch={"providers": {"cortensor": {"base_url": fixed_base}}},
                )
            )
        if "empty_result_max_attempts" in cortensor_cfg:
            try:
                attempts_val = int(cortensor_cfg["empty_result_max_attempts"])
            except (TypeError, ValueError):
                attempts_val = 0
            if attempts_val <= 0:
                hazards.append(
                    ConfigHazard(
                        severity="critical",
                        code="CORTENSOR_ZERO_ATTEMPTS_CRASH",
                        field_path="providers.cortensor.empty_result_max_attempts",
                        message=(
                            "OpenMinion 0.1.25 CortensorProvider crashes with unhandled "
                            "AssertionError when empty_result_max_attempts <= 0. Set >= 1."
                        ),
                        suggested_patch={
                            "providers": {"cortensor": {"empty_result_max_attempts": 3}}
                        },
                    )
                )
        parallel = cortensor_cfg.get("session_parallel_requests")
        if isinstance(parallel, int) and parallel > 1:
            hazards.append(
                ConfigHazard(
                    severity="warning",
                    code="CORTENSOR_PARALLEL_SESSION_CONTENTION",
                    field_path="providers.cortensor.session_parallel_requests",
                    message=(
                        "Parallel requests on one Cortensor session can trigger "
                        "502 router_v4_correlation_mismatch. Use session_parallel_requests=1."
                    ),
                    suggested_patch={
                        "providers": {"cortensor": {"session_parallel_requests": 1}}
                    },
                )
            )
        if api_mode == "cortensor_completion" and not cortensor_cfg.get("session_id"):
            hazards.append(
                ConfigHazard(
                    severity="critical",
                    code="CORTENSOR_MISSING_SESSION_ID",
                    field_path="providers.cortensor.session_id",
                    message="cortensor_completion mode requires a positive integer session_id.",
                    suggested_patch={"providers": {"cortensor": {"session_id": 1}}},
                )
            )

    # Check Cortensor Portal via OpenAI-compatible provider
    openai_cfg = providers.get("openai")
    if isinstance(openai_cfg, dict):
        oai_url = str(openai_cfg.get("base_url") or "")
        if "api.cortensor.app" in oai_url.lower():
            timeout_val = openai_cfg.get("timeout_seconds", 60)
            if isinstance(timeout_val, (int, float)) and timeout_val < 180:
                hazards.append(
                    ConfigHazard(
                        severity="warning",
                        code="CORTENSOR_PORTAL_LOW_TIMEOUT",
                        field_path="providers.openai.timeout_seconds",
                        message=(
                            "Cortensor Portal recommends timeout_seconds >= 480 due to "
                            "decentralized miner routing latency."
                        ),
                        suggested_patch={"providers": {"openai": {"timeout_seconds": 480}}},
                    )
                )
            retries = runtime_cfg.get("provider_retry_max_attempts", 3)
            if isinstance(retries, int) and retries > 1:
                hazards.append(
                    ConfigHazard(
                        severity="info",
                        code="CORTENSOR_PORTAL_NON_IDEMPOTENT_RETRIES",
                        field_path="runtime.provider_retry_max_attempts",
                        message=(
                            "Cortensor Portal submissions are not yet idempotent; OpenMinion "
                            "disables bridge retries automatically, and setting "
                            "provider_retry_max_attempts=1 makes intent explicit."
                        ),
                        suggested_patch={"runtime": {"provider_retry_max_attempts": 1}},
                    )
                )

    # Check for accidentally hardcoded API keys
    for prov_name, prov_body in providers.items():
        if isinstance(prov_body, dict):
            key_val = str(prov_body.get("api_key") or "").strip()
            if key_val and not key_val.startswith("coraudit-local-mock"):
                hazards.append(
                    ConfigHazard(
                        severity="warning",
                        code="HARDCODED_PROVIDER_API_KEY",
                        field_path=f"providers.{prov_name}.api_key",
                        message=(
                            f"Inline api_key detected in providers.{prov_name}; prefer "
                            "api_key_env so secrets are never committed."
                        ),
                    )
                )

    action_policy = raw.get("action_policy")
    if isinstance(action_policy, dict) and action_policy.get("mode") == "bypass":
        hazards.append(
            ConfigHazard(
                severity="warning",
                code="ACTION_POLICY_BYPASS_GLOBAL",
                field_path="action_policy.mode",
                message=(
                    "Global action_policy.mode='bypass' skips write confirmations. "
                    "Prefer mode='auto' with allow_read_only_without_prompt=true."
                ),
                suggested_patch={"action_policy": {"mode": "auto"}},
            )
        )

    has_critical = any(h.severity == "critical" for h in hazards)
    return ConfigInspectionReport(
        config_path=str(resolved),
        valid_json=True,
        provider_profiles=sorted(providers.keys()),
        agent_profiles=sorted(agents.keys()),
        hazards=hazards,
        healthy=not has_critical,
    )


def reproduce_upstream_openminion_bugs() -> list[UpstreamBugEvidence]:
    """Deterministically reproduce all 4 verified upstream bugs on installed OpenMinion 0.1.25."""

    from openminion.modules.llm.errors import LLMCtlError
    from openminion.modules.llm.providers.cortensor.adapter import CortensorProvider
    from openminion.modules.llm.schemas import LLMRequest, Message

    bugs: list[UpstreamBugEvidence] = []

    # Bug 1: sessctl crashes without optional web3 extra
    sessctl_proc = subprocess.run(
        [sys.executable, "-m", "openminion.modules.session.cli", "--help"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    web3_missing_crash = (
        sessctl_proc.returncode != 0 and "No module named 'web3'" in sessctl_proc.stderr
    )
    bugs.append(
        UpstreamBugEvidence(
            bug_id="OM-BUG-01",
            title="sessctl CLI crashes at import time without optional [blockchain] extra (web3)",
            component="openminion.modules.session.cli / openminion.tools.blockchain",
            severity="high",
            reproduced=web3_missing_crash,
            expected="sessctl --help exits with code 0 on a default `pip install openminion` install.",
            actual=(
                "ModuleNotFoundError: No module named 'web3' raised via eager "
                "tools/blockchain/__init__.py -> registrar -> plugin -> resolution import."
                if web3_missing_crash
                else f"returncode={sessctl_proc.returncode} (web3 installed or patched)"
            ),
            file_reference="src/openminion/modules/session/cli.py:32 -> src/openminion/tools/blockchain/__init__.py:1",
        )
    )

    # Bug 2: CortensorProvider URL normalization mangles /chat/completions -> /chat/chat/completions
    provider = CortensorProvider()
    chat_url = "https://api.cortensor.app/v1/chat/completions"
    resolved_chat = provider._resolve_openai_chat_url(chat_url)
    resolved_mode = provider._resolve_api_mode(configured_mode="auto", base_url=chat_url)
    url_bug = resolved_chat.endswith("/chat/chat/completions") or resolved_mode != "openai_chat"
    bugs.append(
        UpstreamBugEvidence(
            bug_id="OM-BUG-02",
            title="CortensorProvider mangles /v1/chat/completions into /v1/chat/chat/completions & misroutes auto mode",
            component="openminion.modules.llm.providers.cortensor.adapter",
            severity="high",
            reproduced=url_bug,
            expected=(
                "_resolve_openai_chat_url returns 'https://api.cortensor.app/v1/chat/completions' "
                "and _resolve_api_mode('auto', ...) returns 'openai_chat'."
            ),
            actual=f"_resolve_openai_chat_url -> {resolved_chat!r}; _resolve_api_mode -> {resolved_mode!r}",
            file_reference="src/openminion/modules/llm/providers/cortensor/adapter.py:818-845",
        )
    )

    # Bug 3: CortensorProvider crashes with AssertionError when empty_result_max_attempts <= 0
    req = LLMRequest(messages=[Message(role="user", content="ping")])
    crash_actual = ""
    crash_repro = False
    try:
        provider.complete(req, {"api_mode": "openai_chat", "empty_result_max_attempts": 0})
    except AssertionError:
        crash_repro = True
        crash_actual = "Unhandled AssertionError raised at `assert parsed is not None`"
    except Exception as exc:
        crash_actual = f"{type(exc).__name__}: {exc}"
    bugs.append(
        UpstreamBugEvidence(
            bug_id="OM-BUG-03",
            title="CortensorProvider.complete() crashes with unhandled AssertionError when empty_result_max_attempts <= 0",
            component="openminion.modules.llm.providers.cortensor.adapter",
            severity="medium",
            reproduced=crash_repro,
            expected="Clamp empty_result_max_attempts to >= 1 via _resolve_positive_int or raise typed LLMCtlError.",
            actual=crash_actual,
            file_reference="src/openminion/modules/llm/providers/cortensor/adapter.py:84-87,112-198",
        )
    )

    # Bug 4: CortensorProvider retry-exhaustion telemetry (trace_id / attempts) is dead code
    provider2 = CortensorProvider()
    provider2._complete_via_openai_chat_mode = (  # type: ignore[method-assign]
        lambda **kwargs: {"choices": [{"message": {"content": ""}}]}
    )
    dead_code_repro = False
    dead_code_actual = ""
    try:
        provider2.complete(
            req,
            {
                "api_mode": "openai_chat",
                "empty_result_max_attempts": 2,
                "empty_result_backoff_ms": 1,
                "empty_result_max_backoff_ms": 1,
            },
        )
    except LLMCtlError as exc:
        has_trace = "trace_id" in exc.details and "attempts" in exc.details
        dead_code_repro = not has_trace
        dead_code_actual = (
            f"code={exc.code}, message={exc.message!r}, details_keys={sorted(exc.details.keys())}"
        )
    bugs.append(
        UpstreamBugEvidence(
            bug_id="OM-BUG-04",
            title="CortensorProvider exhausted empty-response retries bypass enhanced error message, trace_id, and attempts",
            component="openminion.modules.llm.providers.cortensor.adapter",
            severity="medium",
            reproduced=dead_code_repro,
            expected=(
                "Exhausted retries raise LLMCtlError with '(provider empty response after N attempts, trace_id=...)' "
                "and details containing 'trace_id' and 'attempts'."
            ),
            actual=dead_code_actual,
            file_reference="src/openminion/modules/llm/providers/cortensor/adapter.py:143-196",
        )
    )

    return bugs
