# Reforge — Design

This is the working design doc. It describes the data model and the loop; it will drift as the build progresses, and that's expected.

## Principles

1. **A failing input is the unit of value.** Everything is organized around capturing a real input that broke and never letting it break silently again.
2. **The human approves diffs; the machine does everything else.** One judgment step, deliberately kept manual. The rest is mechanical.
3. **Verification uses the same machinery as failure.** A fix is confirmed by rerunning the original input through the same instrumentation that caught the failure, not a separate test path that can lie.
4. **Tests come from history, not imagination.** The suite is grown from production failures. No synthetic-scenario debt.

## Span model

Every instrumented step emits a span. A run is a tree of spans plus the config snapshot that produced it.

```
Trace
├── id, started_at, ended_at, status
├── config_snapshot        # model ids, prompt versions, tool set, params — enough to replay exactly
├── input                  # the original call args (this is the asset)
└── spans[]
     ├── name, kind        # llm | tool | retrieval | agent
     ├── started_at, ended_at, tokens, cost
     ├── input, output
     └── parent_id         # tree structure
```

`config_snapshot` is what makes replay honest: to rerun a failing input you restore the exact configuration that was live when it failed, not whatever HEAD happens to be.

## The loop

```
capture ──▶ diagnose ──▶ propose ──▶ approve ──▶ rerun ──▶ lock
```

1. **capture** — a trace lands with `status = failed` (an assertion failed, a tool raised, or a human flagged it).
2. **diagnose** — a reasoning pass reads the span tree top-down and emits a causal chain: which span first went wrong, why the downstream steps compounded it, and the smallest change that would prevent it. Read-only by default.
3. **propose** — with repo access, map the root-cause span to source lines and generate a unified diff. Never written to disk.
4. **approve** — the one manual gate. The human accepts, edits, or rejects the diff.
5. **rerun** — apply the accepted diff in a scratch workspace, restore the failing trace's `config_snapshot`, and replay `input`. Emit a fresh trace.
6. **lock** — diff the new trace against the failure; if it now passes, register `input` as a permanent assertion-suite case bound to this failure's id.

## Assertions → judges

An assertion is a plain-English claim about an output. It compiles to a small LLM-as-judge prompt returning `{pass: bool, reason: str}`. Keeping assertions in natural language means non-engineers (PM, domain expert, QA) can write and read the quality bar, and each one is traceable back to the failure that motivated it.

```python
suite.assert_that("the response includes specific deal details, not just a count")
```

Judges are themselves cheap traces, so judge drift is observable like anything else. A locked case can go stale when tools or schemas move under it — the suite needs periodic pruning, treated as a first-class maintenance task, not an afterthought.

## Sandbox

The sandbox runs the fully instrumented agent graph end-to-end against a candidate change and returns a complete trace. This is deliberately not a prompt playground: the production question is "what happens to the whole graph when I change this," which a single-LLM-call playground can't answer. Verification (step 5 above) is just a sandbox run against a specific past input.

## Non-goals (for now)

- Auto-merging fixes without human approval.
- Being a general APM. Reforge is about the repair loop, not dashboards for their own sake.
- Training or fine-tuning models. This improves the *harness*, on whatever model you point it at.

## Open questions

- How to keep locked regression inputs honest as the agent's tools and schemas evolve — prune, version, or re-baseline?
- Where diagnosis should log the model's own reasoning as a span, since most frameworks drop it and intent has to be reconstructed from outputs.
- Cost control when the diagnosis and judge layers are themselves LLM calls at production trace volume.
