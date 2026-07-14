import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import ExploratoryBot
from sut import calculate_total


def never_negative(inputs, output):
    if isinstance(output, (int, float)) and output < 0:
        return "Total is negative."
    return ""


def test_finds_planted_bugs():
    bot = ExploratoryBot()
    space = {"price": [10.0], "coupon_percent": [0], "quantity": [1]}
    session = bot.explore(calculate_total, space, [never_negative], "calculate_total")
    # Should find at least the negative-total invariant and the type crash.
    kinds = {f.kind for f in session.findings}
    assert "invariant" in kinds
    assert "crash" in kinds


def test_reports_have_repro():
    bot = ExploratoryBot()
    space = {"price": [10.0], "coupon_percent": [150], "quantity": [1]}
    session = bot.explore(calculate_total, space, [never_negative], "calculate_total")
    assert session.findings
    assert "calculate_total(" in session.findings[0].repro("calculate_total")


def test_clean_function_reports_no_bugs():
    def safe_add(a, b):
        return abs(a) + abs(b)
    bot = ExploratoryBot()
    session = bot.explore(safe_add, {"a": [1, 2], "b": [3, 4]},
                          [lambda i, o: "neg" if o < 0 else ""], "safe_add")
    # With only well-typed inputs and a non-negative output, no findings.
    assert not any(f.kind == "invariant" for f in session.findings)
