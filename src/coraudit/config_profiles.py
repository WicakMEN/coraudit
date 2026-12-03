"""Portable, secret-free OpenMinion 0.1 configuration profiles for CorAudit."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

SUPPORTED_PROFILES = (
    "cortensor-portal",
    "cortensor-router",
    "gemini",
    "groq",
    "openrouter",
    "openai",
    "ollama",
    "mock-cortensor",
    "echo",
)


def build_openminion_config(
    profile: str,
    *,
    storage_db_path: Path | None = None,
    model_override: str | None = None,
    base_url_override: str | None = None,
    api_key_override: str | None = None,
    cortensor_session_id: int = 1,
    action_policy_mode: str = "auto",
) -> dict[str, Any]:
    """Build a valid OpenMinion 0.1 agents.json dict without embedding real secrets."""

    normalized = profile.strip().lower()
    if normalized not in SUPPORTED_PROFILES:
        choices = ", ".join(SUPPORTED_PROFILES)
        raise ValueError(f"Unsupported profile {profile!r}. Choose one of: {choices}")

    agent_provider = "openai"
    providers: dict[str, Any] = {}

    if normalized == "cortensor-portal":
        agent_provider = "openai"
        providers["openai"] = {
            "api_key": api_key_override or "",
            "api_key_env": "CORTENSOR_API_KEY",
            "base_url": base_url_override or "https://api.cortensor.app/v1",
            "model": model_override or "oss-20b",
            "temperature": 0.1,
            "timeout_seconds": 480,
            "tool_call_strategy": "native",
            "http_connection_reuse_enabled": True,
            "provider_identity": {"service_vendor": "cortensor"},
        }
    elif normalized == "cortensor-router":
        agent_provider = "cortensor"
        providers["cortensor"] = {
            "api_key": api_key_override or "",
            "api_key_env": "CORTENSOR_API_KEY",
            "api_mode": "cortensor_completion",
            "base_url": base_url_override or "http://127.0.0.1:8080/api/v2/completions",
            "model": model_override or "gpt-oss-20b",
            "session_id": int(cortensor_session_id),
            "session_pool": "auto",
            "session_parallel_requests": 1,
            "session_retry_rounds": 1,
            "result_wait_attempts": 3,
            "result_wait_interval_seconds": 1.0,
            "precommit_timeout_seconds": 180,
            "timeout_seconds": 420,
            "max_tokens": 4096,
            "temperature": 0.1,
            "tool_call_strategy": "hybrid",
            "privacy_level": "high",
            "http_connection_reuse_enabled": True,
        }
    elif normalized == "gemini":
        agent_provider = "openai"
        providers["openai"] = {
            "api_key": api_key_override or "",
            "api_key_env": "GEMINI_API_KEY",
            "base_url": base_url_override
            or "https://generativelanguage.googleapis.com/v1beta/openai/",
            "model": model_override or "gemini-2.5-flash",
            "temperature": 0.1,
            "timeout_seconds": 90,
            "tool_call_strategy": "native",
            "http_connection_reuse_enabled": True,
        }
    elif normalized == "groq":
        agent_provider = "groq"
        providers["groq"] = {
            "api_key": api_key_override or "",
            "api_key_env": "GROQ_API_KEY",
            "base_url": base_url_override or "https://api.groq.com/openai/v1",
            "model": model_override or "llama-3.3-70b-versatile",
            "temperature": 0.1,
            "timeout_seconds": 90,
            "tool_call_strategy": "native",
            "http_connection_reuse_enabled": True,
        }
    elif normalized == "openrouter":
        agent_provider = "openrouter"
        providers["openrouter"] = {
            "api_key": api_key_override or "",
            "api_key_env": "OPENROUTER_API_KEY",
            "base_url": base_url_override or "https://openrouter.ai/api/v1",
            "model": model_override or "openai/gpt-4.1-mini",
            "max_tokens": 2048,
            "temperature": 0.1,
            "timeout_seconds": 90,
            "tool_call_strategy": "native",
            "http_connection_reuse_enabled": True,
        }
    elif normalized == "openai":
        agent_provider = "openai"
        providers["openai"] = {
            "api_key": api_key_override or "",
            "api_key_env": "OPENAI_API_KEY",
            "base_url": base_url_override or "https://api.openai.com/v1",
            "model": model_override or "gpt-4.1-mini",
            "temperature": 0.1,
            "timeout_seconds": 90,
            "tool_call_strategy": "native",
            "http_connection_reuse_enabled": True,
        }
    elif normalized == "ollama":
        agent_provider = "ollama"
        providers["ollama"] = {
            "api_key": "",
            "api_key_env": "OLLAMA_API_KEY",
            "base_url": base_url_override or "http://127.0.0.1:11434",
            "model": model_override or "llama3.1",
            "temperature": 0.1,
            "timeout_seconds": 120,
            "tool_call_strategy": "fallback",
            "http_connection_reuse_enabled": True,
        }
    elif normalized == "mock-cortensor":
        agent_provider = "openai"
        providers["openai"] = {
            "api_key": api_key_override or "coraudit-local-mock-token",
            "api_key_env": "CORAUDIT_MOCK_KEY",
            "base_url": base_url_override or "http://127.0.0.1:8080/v1",
            "model": model_override or "cortensor-gemma4-sim",
            "temperature": 0.0,
            "timeout_seconds": 30,
            "tool_call_strategy": "native",
            "http_connection_reuse_enabled": True,
        }
    else:  # echo
        agent_provider = "echo"

    config: dict[str, Any] = {
        "default_agent": "coraudit",
        "action_policy": {
            "allow_read_only_without_prompt": True,
            "default_action": "require_confirm",
            "mode": action_policy_mode,
            "rules": [],
        },
        "agents": {
            "coraudit": {
                "default_channel": "console",
                "name": "coraudit",
                "provider": agent_provider,
                "role": "Cortensor Router/Portal Doctor & PoI Consensus Auditor",
                "system_prompt": (
                    "You are CorAudit, an evidence-first Cortensor Router/Portal Doctor "
                    "built on the OpenMinion 0.1 SDK. Always gather bounded read-only "
                    "observations before making claims or requesting write approvals."
                ),
            },
            "remediation_engineer": {
                "default_channel": "console",
                "name": "remediation_engineer",
                "provider": agent_provider,
                "role": "Cortensor Configuration Remediation Specialist",
                "system_prompt": (
                    "You are the CorAudit Remediation Engineer. Propose minimal, safe "
                    "configuration fixes for Cortensor/OpenMinion agents.json hazards "
                    "and only invoke apply_config_patch when explicitly approved."
                ),
            },
        },
        "enabled_channels": ["console"],
        "providers": providers,
        "runtime": {
            "agent_loop_max_steps": 16,
            "brain_turn_timeout_seconds": 120,
            "chat_turn_timeout_seconds": 90.0,
            "demo_mode": normalized == "echo",
            "log_level": "WARNING",
            "memory_enabled": True,
            "memory_provider": "memory_v2",
            "process_mode": "in_process",
            "provider_retry_max_attempts": 1 if normalized == "cortensor-portal" else 2,
            "session_archive_enabled": True,
            "telemetry_enabled": True,
        },
    }

    if storage_db_path is not None:
        config["storage"] = {
            "backend": "sqlite",
            "path": str(storage_db_path.resolve()),
        }

    return config


def load_local_dotenv(base_dir: Path | None = None) -> None:
    """Load KEY=VALUE entries from a local .env file into os.environ without overwriting existing vars."""

    env_path = ((base_dir or Path.cwd()).expanduser().resolve()) / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value and not os.environ.get(key):
            os.environ[key] = value


def detect_best_live_profile() -> tuple[str, str]:
    """Detect the highest-priority configured API key in the current environment."""

    load_local_dotenv()

    priority = [
        ("cortensor-portal", "CORTENSOR_API_KEY"),
        ("gemini", "GEMINI_API_KEY"),
        ("groq", "GROQ_API_KEY"),
        ("openrouter", "OPENROUTER_API_KEY"),
        ("openai", "OPENAI_API_KEY"),
    ]
    for profile, env_var in priority:
        if os.environ.get(env_var, "").strip():
            return profile, env_var
    return "echo", ""


def write_profile_config(config_path: Path, profile: str, **kwargs: Any) -> Path:
    """Write a generated OpenMinion agents.json config to disk."""

    config_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_openminion_config(profile, **kwargs)
    config_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return config_path
