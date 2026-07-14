"""
Exploratory Testing Bot
=======================
Unscripted testing: instead of following a fixed test case, the bot generates a
diverse population of inputs (valid, boundary, invalid, adversarial), runs them
against a target function, and checks *oracles* — properties that must always hold
no matter the input. When an oracle is violated or the code crashes, it records a
bug with exact reproduction steps.

Oracles (invariants) are the heart of this: they are how you test without knowing
the "expected" output for every input. "The total must never be negative" catches
bugs you never wrote a specific case for.
"""

from __future__ import annotations

import itertools
import json
import traceback
from dataclasses import dataclass, field, asdict
from typing import Callable, List, Any, Dict

from llm_client import LLMClient


@dataclass
class Finding:
    kind: str                 # "crash" | "invariant"
    inputs: Dict[str, Any]
    detail: str
    output: Any = None

    def repro(self, func_name: str) -> str:
        args = ", ".join(f"{k}={v!r}" for k, v in self.inputs.items())
        return f"{func_name}({args})"


@dataclass
class Session:
    func_name: str
    runs: int = 0
    findings: List[Finding] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"func_name": self.func_name, "runs": self.runs,
                "bug_count": len(self.findings),
                "findings": [asdict(f) for f in self.findings]}

    def to_markdown(self) -> str:
        lines = [f"# Exploratory Testing Session: `{self.func_name}`\n",
                 f"**Inputs tried:** {self.runs}",
                 f"**Bugs found:** {len(self.findings)}\n"]
        if not self.findings:
            lines.append("No invariant violations or crashes detected. ✅")
        for i, f in enumerate(self.findings, 1):
            lines.append(f"## Bug {i}: {f.detail}")
            lines.append(f"- **Type:** {f.kind}")
            lines.append(f"- **Reproduce:** `{f.repro(self.func_name)}`")
            if f.output is not None:
                lines.append(f"- **Returned:** `{f.output!r}`")
            lines.append("")
        return "\n".join(lines)


# An oracle takes (inputs, output) and returns an error string if violated, else "".
Oracle = Callable[[Dict[str, Any], Any], str]


class ExploratoryBot:
    def __init__(self, client: LLMClient | None = None):
        self.client = client or LLMClient(mock_handler=_mock_handler)

    def explore(
        self,
        func: Callable,
        param_space: Dict[str, List[Any]],
        oracles: List[Oracle],
        func_name: str | None = None,
    ) -> Session:
        name = func_name or getattr(func, "__name__", "func")
        session = Session(func_name=name)

        # Ask the model (or mock) for extra adversarial values per parameter, and
        # merge them into the space so exploration goes beyond the obvious.
        param_space = self._augment_space(param_space)

        keys = list(param_space)
        for combo in itertools.product(*(param_space[k] for k in keys)):
            inputs = dict(zip(keys, combo))
            session.runs += 1
            try:
                output = func(**inputs)
            except Exception as e:  # a crash is always a finding
                session.findings.append(Finding(
                    kind="crash", inputs=inputs,
                    detail=f"Unhandled {type(e).__name__}: {e}",
                ))
                continue
            for oracle in oracles:
                msg = oracle(inputs, output)
                if msg:
                    session.findings.append(Finding(
                        kind="invariant", inputs=inputs, detail=msg, output=output))
                    break

        session.findings = _dedupe(session.findings)
        return session

    def _augment_space(self, space: Dict[str, List[Any]]) -> Dict[str, List[Any]]:
        try:
            data, _ = self.client.complete_json(
                "You design adversarial test inputs. Given parameter names, suggest "
                "extra edge-case values per parameter (numbers, empties, extremes, "
                "wrong types). Return JSON: an object mapping each name to a list.",
                json.dumps({"params": list(space)}))
            if isinstance(data, dict):
                for k, extra in data.items():
                    if k in space and isinstance(extra, list):
                        space[k] = list(space[k]) + extra
        except Exception:
            pass
        return space


def _dedupe(findings: List[Finding]) -> List[Finding]:
    seen, out = set(), []
    for f in findings:
        key = (f.kind, f.detail.split(":")[0])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


# --- offline mock: classic adversarial values per parameter -------------------

def _mock_handler(system: str, user: str) -> str:
    params = json.loads(user).get("params", [])
    suggestions = {}
    for p in params:
        # Values chosen to trip common bugs: over-100 percentages, negatives,
        # zero, huge numbers, wrong types.
        suggestions[p] = [0, -1, 999999, None, "abc"]
        if "percent" in p.lower() or "discount" in p.lower():
            suggestions[p] = [0, 100, 150, -10]
        if "quantity" in p.lower() or "qty" in p.lower() or "count" in p.lower():
            suggestions[p] = [0, -1, 1000000]
        if "price" in p.lower() or "amount" in p.lower():
            suggestions[p] = [0, -0.01, "free", None]
    return json.dumps(suggestions)
