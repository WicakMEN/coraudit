"""OpenMinion @tool definitions for CorAudit with explicit read/write/dangerous risk tiers."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

from openminion import tool

from .diagnostics import compute_poi_consensus, inspect_config_file, run_endpoint_probe
from .ledger import AuditLedger
from .models import EndpointProbeResult


def _deep_merge(target: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = dict(target)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def build_coraudit_tools(
    *,
    ledger: AuditLedger,
    reports_dir: Path,
    allowed_config_roots: list[Path] | None = None,
    default_api_key: str = "",
) -> dict[str, Any]:
    """Create bound OpenMinion @tool callables with clear read-only vs approval-gated boundaries."""

    safe_reports_dir = reports_dir.expanduser().resolve()
    safe_reports_dir.mkdir(parents=True, exist_ok=True)
    safe_config_roots = [p.expanduser().resolve() for p in (allowed_config_roots or [Path.cwd()])]

    @tool(
        name="probe_cortensor_endpoint",
        description=(
            "Send one serial bounded HTTP probe to a Cortensor Portal, Cortensor Router, "
            "or OpenAI-compatible inference endpoint and return latency, status, request_id, "
            "and Cortensor failure signals."
        ),
        min_scope="READ_ONLY",
        idempotent=True,
        tags=("cortensor", "diagnostics", "network"),
    )
    def probe_cortensor_endpoint(
        base_url: str,
        mode: str = "openai_chat",
        model: str = "oss-20b",
        prompt: str = "Reply with ONLY the word READY.",
        session_id: int = 1,
        timeout_seconds: float = 20.0,
    ) -> str:
        normalized_mode: Literal["cortensor_portal", "cortensor_router", "openai_chat"]
        if mode in {"cortensor_portal", "cortensor_router", "openai_chat"}:
            normalized_mode = mode  # type: ignore[assignment]
        else:
            normalized_mode = "openai_chat"
        api_key = (
            default_api_key
            or os.environ.get("CORTENSOR_API_KEY", "")
            or os.environ.get("GEMINI_API_KEY", "")
            or os.environ.get("GROQ_API_KEY", "")
            or os.environ.get("OPENROUTER_API_KEY", "")
            or os.environ.get("OPENAI_API_KEY", "")
        )
        result = run_endpoint_probe(
            base_url=base_url,
            mode=normalized_mode,
            model=model,
            prompt=prompt,
            api_key=api_key,
            session_id=session_id,
            timeout_seconds=timeout_seconds,
        )
        return result.model_dump_json()

    @tool(
        name="audit_poi_consensus",
        description=(
            "Compute deterministic Proof-of-Inference (PoI) agreement score, latency p50/p95/jitter, "
            "and SHA-256 evidence digest from a JSON array of EndpointProbeResult objects."
        ),
        min_scope="READ_ONLY",
        idempotent=True,
        tags=("cortensor", "poi", "consensus"),
    )
    def audit_poi_consensus(probes_json: str) -> str:
        raw_items = json.loads(probes_json)
        if not isinstance(raw_items, list):
            raise ValueError("probes_json must decode to a JSON array of probe results")
        probes = [EndpointProbeResult.model_validate(item) for item in raw_items]
        report = compute_poi_consensus(probes)
        return report.model_dump_json()

    @tool(
        name="inspect_openminion_config",
        description=(
            "Inspect an OpenMinion agents.json file for Cortensor adapter hazards "
            "(double /chat/chat/completions URL bug, empty_result_max_attempts <= 0 crash, "
            "parallel session contention, low Portal timeout, hardcoded secrets)."
        ),
        min_scope="READ_ONLY",
        idempotent=True,
        tags=("cortensor", "config", "diagnostics"),
    )
    def inspect_openminion_config(config_path: str) -> str:
        report = inspect_config_file(Path(config_path))
        return report.model_dump_json()

    @tool(
        name="read_audit_history",
        description=(
            "Read recent CorAudit runs from the local ledger for regression comparison "
            "by optional session_id or target."
        ),
        min_scope="READ_ONLY",
        idempotent=True,
        tags=("cortensor", "history"),
    )
    def read_audit_history(session_id: str = "", target: str = "", limit: int = 5) -> str:
        rows = ledger.list_runs(
            session_id=session_id.strip() or None,
            target=target.strip() or None,
            limit=limit,
        )
        return json.dumps({"count": len(rows), "runs": rows}, indent=2)

    @tool(
        name="write_diagnostic_report",
        description=(
            "Write a verified Markdown diagnostic report under the CorAudit reports directory. "
            "Policy-gated write tool: requires operator confirmation under OpenMinion default policy."
        ),
        tags=("cortensor", "report", "write"),
    )
    def write_diagnostic_report(filename: str, markdown_content: str) -> str:
        clean_name = Path(filename).name
        if not clean_name.endswith(".md"):
            clean_name = f"{clean_name}.md"
        destination = (safe_reports_dir / clean_name).resolve()
        if safe_reports_dir not in destination.parents:
            raise ValueError("Report path escapes reports directory")
        destination.write_text(markdown_content, encoding="utf-8")
        return json.dumps(
            {
                "written": True,
                "path": str(destination),
                "bytes": destination.stat().st_size,
            }
        )

    @tool(
        name="apply_config_patch",
        description=(
            "Apply a JSON patch to an OpenMinion agents.json file after creating a .bak backup. "
            "Marked dangerous=True so OpenMinion enforces explicit operator approval."
        ),
        dangerous=True,
        tags=("cortensor", "config", "remediation"),
    )
    def apply_config_patch(config_path: str, patch_json: str) -> str:
        target_path = Path(config_path).expanduser().resolve()
        allowed = any(
            root == target_path or root in target_path.parents for root in safe_config_roots
        )
        if not allowed:
            raise PermissionError(
                f"Refusing to patch {target_path}: outside allowed workspace roots"
            )
        if not target_path.exists():
            raise FileNotFoundError(f"Config file not found: {target_path}")
        patch_data = json.loads(patch_json)
        if not isinstance(patch_data, dict):
            raise ValueError("patch_json must decode to a JSON object")
        current = json.loads(target_path.read_text(encoding="utf-8"))
        backup_path = target_path.with_suffix(target_path.suffix + ".bak")
        backup_path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
        updated = _deep_merge(current, patch_data)
        target_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
        return json.dumps(
            {
                "patched": True,
                "path": str(target_path),
                "backup_path": str(backup_path),
            }
        )

    return {
        "probe_cortensor_endpoint": probe_cortensor_endpoint,
        "audit_poi_consensus": audit_poi_consensus,
        "inspect_openminion_config": inspect_openminion_config,
        "read_audit_history": read_audit_history,
        "write_diagnostic_report": write_diagnostic_report,
        "apply_config_patch": apply_config_patch,
        "read_only": [
            probe_cortensor_endpoint,
            audit_poi_consensus,
            inspect_openminion_config,
            read_audit_history,
        ],
        "all": [
            probe_cortensor_endpoint,
            audit_poi_consensus,
            inspect_openminion_config,
            read_audit_history,
            write_diagnostic_report,
            apply_config_patch,
        ],
    }
