"""Reforge quickstart — instrument an agent step.

Run: python examples/quickstart.py

v0 only wires the decorator; diagnosis, suites, and the repair loop land
per the roadmap in README.md.
"""

from reforge import track


@track
def answer(query: str) -> str:
    # Stand-in for a real agent: model call + tools + retrieval would go here.
    return f"(stub answer to: {query})"


if __name__ == "__main__":
    print(answer("what does reforge do?"))
