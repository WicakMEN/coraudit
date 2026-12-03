"""OpenMinion MemoryBundle + SophiaGraph MemoryNamespace integration for CorAudit."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from openminion import MemoryBundle
from sophiagraph.models import MemoryNamespace

from .models import AuditVerdict, utc_now_iso


class CorAuditMemoryStore:
    """Manages portable OpenMinion MemoryBundle snapshots tagged with SophiaGraph namespaces."""

    def __init__(self, bundle_path: Path, *, project_id: str = "coraudit") -> None:
        self.bundle_path = bundle_path.expanduser().resolve()
        self.project_id = project_id
        self.bundle_path.parent.mkdir(parents=True, exist_ok=True)

    def namespace_for(self, *, agent_id: str = "coraudit", session_id: str | None = None) -> dict[str, str]:
        ns = MemoryNamespace(
            agent_id=agent_id,
            project_id=self.project_id,
            session_id=session_id,
        )
        raw = ns.to_dict() if hasattr(ns, "to_dict") else dataclasses.asdict(ns)
        return {k: str(v) for k, v in raw.items() if v is not None}

    def load_bundle(self) -> MemoryBundle:
        if not self.bundle_path.exists():
            return MemoryBundle(
                items=[],
                metadata={
                    "producer": "coraudit/0.1.0",
                    "project_id": self.project_id,
                    "created_at": utc_now_iso(),
                },
            )
        return MemoryBundle.from_json(self.bundle_path.read_text(encoding="utf-8"))

    def save_bundle(self, bundle: MemoryBundle) -> Path:
        self.bundle_path.write_text(bundle.to_json(), encoding="utf-8")
        return self.bundle_path

    def record_verdict_memory(
        self,
        *,
        audit_id: str,
        session_id: str,
        verdict: AuditVerdict,
        agent_id: str = "coraudit",
    ) -> dict[str, Any]:
        bundle = self.load_bundle()
        item: dict[str, Any] = {
            "id": f"coraudit:{audit_id}",
            "type": "fact",
            "namespace": self.namespace_for(agent_id=agent_id, session_id=session_id),
            "scope": f"project:{self.project_id}",
            "key": f"endpoint:{verdict.target}",
            "content": (
                f"[{verdict.status.upper()}] {verdict.target} — PoI={verdict.poi_agreement_score:.2f} "
                f"(sha256={verdict.evidence_sha256[:12]}): {verdict.summary}"
            ),
            "evidence_sha256": verdict.evidence_sha256,
            "findings": verdict.findings,
            "recorded_at": utc_now_iso(),
        }
        bundle.items.append(item)
        bundle.metadata["updated_at"] = utc_now_iso()
        bundle.metadata["item_count"] = len(bundle.items)
        self.save_bundle(bundle)
        return item

    def query_memory(
        self,
        *,
        query: str = "",
        session_id: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        bundle = self.load_bundle()
        q = query.strip().lower()
        matches: list[dict[str, Any]] = []
        for item in reversed(bundle.items):
            if session_id:
                ns = item.get("namespace") or {}
                if ns.get("session_id") != session_id:
                    continue
            if q:
                haystack = f"{item.get('key', '')} {item.get('content', '')}".lower()
                if q not in haystack:
                    continue
            matches.append(item)
            if len(matches) >= limit:
                break
        return matches

    def export_to(self, destination: Path) -> Path:
        bundle = self.load_bundle()
        dest = destination.expanduser().resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(bundle.to_json(), encoding="utf-8")
        return dest

    def import_from(self, source: Path) -> int:
        incoming = MemoryBundle.from_json(source.expanduser().resolve().read_text(encoding="utf-8"))
        current = self.load_bundle()
        existing_ids = {str(item.get("id")) for item in current.items}
        added = 0
        for item in incoming.items:
            item_id = str(item.get("id") or "")
            if item_id and item_id in existing_ids:
                continue
            current.items.append(item)
            if item_id:
                existing_ids.add(item_id)
            added += 1
        current.metadata["updated_at"] = utc_now_iso()
        current.metadata["item_count"] = len(current.items)
        self.save_bundle(current)
        return added
