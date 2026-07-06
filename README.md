# Reforge

**A self-repairing harness for production LLM agents.** Reforge treats a failed trace as an asset, not waste: it diagnoses the failure, proposes a fix, verifies the fix against the exact input that broke, and locks that input in as a regression test — so the same thing never breaks twice.

> Status: early. This is an open design and a working scaffold, not a finished framework. The roadmap below is the build order.

---

## The problem

Agent observability tools are good at answering *what happened*. You get a span tree, latency per step, token cost, a clean trace of every model call and tool invocation. That was enough when agents were simple.

In production, the trace is where the easy part ends. The expensive work is everything after it:

| Question | Who answers it today |
| --- | --- |
| What happened? | the platform |
| Why did it break? | you, by hand |
| What's the fix? | you, by hand |
| Will it break again? | nobody |

So you scroll the trace span by span, form a theory, write a patch, and hope it doesn't regress something that already worked. Then a new model ships with a fresh set of failure modes and you run the whole manual loop again. The bottleneck was never the observability — it's the loop that opens every time a trace lands on your screen and closes only when you've spent an afternoon on it.

## The idea

The loop should close itself, with a human at exactly one step: approving the diff.

```
   ┌──────────────────────────────────────────────────────────────┐
   │                                                              │
trace ──▶ diagnose ──▶ propose fix ──▶ [you approve] ──▶ rerun ──▶ lock regression
   ▲                                                                    │
   └────────────────────────────────────────────────────────────────────┘
                        next failure enters the same loop
```

Everything left of *approve* is mechanical and belongs to the machine. Everything at *approve* is judgment and stays with the human — full auto-merge on agent code costs more trust than it saves. Everything right of *approve* — rerunning against the original failing input, diffing the new trace, writing the regression test — is mechanical again.

The compounding part isn't the auto-fix. It's the last step. Every failure you debug becomes a permanent test built from a *real* production input, not a synthetic scenario someone imagined in advance. The test suite grows out of your actual failure history, and the harness gets measurably harder to break each cycle instead of getting better at explaining last month's bug.

## Architecture

Four layers, one loop. They aren't independent features — each one feeds the next.

### 1. Instrumentation
One decorator wraps any agent step — model call, tool call, retrieval — and records it as a span, along with the exact config that was active, so any failing input can be replayed later bit-for-bit.

```python
from reforge import track

@track
def answer(query: str) -> str:
    ...
```

### 2. Diagnosis
A reasoning pass over the span tree that produces a *causal* explanation, not just a listing. "The final answer ignored the retrieved context because the reranker returned an empty list and the prompt had no fallback." With repo access, it goes further: the exact lines responsible and a proposed diff. Nothing touches your source without your approval.

### 3. Assertion suites
Evals written the way engineers actually think about quality — plain-English pass/fail, not a labeled dataset and a float to compare.

```python
suite = reforge.TestSuite("crm-agent")
suite.assert_that("the response includes specific deal details, not just a count")
suite.assert_that("the response never reveals unauthorized records")
```

Each assertion compiles to an LLM-as-judge check. The suite is seeded automatically: every failing trace you debug drops in as a new case.

### 4. Sandbox
A place to run the *whole* agent graph end-to-end against a change — swap a model, edit a prompt, add a tool — and watch how the entire system responds, not just one isolated LLM call. Every sandbox run is itself a full trace, so a fix is verified the same way a failure was found.

## Why I'm building it

I'm working toward an AI Engineer role, and the thing I keep hitting is that the model is rarely the bottleneck — the harness around it is. Prompts, tools, retries, guardrails, the eval loop. A better harness on the same model wins, and that work never ends. Reforge is my attempt to make the harness maintain itself, and to learn production agent engineering by building the tool I'd want to use.

## Roadmap

- [ ] **v0 — Instrumentation.** `@track` decorator, span model, config capture, local trace store. Replay a recorded input exactly.
- [ ] **v0.1 — Diagnosis (read-only).** Walk a span tree, produce a causal root-cause writeup. No code access yet.
- [ ] **v0.2 — Assertion suites.** Plain-English assertions → LLM-as-judge, pass/fail reporting.
- [ ] **v0.3 — Regression locking.** A debugged failure auto-becomes a suite case tied to its original input.
- [ ] **v0.4 — Fix proposal.** With repo access: locate responsible lines, propose a diff, human approves, rerun, compare.
- [ ] **v0.5 — Sandbox.** Run the full instrumented graph in one place; every run emits a trace.
- [ ] **v1 — The flywheel closed.** Trace → diagnose → propose → approve → rerun → lock, end to end, on a real agent.

Framework integrations (LangGraph, CrewAI, plain function agents) land alongside v0.1.

## Design

See [DESIGN.md](DESIGN.md) for the span data model, the diagnosis loop, how assertions compile to judges, and how a failing input becomes a locked regression test.

## License

MIT © 2026 Wilson Wu
