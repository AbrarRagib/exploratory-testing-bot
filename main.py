"""CLI for the Exploratory Testing Bot.

It explores the sample buggy calculator in sut.py using invariant oracles, and
reports every crash or violated invariant with reproduction steps.

Usage:
    python main.py
    python main.py --format json --out output/session
"""
import argparse, json, sys
from agent import ExploratoryBot
from llm_client import LLMClient
from sut import calculate_total


# --- oracles: properties that must ALWAYS hold, whatever the input ------------

def never_negative(inputs, output):
    if isinstance(output, (int, float)) and output < 0:
        return "Total is negative — price to charge should never be below zero."
    return ""

def not_more_than_full_price(inputs, output):
    price, qty = inputs.get("price"), inputs.get("quantity", 1)
    if all(isinstance(v, (int, float)) for v in (price, qty, output)) and qty >= 0:
        if output > price * qty + 1e-9:
            return "Total exceeds full undiscounted price — a discount increased the price."
    return ""


def main():
    p = argparse.ArgumentParser(description="Run an exploratory testing session on the sample app.")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--out", help="Write to output/<name>.<ext> instead of stdout")
    args = p.parse_args()

    client = LLMClient()
    bot = ExploratoryBot(client=client if client.live else None)

    # A modest "valid" space; the bot augments it with adversarial values.
    param_space = {
        "price": [10.0, 100.0],
        "coupon_percent": [0, 25],
        "quantity": [1, 3],
    }
    oracles = [never_negative, not_more_than_full_price]
    session = bot.explore(calculate_total, param_space, oracles, func_name="calculate_total")

    rendered = session.to_markdown() if args.format == "md" else json.dumps(session.to_dict(), indent=2)
    if args.out:
        ext = "md" if args.format == "md" else "json"
        with open(f"{args.out}.{ext}", "w", encoding="utf-8") as f:
            f.write(rendered)
        print(f"Wrote session ({session.runs} runs, {len(session.findings)} bugs) to {args.out}.{ext}")
    else:
        print(rendered)

    mode = "live model" if bot.client.live else "offline mock"
    print(f"\n[{session.runs} inputs, {len(session.findings)} bugs, via {mode}]", file=sys.stderr)


if __name__ == "__main__":
    main()
