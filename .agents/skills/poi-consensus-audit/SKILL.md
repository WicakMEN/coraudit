# Purpose

Evaluate Proof-of-Inference (PoI) consistency across repeated Cortensor or
multi-provider inference samples and verify whether outputs meet deterministic
agreement thresholds.

# Metadata

1. `skill_id`: `poi-consensus-audit`
2. `capability_pack`: `coraudit-poi-analyst`
3. `capability_domain`: `quality_assurance`
4. `requires_tools`: `probe_cortensor_endpoint`, `audit_poi_consensus`
5. `forbidden_claims`: declaring PoI consensus without at least two real
   non-empty probe responses or deterministic agreement metrics
6. `evidence_expectations`: cite sample_count, agreement_score,
   median_latency_ms, p95_latency_ms, and evidence_sha256

# Procedure

1. Collect at least two serial inference samples for the target prompt using
   `probe_cortensor_endpoint`.
2. Pass the collected JSON responses into `audit_poi_consensus`.
3. Classify the target as `healthy` (agreement >= 0.75 and 0 transport errors),
   `degraded` (0.45 <= agreement < 0.75 or transient empty/pending retries), or
   `unhealthy` (agreement < 0.45 or fatal provider failures).
4. Record the SHA-256 digest and concise root-cause findings for the parent
   coordinator agent.

# Stop Conditions

1. Stop after computing the PoI agreement score and SHA-256 digest from real
   probe evidence.
2. Stop immediately if the target endpoint returns HTTP 401/403 authentication
   errors rather than repeating failing calls.
