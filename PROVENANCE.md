# Provenance — read this before drawing any conclusion

This document states exactly what is real and what is synthetic in this
worked example. Hard honesty is the point: the artifact is worthless if its
provenance is fuzzy.

## What is real

- `action_ref` is derived exactly per `action-ref-v1`
  ([argentum-core/docs/spec/action-ref.md](https://github.com/giskard09/argentum-core/blob/master/docs/spec/action-ref.md)):
  SHA-256 of the RFC 8785 JCS canonicalization of the four preimage fields
  (`agent_id`, `action_type`, `scope`, `timestamp`). The value in
  `artifacts/manifest.json` was independently cross-checked against
  argentum-core's own reference implementation
  (`plugins/agt_evidence_anchor/action_ref.py`) and matches byte-for-byte.
- The trace step shape (`AgentRunTraceStep`), the summary shape
  (`AgentRunTraceSummary`), and the fingerprint/replay_key algorithm are not
  invented — they byte-reproduce
  [`browser-use/browser-use#4927`](https://github.com/browser-use/browser-use/pull/4927)'s
  own public diff (`browser_use/agent/views.py`):
  `AgentRunTraceStep` (fields: `step_index`, `action_index`, `timestamp`,
  `url`, `title`, `action_type`, `action_payload`, `screenshot_ref`,
  `step_outcome`, `error`, `result`, `duration_seconds`), `AgentRunTraceSummary`
  (`fingerprint`, `replay_key`, `outcome_counts`, `action_counts`,
  `unique_domains`, `final_status`, `risk_flags`, `recommendations`, ...), and
  `_trace_fingerprint` / `_trace_replay_key` / `_normalized_trace_step` /
  `_trace_domain` — `sha256(json.dumps(payload, sort_keys=True,
  default=str))[:16]` over the normalized steps, truncated to 16 hex chars.
  `verifier/verify.py` reproduces this algorithm from stdlib only and
  confirms the reproduced `fingerprint`/`replay_key` match `artifacts/manifest.json`'s
  `result` object.
- The on-chain anchor (once `artifacts/anchor.json` exists) is a real
  transaction on Base mainnet; the tx hash and block are independently
  checkable by anyone via `verifier/verify.py`.

## What is synthetic — declared

- **No running browser-use `Agent` session, no real browser, no real page
  visit.** The two trace steps, `final_result`, all URLs, action payloads,
  screenshot refs and results are constructed in `scripts/produce.py`, not
  captured from a live `to_run_trace()` call.
- **All URLs and payload values use the conventional `deadbeef` marker** to
  signal at a glance that none of them is a real page, click target, or
  order.
- `browser-use/browser-use#4927` is, as of this worked example, an **open
  PR** (CI green, 96/96), not yet merged. Nothing here implies it has
  merged, or that browser-use has integrated, endorsed, or adopted
  `action_ref`.

## What this therefore does and does not show

- **Does show:** the `action_ref` derivation applies unchanged to the trace
  artifact `#4927` proposes to add to browser-use — same four canonical
  fields, same JCS + SHA-256 path used by every other emitter in the spec's
  cross-reference list. It also surfaces the specific, narrow gap `#4927`
  leaves open: its own `fingerprint`/`replay_key` are a **truncated** 16-hex-char
  (64-bit) digest, computed locally, and checkable only by trusting whoever
  hands you the trace JSON that it is the one their agent actually produced
  — there is no external, operator-independent record of *when* that trace
  existed or that it hasn't been regenerated since. This worked example's
  envelope (`params_digest` over the declared steps, `result_digest` over
  the full summary including the reproduced `fingerprint`/`replay_key`) lets
  a third party recompute both browser-use's own fields *and* a public,
  permissionless, on-chain timestamp for them — independent of the emitting
  session or host application's own logs.
- **Is complementary to, not competing with,** the redacted-run /
  missing-tampered-fields fixture offered separately in the same PR thread:
  that fixture targets whether *individual fields* in a trace were altered
  or redacted; this worked example targets whether the trace *as a whole*
  existed, unmodified, at a given point in time, independent of the party
  holding the file — a tamper-evidence layer over the trace, not an
  alternative validation fixture.
- **Does not show:** that browser-use has merged `#4927`, or that
  browser-use or `RitwijParmar` has integrated, endorsed, or adopted
  `action_ref`. It is our worked example applying a public spec to
  `#4927`'s own public diff. No claim of "browser-use integrated us," no
  claim of on-chain adoption, no cited quote. If someone reads it as
  adoption, that reading is wrong.
