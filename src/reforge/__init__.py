"""Reforge — a self-repairing harness for production LLM agents.

Early scaffold. The public surface here is intentionally small and stubbed;
see the roadmap in README.md for the build order.
"""

from __future__ import annotations

import functools
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

__version__ = "0.0.1"

__all__ = ["track", "Span", "Trace", "TestSuite"]


@dataclass
class Span:
    """A single instrumented step: a model call, tool call, or retrieval."""

    name: str
    kind: str = "agent"  # llm | tool | retrieval | agent
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    input: Any = None
    output: Any = None
    error: str | None = None
    parent_id: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)


@dataclass
class Trace:
    """A tree of spans plus the config snapshot that produced them.

    The `input` field is the asset: the exact call that can later be replayed
    bit-for-bit against a restored `config_snapshot`.
    """

    input: Any = None
    status: str = "ok"  # ok | failed
    config_snapshot: dict = field(default_factory=dict)
    spans: list[Span] = field(default_factory=list)
    started_at: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: uuid.uuid4().hex)


def track(fn: Callable) -> Callable:
    """Wrap an agent step so its execution is recorded as a span.

    v0 records to an in-memory trace attached to the call. Persistence, the
    span tree, and config capture land next (see roadmap).
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        span = Span(name=fn.__name__, input={"args": args, "kwargs": kwargs})
        try:
            result = fn(*args, **kwargs)
            span.output = result
            return result
        except Exception as exc:  # noqa: BLE001 — record then re-raise
            span.error = repr(exc)
            raise
        finally:
            span.ended_at = time.time()
            # TODO(v0): attach `span` to the active Trace and persist to the
            # local trace store instead of dropping it.

    return wrapper


class TestSuite:
    """Plain-English assertions that compile to LLM-as-judge checks.

    Seeded automatically: every debugged failing trace becomes a case here.
    """

    def __init__(self, name: str):
        self.name = name
        self._assertions: list[str] = []

    def assert_that(self, claim: str) -> None:
        """Register a natural-language claim about agent output."""
        self._assertions.append(claim)

    def run_tests(self):  # noqa: ANN201 — return type lands with the judge layer
        raise NotImplementedError(
            "Judge layer not built yet — see roadmap step v0.2 in README.md"
        )
