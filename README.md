# browser-use-action-ref-anchor

A worked example that derives an **`action_ref`** — a deterministic,
content-addressed identifier for an agent action
([`action-ref-v1`](https://github.com/giskard09/argentum-core/blob/master/docs/spec/action-ref.md)) —
for a synthetic `AgentHistoryList.to_run_trace()` call, the compact
auditable agent-run trace proposed in
[`browser-use/browser-use#4927`](https://github.com/browser-use/browser-use/pull/4927)
("feat(agent): export auditable run traces", tracking
[#4860](https://github.com/browser-use/browser-use/issues/4860)), and
anchors it permissionlessly on-chain, giving it a property the trace does
not have on its own: a **public, operator-independent timestamp**,
checkable by anyone without trusting the party holding the trace file that
it is genuine and unmodified.

The timestamp of the anchor is the point. This is not outreach and not a
claim of adoption — it is a worked example, byte-exact against the public
spec and `#4927`'s own public diff.

> **Provenance, up front (read `PROVENANCE.md` for the full statement).**
> The `action_ref` here is derived exactly per `action-ref-v1` and
> cross-checked against argentum-core's own reference implementation. The
> trace step/summary shapes and the fingerprint/replay_key algorithm
> byte-reproduce `#4927`'s own diff — but this was **NOT captured from a
> live browser-use `Agent` session**: no real browser, no real page, no
> real run. All URLs and payload values are obviously-synthetic
> `deadbeef` placeholders. Nothing here — on-chain or in this repo —
> implies that browser-use has merged `#4927`, or integrated, endorsed, or
> adopted `action_ref`.
>
> **Update, 2026-12-22:** PR `#4927` was closed as stale on 2026-08-19 and was
> not merged.

## The gap this closes

`#4927` adds `AgentHistoryList.to_run_trace()`, `save_trace_to_file()`, and
an HTML trace viewer with redaction — a portable, shareable local artifact
for debugging failed runs. Its own audit summary computes a `fingerprint`
and a `replay_key` so two runs can be compared. But both are:

- **Local** — computed by whoever holds the trace file, from the trace
  file. Nothing external attests to *when* that trace existed or that it
  hasn't been quietly regenerated since.
- **Truncated** — `sha256(...)[:16]`, 64 bits, not the full 256-bit digest.

`action_ref` doesn't replace or compete with `fingerprint`/`replay_key` —
it's derived from the same declared context, but the envelope's digests let
a third party recompute both browser-use's own fields *and* check a public,
permissionless `Anchored` event on Base for them, independent of the
emitting session or host application's own logs.

```
   browser-use AgentHistoryList.to_run_trace()   public chain (Base)
   ┌───────────────────────────┐               ┌────────────────────────┐
   │ agent_id, action_type,     │  JCS+SHA256   │ AnchorRegistry         │
   │ scope, timestamp           │──────────────▶│  anchor(bytes32 ref)   │
   │ + params/result digests    │  action_ref   │  Anchored(ref,by,time) │
   │   (steps + reproduced      │               └────────────────────────┘
   │   fingerprint/replay_key)  │               operator-independent
   └───────────────────────────┘                timestamp / finality
```

## Complementary to the redacted-run fixture, not a competitor

The same PR thread has a separate fixture offer (redacted run,
missing/tampered fields) targeting whether individual fields in a trace
were altered. This worked example targets a different question: whether
the trace *as a whole* existed, unmodified, at a given point in time —
tamper-evidence layered over the trace, not an alternative validation
fixture. Both can be true of the same trace.

## Doctrine: spec-agnostic to browser-use's format

We derive `action_ref` from the four canonical fields only. We do **not**
ask browser-use to adopt any anchoring infrastructure, change its API, or
emit any new fields. The integration lives entirely in how a
`to_run_trace()` result *could* be anchored; `#4927`'s public diff is the
input, the anchor is the added property.

## What's here

| Path | What it is |
|------|-----------|
| `scripts/produce.py` | Derives `action_ref` per `action-ref-v1` (JCS RFC 8785 + SHA-256) for a synthetic `to_run_trace()` result, reproduces `#4927`'s own `fingerprint`/`replay_key` algorithm byte-exact, plus the `params_digest`/`result_digest` envelope. |
| `verifier/verify.py` | Independent (stdlib-only) verifier: recomputes both digests and the reproduced fingerprint/replay_key from the declared JSON, and confirms the matching `Anchored` event on Base mainnet. |
| `artifacts/` | The canonical instance: `manifest.json` (preimage, digests, envelope) and `anchor.json` (tx/block, once anchored). |
| `scripts/anchor.sh` | The exact `cast` command used to anchor `action_ref`. |
| `PROVENANCE.md` | Exactly what is and isn't real about this artifact. Read it. |

## Reproduce

```bash
# 1. derive action_ref + the envelope digests + reproduce fingerprint/replay_key
python3 scripts/produce.py artifacts

# 2. anchor action_ref on Base mainnet (see scripts/anchor.sh)

# 3. independently verify the derivation and the on-chain anchor
python3 verifier/verify.py
```

## The anchor

- **Registry:** `0x49fEcA52bC634a9Ab773226D16619deC547794aa` (same CREATE2
  address on Base 8453, Arbitrum One 42161, Ink 57073).
- **Function:** `anchor(bytes32 ref)` — permissionless, no owner/roles/funds.
- **Event:** `Anchored(bytes32 indexed ref, address indexed anchoredBy, uint256 timestamp)`.
- The anchored `ref` for this instance and its tx/block are in
  `artifacts/anchor.json`.

## Related worked examples

Same pattern, other formats: [`dapr-history-anchor`](https://github.com/giskard09/dapr-history-anchor)
(Dapr Verifiable Execution), [`scitt-capsule-anchor`](https://github.com/giskard09/scitt-capsule-anchor)
(SCITT Agent Action Capsule), [`r0x-action-ref-anchor`](https://github.com/giskard09/r0x-action-ref-anchor)
(Robinhood Chain / project-r0x), [`pay-kit-action-ref-anchor`](https://github.com/giskard09/pay-kit-action-ref-anchor)
(Solana Foundation pay-kit MPP), [`wdk-action-ref-anchor`](https://github.com/giskard09/wdk-action-ref-anchor)
(Tether WDK MCP toolkit), [`paypal-action-ref-anchor`](https://github.com/giskard09/paypal-action-ref-anchor)
(PayPal agent-toolkit), [`turnkey-action-ref-anchor`](https://github.com/giskard09/turnkey-action-ref-anchor)
(Turnkey enclave-backed wallets).

## License

MIT.
