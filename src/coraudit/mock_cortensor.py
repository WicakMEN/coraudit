"""Local Cortensor Portal & Router Simulator for deterministic offline & fault-injection testing."""

from __future__ import annotations

import json
import threading
import time
import uuid
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


def create_mock_cortensor_app(
    *,
    fault_mode: str = "healthy",
    simulated_latency_ms: int = 25,
) -> FastAPI:
    """Create a FastAPI app emulating Cortensor Portal (/v1/chat/completions) & Router (/api/v2/completions).

    Supported ``fault_mode`` values:
      - ``healthy``: consistent PoI responses + OpenAI tool-call orchestration support
      - ``offchain_pending_once``: Router returns URN pending on odd call, succeeds on retry
      - ``correlation_mismatch``: returns HTTP 502 router_v4_correlation_mismatch on 2nd call
      - ``empty_payload``: returns HTTP 200 with empty content (reproduces Cortensor EMPTY_PAYLOAD)
      - ``poi_drift``: alternates divergent outputs across serial probes to test PoI degradation
    """

    app = FastAPI(title="CorAudit Cortensor Portal & Router Simulator", version="0.1.0")
    state: dict[str, Any] = {
        "fault_mode": fault_mode,
        "latency_ms": max(0, int(simulated_latency_ms)),
        "router_calls": 0,
        "portal_calls": 0,
    }

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, **state}

    @app.post("/_fault")
    async def set_fault(request: Request) -> dict[str, Any]:
        body = await request.json()
        if "fault_mode" in body:
            state["fault_mode"] = str(body["fault_mode"])
        if "latency_ms" in body:
            state["latency_ms"] = max(0, int(body["latency_ms"]))
        state["router_calls"] = 0
        state["portal_calls"] = 0
        return {"ok": True, **state}

    @app.get("/v1/models")
    def list_models() -> dict[str, Any]:
        return {
            "object": "list",
            "data": [
                {"id": "cortensor-gemma4-sim", "object": "model", "owned_by": "cortensor-sim"},
                {"id": "oss-20b", "object": "model", "owned_by": "cortensor-sim"},
                {"id": "gpt-oss-20b", "object": "model", "owned_by": "cortensor-sim"},
            ],
        }

    @app.post("/api/v2/completions")
    async def router_completions(request: Request) -> JSONResponse:
        state["router_calls"] += 1
        call_num = state["router_calls"]
        if state["latency_ms"] > 0:
            time.sleep(state["latency_ms"] / 1000.0)
        body = await request.json()
        req_id = f"cor-rtr-{uuid.uuid4().hex[:10]}"
        model = str(body.get("model") or "gpt-oss-20b")
        mode = state["fault_mode"]

        if mode == "correlation_mismatch" and call_num % 2 == 0:
            return JSONResponse(
                status_code=502,
                headers={"X-Request-ID": req_id},
                content={
                    "error": {
                        "code": "router_error",
                        "message": "router_v4_correlation_mismatch: concurrent session dispatch collision",
                    }
                },
            )

        if mode == "offchain_pending_once" and call_num % 2 == 1:
            return JSONResponse(
                status_code=200,
                headers={"X-Request-ID": req_id},
                content={
                    "id": req_id,
                    "model": model,
                    "status": "pending",
                    "result_uri": f"urn:blob:cortensor:offchain-result-{call_num}",
                    "choices": [{"text": ""}],
                },
            )

        if mode == "empty_payload":
            return JSONResponse(
                status_code=200,
                headers={"X-Request-ID": req_id},
                content={"id": req_id, "model": model, "choices": [{"message": {"content": ""}}]},
            )

        if mode == "poi_drift":
            variants = [
                "READY: Cortensor router consensus verified at epoch 42.",
                "DEGRADED: Divergent miner response with mismatched nonce 991.",
                "UNKNOWN: Unverified token stream from fallback worker.",
            ]
            answer = variants[(call_num - 1) % len(variants)]
        else:
            answer = "READY: Cortensor router session healthy and deterministic."

        return JSONResponse(
            status_code=200,
            headers={"X-Request-ID": req_id},
            content={
                "id": req_id,
                "model": model,
                "session_id": body.get("session_id", 1),
                "choices": [{"index": 0, "text": answer, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 24, "completion_tokens": 12, "total_tokens": 36},
            },
        )

    @app.post("/v1/chat/completions")
    async def portal_chat_completions(request: Request) -> JSONResponse:
        state["portal_calls"] += 1
        call_num = state["portal_calls"]
        if state["latency_ms"] > 0:
            time.sleep(state["latency_ms"] / 1000.0)
        body = await request.json()
        req_id = f"cor-ptl-{uuid.uuid4().hex[:10]}"
        model = str(body.get("model") or "cortensor-gemma4-sim")
        messages = body.get("messages") or []
        tools = body.get("tools") or []
        mode = state["fault_mode"]

        if mode == "correlation_mismatch" and call_num % 2 == 0:
            return JSONResponse(
                status_code=502,
                headers={"X-Request-ID": req_id},
                content={
                    "error": {
                        "code": "router_error",
                        "message": "router_v4_correlation_mismatch on shared Portal session",
                    }
                },
            )

        if mode == "empty_payload":
            return JSONResponse(
                status_code=200,
                headers={"X-Request-ID": req_id},
                content={"id": req_id, "model": model, "choices": [{"message": {"content": ""}}]},
            )

        # Inspect conversation to act as a smart deterministic OpenAI-compatible model for tool tests
        tool_messages = [m for m in messages if m.get("role") == "tool"]
        user_messages = [m for m in messages if m.get("role") == "user"]
        last_user = str(user_messages[-1].get("content", "")) if user_messages else ""
        available_tool_names = [
            str(t.get("function", {}).get("name", ""))
            for t in tools
            if isinstance(t, dict)
        ]

        full_prompt = " ".join(str(m.get("content", "")) for m in messages).lower()

        # Handle OpenMinion internal ClosureJudgment structured-output prompts cleanly
        if (
            ("closure" in full_prompt or "next_action" in full_prompt)
            and "satisfied" in full_prompt
            and not tools
        ):
            content = json.dumps(
                {
                    "satisfied": True,
                    "reason": "Observed tool output satisfies the bounded diagnostic request.",
                    "next_action": "close",
                    "final_answer": "CorAudit completed the bounded diagnostic tool call and verified the observed evidence.",
                    "mutation_claimed": False,
                }
            )
            return _chat_text_response(req_id, model, content)

        # If prompt explicitly asks to synthesize an AuditVerdict JSON object, return it directly
        if "auditverdict" in full_prompt and "poi_agreement_score" in full_prompt and "evidence_sha256" in full_prompt:
            verdict = {
                "target": "http://127.0.0.1:8080/api/v2/completions",
                "status": "degraded" if mode == "poi_drift" else "healthy",
                "poi_agreement_score": 0.42 if mode == "poi_drift" else 1.0,
                "summary": (
                    "Serial probes completed via CorAudit OpenMinion runtime. "
                    "PoI consensus and configuration checks recorded with SHA-256 digest."
                ),
                "evidence_sha256": "a" * 64,
                "findings": [
                    "Cortensor endpoint responded with valid X-Request-ID correlation.",
                    f"Simulated fault mode: {mode}.",
                ],
                "recommendations": [
                    "Keep session_parallel_requests=1 to avoid router_v4_correlation_mismatch.",
                    "Strip trailing /chat/completions from providers.cortensor.base_url.",
                ],
            }
            return _chat_text_response(req_id, model, json.dumps(verdict))

        # If caller supplied tools and no tool results yet, invoke the most relevant tool once!
        if tools and not tool_messages:
            if "write_diagnostic_report" in available_tool_names and "write" in last_user.lower():
                import re

                match = re.search(r"filename=['\"]([^'\"]+)['\"]", last_user)
                fname = match.group(1) if match else "coraudit-latest.md"
                md_body = last_user.split("with content:\n", 1)[-1] if "with content:\n" in last_user else "# CorAudit Report\n\nStatus: healthy\n"
                tool_call = {
                    "id": f"call_{uuid.uuid4().hex[:8]}",
                    "type": "function",
                    "function": {
                        "name": "write_diagnostic_report",
                        "arguments": json.dumps(
                            {
                                "filename": fname,
                                "markdown_content": md_body,
                            }
                        ),
                    },
                }
                return _chat_tool_call_response(req_id, model, tool_call)
            if "transfer_to_remediation_engineer" in available_tool_names and (
                "remediat" in last_user.lower() or "handoff" in last_user.lower()
            ):
                tool_call = {
                    "id": f"call_{uuid.uuid4().hex[:8]}",
                    "type": "function",
                    "function": {
                        "name": "transfer_to_remediation_engineer",
                        "arguments": json.dumps(
                            {"message": "Inspect and suggest safe fixes for the Cortensor config."}
                        ),
                    },
                }
                return _chat_tool_call_response(req_id, model, tool_call)
            if "inspect_openminion_config" in available_tool_names and "config" in last_user.lower():
                target_cfg = "agents.json"
                for token in last_user.split():
                    cleaned = token.strip("`\"'.,;()[]")
                    if cleaned.endswith(".json"):
                        target_cfg = cleaned
                        break
                tool_call = {
                    "id": f"call_{uuid.uuid4().hex[:8]}",
                    "type": "function",
                    "function": {
                        "name": "inspect_openminion_config",
                        "arguments": json.dumps({"config_path": target_cfg}),
                    },
                }
                return _chat_tool_call_response(req_id, model, tool_call)

        if mode == "poi_drift":
            variants = [
                "READY: Miner cluster A confirmed consensus.",
                "DRIFT: Miner cluster B produced divergent tokens.",
                "STALE: Miner cluster C returned outdated epoch hash.",
            ]
            content = variants[(call_num - 1) % len(variants)]
        elif tool_messages:
            snippet = str(tool_messages[-1].get("content", ""))[:180]
            content = f"CorAudit verified tool evidence: {snippet}"
        else:
            content = "READY: Cortensor Portal endpoint deterministic and healthy."

        return _chat_text_response(req_id, model, content)

    return app


def _chat_text_response(req_id: str, model: str, content: str) -> JSONResponse:
    return JSONResponse(
        status_code=200,
        headers={"X-Request-ID": req_id},
        content={
            "id": req_id,
            "object": "chat.completion",
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 42, "completion_tokens": 28, "total_tokens": 70},
        },
    )


def _chat_tool_call_response(req_id: str, model: str, tool_call: dict[str, Any]) -> JSONResponse:
    return JSONResponse(
        status_code=200,
        headers={"X-Request-ID": req_id},
        content={
            "id": req_id,
            "object": "chat.completion",
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [tool_call],
                    },
                    "finish_reason": "tool_calls",
                }
            ],
            "usage": {"prompt_tokens": 48, "completion_tokens": 22, "total_tokens": 70},
        },
    )


class RunningMockCortensorServer:
    """Context manager running the local Cortensor Simulator in a background daemon thread."""

    def __init__(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        fault_mode: str = "healthy",
        simulated_latency_ms: int = 10,
    ) -> None:
        self.host = host
        self.port = port
        self.app = create_mock_cortensor_app(
            fault_mode=fault_mode,
            simulated_latency_ms=simulated_latency_ms,
        )
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self.actual_port: int = port

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.actual_port}"

    def start(self) -> "RunningMockCortensorServer":
        import socket

        if self.port == 0:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((self.host, 0))
                self.actual_port = s.getsockname()[1]
        else:
            self.actual_port = self.port

        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.actual_port,
            log_level="error",
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()

        deadline = time.monotonic() + 8.0
        while not self._server.started and time.monotonic() < deadline:
            time.sleep(0.05)
        return self

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=3.0)

    def __enter__(self) -> "RunningMockCortensorServer":
        return self.start()

    def __exit__(self, *args: object) -> None:
        self.stop()
