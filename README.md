# 06 · Exploratory Testing Bot

Scripted tests check the cases you *thought of*. Exploratory testing finds the
ones you didn't. This bot generates a diverse population of inputs — valid,
boundary, invalid, adversarial — throws them at a target function, and checks
**oracles** (invariants that must always hold). Every crash or violated invariant
becomes a bug report with exact reproduction steps.

It ships with a deliberately buggy sample app (`sut.py`) so you can watch it work:

```bash
python main.py
```

```
**Inputs tried:** 180
**Bugs found:** 3

## Bug 1: Total is negative — price to charge should never be below zero.
- Reproduce: calculate_total(price=10.0, coupon_percent=0, quantity=-1)
- Returned: -10.0

## Bug 3: Unhandled TypeError: can't multiply sequence by non-int...
- Reproduce: calculate_total(price='free', coupon_percent=0, quantity=1)
```

The bot was never told the bugs exist. It found them from the invariants alone.

---

## Why it matters (the QA lesson)

- **Oracles beat expected-value tables.** You can't hand-write the correct output
  for thousands of inputs — but you *can* state properties that must always hold
  ("the charge is never negative", "a discount never raises the price"). That's
  **property-based testing**, and it's how you catch the bugs you didn't imagine.
- **Adversarial inputs are where bugs live.** Over-100% discounts, negative
  quantities, wrong types — the boring extremes. The bot generates these on
  purpose.
- **A bug report is only useful if it reproduces.** Every finding prints a
  copy-paste repro call. No repro, no fix.

---

## How it works

```
valid param space ──► augment with adversarial values (model/mock)
                            │
              cartesian product of all values
                            │
              run each ──► crash?      ──► Finding(kind="crash")
                       └─► oracle fails? ──► Finding(kind="invariant")
                            │
                      dedupe ──► session report (md / json)
```

`sut.py` is the sample system under test with three planted bugs. `agent.py` is
the reusable bot — point it at *any* function with a parameter space and a list of
oracles.

## Test it

```bash
pytest
```

Confirms the bot finds both an invariant violation and a crash, that reports carry
repro steps, and that a clean function yields no false positives.

---

## Extend it

- Fix the three bugs in `sut.py` (clamp the discount, reject negative quantity,
  validate types) and watch the report go green.
- Add random/fuzz generation (`random`, or the `hypothesis` library) instead of a
  fixed cartesian product.
- Point it at your own function: pass its parameter space and your own invariants.

Part of the [SQA AI Agents](../README.md) learning collection.
