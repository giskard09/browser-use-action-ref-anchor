#!/usr/bin/env python3
"""
Produces an action_ref for a synthetic browser-use `AgentHistoryList.to_run_trace()`
call — the compact, shareable agent-run trace added by
browser-use/browser-use#4927 ("feat(agent): export auditable run traces") —
following action-ref-v1 (argentum-core, JCS RFC 8785 + SHA-256) byte-for-byte,
and emits the artifacts needed to anchor + independently verify it.

PROVENANCE: this is NOT captured from a running browser-use Agent session.
The trace step shape (AgentRunTraceStep), the summary shape
(AgentRunTraceSummary), and the fingerprint/replay_key algorithm below are
modeled on and byte-reproduce PR#4927's own public diff
(browser_use/agent/views.py: AgentRunTraceStep, AgentRunTraceSummary,
AgentRunTrace, _trace_fingerprint, _trace_replay_key, _normalized_trace_step,
_trace_domain). No claim that browser-use has merged #4927 or emits
action_ref today, and no claim of integration, adoption, or endorsement by
browser-use.
"""
import hashlib
import json
import os
import sys
from urllib.parse import urlparse

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "artifacts"
os.makedirs(OUT_DIR, exist_ok=True)


def jcs(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# --- 1. The four required action-ref-v1 preimage fields --------------------
# Per argentum-core/docs/spec/action-ref.md: only these four fields enter the
# hash. action_type mirrors the API's own method name
# ('to_run_trace', browser_use/agent/views.py:576, AgentHistoryList method);
# scope carries the artifact this worked example is anchoring (the trace
# produced by PR#4927), terminal executing agent is this worked example's
# synthetic identity.
timestamp = "2026-07-21T14:00:00.000Z"
preimage = {
    "agent_id": "worked-example.browser-use-action-ref-anchor",
    "action_type": "browser_use.agent.to_run_trace",
    "scope": "browser-use:agent:AgentHistoryList:to_run_trace:pr:4927",
    "timestamp": timestamp,
}
jcs_payload = jcs(preimage)
action_ref = sha256_hex(jcs_payload)

# --- 2. Additive envelope fields — browser-use PR#4927-specific context ----
# These do NOT enter the action_ref hash (per action-ref-v1: only the 4
# preimage fields are hashed). They travel alongside as declared context a
# downstream verifier can check independently:
#   params  — a synthetic AgentRunTrace.steps list, shaped exactly per
#             AgentRunTraceStep (views.py:29-44 in the PR#4927 diff).
#   result  — the AgentRunTraceSummary (views.py:47-63) that PR#4927's own
#             _build_trace_summary() would compute from `params`, INCLUDING
#             `fingerprint` and `replay_key` recomputed here using the exact
#             algorithm in the diff (_trace_fingerprint / _trace_replay_key /
#             _normalized_trace_step / _trace_domain, views.py:400-441) —
#             not RFC 8785 JCS, but browser-use's own
#             `json.dumps(payload, sort_keys=True, default=str)` truncated
#             to the first 16 hex chars of the SHA-256 digest.
#
# All addresses/URLs, screenshots refs and payload values below are
# OBVIOUSLY-SYNTHETIC placeholders using the conventional "deadbeef" marker —
# not a real agent run. No live browser-use Agent, no live browser session,
# no real page visited.
steps = [
    {
        "step_index": 0,
        "action_index": 0,
        "timestamp": "2026-07-21T14:00:00.000Z",
        "url": "https://deadbeef.example.com/checkout",
        "title": "Deadbeef Example Checkout",
        "action_type": "click_element",
        "action_payload": {"index": 1, "text": "deadbeef-buy-button"},
        "screenshot_ref": "screenshot_deadbeef_step0.png",
        "step_outcome": "success",
        "error": None,
        "result": "clicked deadbeef-buy-button",
        "duration_seconds": 1.42,
    },
    {
        "step_index": 1,
        "action_index": 1,
        "timestamp": "2026-07-21T14:00:03.000Z",
        "url": "https://deadbeef.example.com/checkout/confirm",
        "title": "Deadbeef Example Order Confirmed",
        "action_type": "done",
        "action_payload": {"text": "order deadbeef-order-id confirmed", "success": True},
        "screenshot_ref": "screenshot_deadbeef_step1.png",
        "step_outcome": "done",
        "error": None,
        "result": "order deadbeef-order-id confirmed",
        "duration_seconds": 0.87,
    },
]
final_result = "order deadbeef-order-id confirmed"
final_status = "success"  # is_done=True, success=True (views.py:_trace_final_status)

params = {"steps": steps, "final_result": final_result, "total_duration_seconds": 2.29}
params_digest = sha256_hex(jcs(params))


# --- Reproduce PR#4927's own fingerprint/replay_key algorithm, byte-exact --
def trace_domain(url):
    if not url:
        return None
    netloc = urlparse(url).netloc
    return netloc.lower() or None


def normalized_trace_step(step, *, include_result):
    payload = {
        "action_index": step["action_index"],
        "action_payload": step["action_payload"],
        "action_type": step["action_type"],
        "domain": trace_domain(step["url"]),
        "error": step["error"],
        "outcome": step["step_outcome"],
        "step_index": step["step_index"],
        "title": step["title"],
    }
    if include_result:
        payload["result"] = step["result"]
    return payload


def bu_json(obj):
    # browser-use's own serialization for fingerprint/replay_key
    # (views.py:406,419): json.dumps(payload, sort_keys=True, default=str) —
    # plain stdlib json, NOT RFC 8785 JCS.
    return json.dumps(obj, sort_keys=True, default=str)


fingerprint_payload = {
    "final_result": final_result,
    "final_status": final_status,
    "steps": [normalized_trace_step(s, include_result=True) for s in steps],
}
fingerprint = hashlib.sha256(bu_json(fingerprint_payload).encode("utf-8")).hexdigest()[:16]

replay_key_payload = [
    {
        "action_type": s["action_type"],
        "action_payload": s["action_payload"],
        "domain": trace_domain(s["url"]),
        "outcome": s["step_outcome"],
    }
    for s in steps
]
replay_key = hashlib.sha256(bu_json(replay_key_payload).encode("utf-8")).hexdigest()[:16]

unique_domains = sorted({d for d in (trace_domain(s["url"]) for s in steps) if d})
outcome_counts = {}
for s in steps:
    outcome_counts[s["step_outcome"]] = outcome_counts.get(s["step_outcome"], 0) + 1
action_counts = {}
for s in steps:
    action_counts[s["action_type"]] = action_counts.get(s["action_type"], 0) + 1

result = {
    "step_count": len(steps),
    "action_count": len(steps),
    "error_count": sum(1 for s in steps if s["step_outcome"] == "error"),
    "done_count": sum(1 for s in steps if s["step_outcome"] == "done"),
    "outcome_counts": outcome_counts,
    "action_counts": action_counts,
    "unique_domains": unique_domains,
    "final_status": final_status,
    "failure_category": None,
    "failure_stage": None,
    "fingerprint": fingerprint,
    "replay_key": replay_key,
    "risk_flags": [],
    "recommendations": [
        "Use fingerprint and replay key to compare this run against future regressions."
    ],
}
result_digest = sha256_hex(jcs(result))

envelope = {
    "packet_version": "1.0",
    "action_ref": action_ref,
    "hash_algo": "sha256",
    "preimage_format": "jcs-rfc8785-v1",
    "preimage": preimage,
    "capability": "agent.to_run_trace",
    "params_digest": params_digest,
    "result_digest": result_digest,
    "generated_at_utc": timestamp,
}

manifest = {
    "fixture_id": "browser-use-agent-run-trace-worked-example",
    "spec": "action-ref-v1 (argentum-core, docs/spec/action-ref.md)",
    "preimage": preimage,
    "jcs_payload": jcs_payload,
    "action_ref": action_ref,
    "anchor_ref_bytes32": "0x" + action_ref,
    "anchor_registry": "0x49fEcA52bC634a9Ab773226D16619deC547794aa",
    "anchor_chain": "Base mainnet (chainId 8453)",
    "envelope": envelope,
    "params": params,
    "result": result,
    "browser_use_fingerprint_algo": (
        "sha256(json.dumps(payload, sort_keys=True, default=str))[:16] over "
        "{final_result, final_status, steps: [normalized step w/ result]} — "
        "reproduced byte-exact from browser-use/browser-use#4927 "
        "(browser_use/agent/views.py:_trace_fingerprint/_trace_replay_key/"
        "_normalized_trace_step/_trace_domain). Truncated to 16 hex chars "
        "(64 bits), computed and checkable only against a trace file whoever "
        "holds it says is genuine — this worked example's action_ref/"
        "result_digest let a third party recompute the same fingerprint/"
        "replay_key from declared JSON and check a public, permissionless, "
        "operator-independent on-chain timestamp for it."
    ),
    "provenance": (
        "Synthetic worked example. Trace step/summary shapes and the "
        "fingerprint/replay_key algorithm are modeled on and byte-reproduce "
        "browser-use/browser-use#4927's own public diff "
        "(AgentRunTraceStep, AgentRunTraceSummary, AgentRunTrace, "
        "_trace_fingerprint, _trace_replay_key, _normalized_trace_step, "
        "_trace_domain). NOT captured from a running browser-use Agent "
        "session, a real browser, or any real page. All URLs, action "
        "payloads, screenshot refs and results are synthetic 'deadbeef' "
        "placeholders. No claim that browser-use has merged #4927, emits "
        "action_ref today, or has integrated/adopted/endorsed this pattern."
    ),
}

with open(os.path.join(OUT_DIR, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=2, sort_keys=True)
    f.write("\n")

print("=== browser-use-action-ref-anchor : producer ===")
print(f"jcs_payload = {jcs_payload}")
print(f"action_ref  = {action_ref}")
print(f"anchor ref (bytes32) = 0x{action_ref}")
print(f"browser-use fingerprint (reproduced) = {fingerprint}")
print(f"browser-use replay_key  (reproduced) = {replay_key}")
print(f"wrote {OUT_DIR}/manifest.json")
