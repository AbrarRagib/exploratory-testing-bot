"""
sut.py — a sample "system under test" (a checkout price calculator).

It has three planted bugs, the kind exploratory testing is meant to surface:

  BUG 1: a coupon over 100% produces a NEGATIVE total (no upper clamp).
  BUG 2: a negative quantity is accepted and produces a negative total.
  BUG 3: a non-numeric price raises an unhandled TypeError (no input validation).

The point of the bot next door is to FIND these without being told they exist.
Fixing them is left as an exercise — see the README.
"""


def calculate_total(price, coupon_percent=0, quantity=1):
    """Return the price to charge for `quantity` items at `price`, after a
    `coupon_percent` discount. (Intentionally buggy — see module docstring.)"""
    # BUG 3: no type/validation guard here — strings/None will blow up below.
    discount = price * (coupon_percent / 100.0)
    unit_price = price - discount           # BUG 1: not clamped at 0 for coupon > 100
    total = unit_price * quantity           # BUG 2: negative quantity -> negative total
    return round(total, 2)
