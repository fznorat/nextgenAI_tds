#!/usr/bin/env python3
"""TD 3, pair C: inputs of the tipping point and of the uncertainty, recomputed from committed files.

Reads only committed files, no network call. Run from the repository root:
    python td3/scripts/analysis_c.py
Prints, per single model and per 2-of-3 panel: attempts, tokens, API-equivalent cost at the
day prices (td3/data/day-prices.csv, 2026-12-02), right / wrong / no answer on the twenty questions,
then the Wilson 95 % intervals and the tipping point between gpt-oss-20b and gpt-oss-120b.
"""
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACES = ROOT / "td1/data/traces/traces-td1.csv"
DAY_TRACES = ROOT / "td3/data/traces-day-model.csv"
PRICES = ROOT / "td3/data/day-prices.csv"
N = 20
Z = 1.96

M120, M20 = "openai/gpt-oss-120b", "openai/gpt-oss-20b"
COHERE, QWEN = "cohere/north-mini-code:free", "qwen/qwen3.8-27b"
DOTS, LING = "dots-studio/dots-3-note-preview:free", "inclusionai/ling-3.0-flash-sante:free"


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def prices():
    out = {}
    for r in read(PRICES):
        try:
            out[r["model_id"]] = (float(r["input_usd_per_million"]), float(r["output_usd_per_million"]), r["price_date"])
        except ValueError:
            out[r["model_id"]] = None          # N/A: no paid route of the exact same model
    return out


def per_model(rows):
    """attempts, tokens and final verdict (last attempt) per model and question."""
    stats = defaultdict(lambda: {"attempts": 0, "known": 0, "tin": 0, "tout": 0, "final": {}})
    for r in rows:
        s = stats[r["model_requested"]]
        s["attempts"] += 1
        if r["tokens_prompt"] and r["tokens_completion"]:
            s["known"] += 1
            s["tin"] += int(r["tokens_prompt"])
            s["tout"] += int(r["tokens_completion"])
        prev = s["final"].get(r["case_id"])
        if prev is None or int(r["attempts"] or 1) >= int(prev["attempts"] or 1):
            s["final"][r["case_id"]] = r
    return stats


def cost(s, price):
    if price is None:
        return None
    pin, pout, _ = price
    return s["tin"] * pin / 1e6 + s["tout"] * pout / 1e6


def answer(r):
    """value a cell votes with, or None when the SQL gave no value."""
    return r["value"] if r["verdict"] in ("correct", "incorrect") and r["value"] != "" else None


def vote_2of3(stats, panel, cases):
    right = wrong = none = 0
    for c in cases:
        votes = Counter(v for v in (answer(stats[m]["final"][c]) for m in panel) if v is not None)
        ref = stats[panel[0]]["final"][c]["reference"]
        top = votes.most_common(1)
        if top and top[0][1] >= 2:
            right += top[0][0] == ref
            wrong += top[0][0] != ref
        else:
            none += 1
    return right, wrong, none


def wilson(k, n=N, z=Z):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), centre + half


def main():
    rows = [r for r in read(TRACES)] + read(DAY_TRACES)
    stats = per_model(rows)
    price = prices()
    cases = sorted(stats[M20]["final"])

    print("== Single models (day prices, USD excl. tax) ==")
    print(f"{'model':40} {'nature':7} {'att':>4} {'known':>5} {'in':>6} {'out':>5} {'cost_20q':>10} {'per_q':>10}  R/W/none  price_date")
    single = {}
    for m in (M20, M120, LING, COHERE, QWEN, DOTS):
        s = stats[m]
        nat = s["final"][cases[0]]["nature"]
        c = cost(s, price.get(m))
        r = sum(x["verdict"] == "correct" for x in s["final"].values())
        w = sum(x["verdict"] == "incorrect" for x in s["final"].values())
        n0 = N - r - w                     # sql_invalid / sql_rejected: no value, no answer
        single[m] = (c, r, w)
        pd = price[m][2] if price.get(m) else "N/A (no paid route)"
        cs = f"{c:.7f}" if c is not None else "N/A"
        pq = f"{c / N:.7f}" if c is not None else "N/A"
        print(f"{m:40} {nat:7} {s['attempts']:>4} {s['known']:>5} {s['tin']:>6} {s['tout']:>5} {cs:>10} {pq:>10}  {r}/{w}/{n0}  {pd}")

    print("\n== 2-of-3 panels (a cell with no value stays in n and does not vote) ==")
    for name, panel in (("TD 2 panel", (M120, COHERE, QWEN)), ("day panel", (M120, M20, LING))):
        r, w, n0 = vote_2of3(stats, panel, cases)
        known = [cost(stats[m], price.get(m)) for m in panel]
        sub = sum(x for x in known if x is not None)
        cov = sum(stats[m]["attempts"] for m in panel if price.get(m))
        tot = sum(stats[m]["attempts"] for m in panel)
        wrong_cases = [c for c in cases if (lambda v: v and v[0][1] >= 2 and v[0][0] != stats[panel[0]]["final"][c]["reference"])(
            Counter(x for x in (answer(stats[m]["final"][c]) for m in panel) if x is not None).most_common(1))]
        print(f"{name:11} {'+'.join(m.split('/')[1] for m in panel)}: {r}/{w}/{n0} (wrong: {' '.join(wrong_cases) or '-'})  cost N/A, "
              f"known subtotal {sub:.7f} USD on {cov}/{tot} attempts")

    print("\n== Wilson 95 % intervals, n = 20 ==")
    for k in range(4):
        lo, hi = wilson(k)
        print(f"{k}/20 wrong: {lo:.1%} to {hi:.1%}")

    print("\n== Tipping point: gpt-oss-20b alone vs gpt-oss-120b alone, moving number = E (USD per error) ==")
    c20, _, w20 = single[M20]
    c120, _, w120 = single[M120]
    p20, p120 = c20 / N, c120 / N
    e_star = (p120 - p20) / (w20 / N - w120 / N)
    print(f"cost_20b = {p20:.7f} + {w20}/20 x E ; cost_120b = {p120:.7f} + {w120}/20 x E")
    print(f"E* = ({p120:.7f} - {p20:.7f}) / ({w20}/20 - {w120}/20) = {e_star:.5f} USD per error")


if __name__ == "__main__":
    main()
