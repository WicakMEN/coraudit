# Purpose

Diagnose a Cortensor Portal, Cortensor Router, or OpenAI-compatible inference
endpoint using bounded read-only probes before proposing any policy-gated
configuration patch or report write.

# Metadata

1. `skill_id`: `cortensor-router-doctor`
2. `capability_pack`: `coraudit-ops-readonly`
3. `capability_domain`: `system_operations`
4. `requires_tools`: `probe_cortensor_endpoint`, `inspect_openminion_config`,
   `audit_poi_consensus`, `read_audit_history`, `write_diagnostic_report`,
   `apply_config_patch`
5. `forbidden_claims`: claiming endpoint health or configuration repair without
   observed HTTP probe status and post-check evidence
6. `evidence_expectations`: cite endpoint URL, HTTP status, latency_ms,
   request_id, and SHA-256 consensus digest for every diagnostic verdict

# Procedure

1. Run `inspect_openminion_config` first to detect known OpenMinion 0.1
   Cortensor adapter hazards (double `/chat/chat/completions` URLs,
   `empty_result_max_attempts <= 0`, missing credentials, or unsafe retry
   settings on non-idempotent Portal routes).
2. Run `probe_cortensor_endpoint` serially (never concurrently against the same
   Cortensor session to avoid `502 router_v4_correlation_mismatch`).
3. Run `audit_poi_consensus` across collected probe outputs to quantify
   Proof-of-Inference agreement, latency spread, and evidence hash.
4. Check `read_audit_history` to compare against prior baseline runs in the
   same session or target.
5. Present observed facts separately from recommendations. Request explicit
   operator approval before invoking `write_diagnostic_report` or
   `apply_config_patch`.

# Stop Conditions

1. Stop once observed endpoint health, PoI consensus score, config hazards,
   and concrete next steps are backed by tool output.
2. Stop and report a blocked verdict when credentials, network reachability,
   or operator approval is unavailable.
3. Never fabricate `X-Request-ID` values, HTTP codes, or remediation success
   when an approval was denied.
