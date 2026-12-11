#!/usr/bin/env python3
"""TD 3, pair C: inputs of the tipping point and of the uncertainty, recomputed from committed files.

Reads only committed files, no network call. Run from the repository root:
    python td3/scripts/analysis_c.py                                   # E = 50, A = 5 (defaults, pair B: decision.md)
    python td3/scripts/analysis_c.py --error-cost 50 --abstention-cost 5

Prints, per single model and per 2-of-3 panel: attempts, access failures, calls with a token
counter, coverage, API-equivalent cost at the day prices (td3/data/day-prices.csv, 2026-12-02),
right / wrong / no answer on the twenty questions; the Wilson 95 % intervals; the tipping points;
the total cost per question at E and A; the decision read at the upper bound; and the same
figures in the modified case of the day (openai/gpt-oss-120b withdrawn, HTTP 404).

E (cost of one error) and A (cost of one question with no answer) belong to pair B's use case
(td3/decision.md). Rerun with their values if they differ from the defaults.
"""
import argparse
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

SINGLES = (M20, M120, LING, COHERE, QWEN, DOTS)
PANELS = (("TD 2 panel", (M120, COHERE, QWEN)), ("day panel", (M120, M20, LING)))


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


def withdraw(rows, model):
    """Modified case of the day: every call to `model` is refused before any answer (HTTP 404).
    One refused call per question, no value, no token counter, cost 0."""
    out = [r for r in rows if r["model_requested"] != model]
    for case in sorted({r["case_id"] for r in rows if r["model_requested"] == model}):
        out.append({"model_requested": model, "case_id": case, "attempts": "1", "http_status": "404",
                    "tokens_prompt": "", "tokens_completion": "", "verdict": "not_executed",
                    "value": "", "reference": "", "nature": "modified case"})
    return out


def per_model(rows):
    """attempts, access failures, tokens and final verdict (last attempt) per model and question."""
    stats = defaultdict(lambda: {"attempts": 0, "failures": 0, "known": 0, "tin": 0, "tout": 0, "final": {}})
    for r in rows:
        s = stats[r["model_requested"]]
        s["attempts"] += 1
        if r["tokens_prompt"] and r["tokens_completion"]:
            s["known"] += 1                    # returned an answer, with its token counters
            s["tin"] += int(r["tokens_prompt"])
            s["tout"] += int(r["tokens_completion"])
        else:
            s["failures"] += 1                 # refused before any answer (429 / 404): cost 0
        prev = s["final"].get(r["case_id"])
        if prev is None or int(r["attempts"] or 1) >= int(prev["attempts"] or 1):
            s["final"][r["case_id"]] = r
    return stats


def cost(s, price):
    """API-equivalent cost of the calls of one model. 0 when every call was refused before any
    answer (proof: the HTTP status); None (N/A) when an answered call has no dated price."""
    if s["known"] == 0:
        return 0.0
    if price is None:
        return None
    pin, pout, _ = price
    return s["tin"] * pin / 1e6 + s["tout"] * pout / 1e6


def answer(r):
    """value a cell votes with, or None when the SQL gave no value or the call was refused."""
    return r["value"] if r["verdict"] in ("correct", "incorrect") and r["value"] != "" else None


def outcome(stats, panel, k, cases, ref):
    right = wrong = none = 0
    wrong_cases, none_cases = [], []
    for c in cases:
        votes = Counter(v for v in (answer(stats[m]["final"][c]) for m in panel) if v is not None)
        top = votes.most_common(1)
        if top and top[0][1] >= k:
            if top[0][0] == ref[c]:
                right += 1
            else:
                wrong += 1
                wrong_cases.append(c)
        else:
            none += 1
            none_cases.append(c)
    assert right + wrong + none == N
    return right, wrong, none, wrong_cases, none_cases


def config(stats, price, panel, k, cases, ref):
    att = sum(stats[m]["attempts"] for m in panel)
    fail = sum(stats[m]["failures"] for m in panel)
    known = sum(stats[m]["known"] for m in panel)
    costed = sum(stats[m]["known"] for m in panel if stats[m]["known"] and price.get(m))
    costs = [cost(stats[m], price.get(m)) for m in panel]
    sub = sum(x for x in costs if x is not None)
    total = None if any(x is None for x in costs) else sub
    r, w, n0, wc, nc = outcome(stats, panel, k, cases, ref)
    return dict(att=att, fail=fail, known=known, costed=costed, sub=sub, total=total,
                per_q=None if total is None else total / N, r=r, w=w, n0=n0, wc=wc, nc=nc)


def wilson(k, n=N, z=Z):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), centre + half


def fmt(x, nd=7):
    return "N/A" if x is None else f"{x:.{nd}f}"


def table(title, rows, price, ref, E, A):
    stats = per_model(rows)
    cases = sorted(ref)
    print(f"== {title} ==")
    print(f"{'configuration':54} {'att':>4} {'fail':>4} {'known':>5} {'coverage':>8} {'cost_20q':>10} {'known_sub':>10} {'per_q':>10}  R/W/none  wrong / no answer")
    out = {}
    lines = [(m, (m,), 1) for m in SINGLES] + [(f"{n}: " + " + ".join(m.split('/')[1] for m in p), p, 2) for n, p in PANELS]
    for name, panel, k in lines:
        c = config(stats, price, panel, k, cases, ref)
        out[name if k == 1 else name.split(":")[0]] = c
        cov = f"{c['costed']}/{c['known']}" if c["known"] else "N/A"
        print(f"{name:54} {c['att']:>4} {c['fail']:>4} {c['known']:>5} {cov:>8} {fmt(c['total']):>10} {fmt(c['sub']):>10} {fmt(c['per_q']):>10}  "
              f"{c['r']}/{c['w']}/{c['n0']}  {' '.join(c['wc']) or '-'} / {' '.join(c['nc']) or '-'}")
    print(f"\nTotal cost per question, E = {E:g} USD per error, A = {A:g} USD per question with no answer:")
    print("  total = calls / 20 + wrong / 20 x E + no answer / 20 x A")
    for name in (M20, M120, LING, "TD 2 panel", "day panel"):
        c = out[name]
        part = c["w"] / N * E + c["n0"] / N * A
        tot = "N/A (calls N/A)" if c["per_q"] is None else f"{c['per_q'] + part:.7f}"
        print(f"  {name:40} calls {fmt(c['per_q']):>10} + {c['w']}/20 x {E:g} + {c['n0']}/20 x {A:g} = errors+abstentions {part:.4f}  total {tot}")
    print()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--error-cost", type=float, default=50.0, help="E, USD per wrong answer (pair B)")
    ap.add_argument("--abstention-cost", type=float, default=5.0, help="A, USD per question with no answer (pair B)")
    args = ap.parse_args()
    E, A = args.error_cost, args.abstention_cost

    rows = read(TRACES) + read(DAY_TRACES)
    price = prices()
    ref = {}
    for r in rows:
        if r["reference"] != "":
            ref[r["case_id"]] = r["reference"]

    base = table("Data of the day (prices 2026-12-02, USD excl. tax)", rows, price, ref, E, A)

    print("== Wilson 95 % intervals, n = 20 ==")
    for k in range(5):
        lo, hi = wilson(k)
        print(f"{k}/20 wrong: {lo:.1%} to {hi:.1%}")

    print("\n== Tipping point 1: gpt-oss-20b alone vs gpt-oss-120b alone, moving number = E (USD per error) ==")
    a, b = base[M20], base[M120]
    e_star = (b["per_q"] - a["per_q"] + (b["n0"] - a["n0"]) / N * A) / ((a["w"] - b["w"]) / N)
    print(f"cost_20b = {a['per_q']:.7f} + {a['w']}/20 x E ; cost_120b = {b['per_q']:.7f} + {b['w']}/20 x E  (no answer: {a['n0']} and {b['n0']} of 20)")
    print(f"E* = ({b['per_q']:.7f} - {a['per_q']:.7f}) / ({a['w']}/20 - {b['w']}/20) = {e_star:.5f} USD per error")
    print(f"Use case E = {E:g} USD is {E / e_star:,.0f} times E*: gpt-oss-120b alone is the cheaper of the two")

    print("\n== Tipping point 2: gpt-oss-120b alone vs day panel, same outcome, moving number = price of the day model ==")
    d = base["day panel"]
    print(f"day panel: {d['r']}/{d['w']}/{d['n0']}, known calls {d['sub'] / N:.7f} USD/q ; gpt-oss-120b alone: {b['r']}/{b['w']}/{b['n0']}, {b['per_q']:.7f} USD/q")
    print(f"equal when the day-model calls cost {(b['per_q'] - d['sub'] / N):.7f} USD/q < 0: no tipping point for any price >= 0")

    print(f"\n== Decision read at the upper bound of the wrong-answer rate, E = {E:g} USD ==")
    for name in (M120, M20):
        c = base[name]
        lo, hi = wilson(c["w"])
        print(f"{name:22} {c['w']}/20 -> 95 % interval {lo:.1%} to {hi:.1%}; errors per question "
              f"observed {c['w'] / N * E:.4f}, at the upper bound {hi * E:.4f} USD; total at the upper bound {c['per_q'] + hi * E + c['n0'] / N * A:.4f} USD")

    print("\n")
    mod = table("Modified case of the day: openai/gpt-oss-120b withdrawn (HTTP 404, no token)", withdraw(rows, M120), price, ref, E, A)

    print("== Modified case, tipping point: gpt-oss-20b alone vs day panel (20b + day model), moving number = E ==")
    a, d = mod[M20], mod["day panel"]
    print(f"cost_20b = {a['per_q']:.7f} + {a['w']}/20 x E + {a['n0']}/20 x A ; "
          f"cost_panel = {d['sub'] / N:.7f} + p + {d['w']}/20 x E + {d['n0']}/20 x A, p = day-model calls per question (N/A)")
    base_e = ((d["n0"] - a["n0"]) / N * A) / ((a["w"] - d["w"]) / N)
    print(f"E* = ({d['n0'] - a['n0']}/20 x {A:g} + p) / ({a['w']}/20 - {d['w']}/20) = {base_e:.4f} + {N / (a['w'] - d['w']):g} x p USD per error")
    print(f"With p = 0: E* = {base_e:.4f} USD. The panel stays cheaper at E = {E:g} USD as long as p < {(E - base_e) * (a['w'] - d['w']) / N:.4f} USD per question")

    print("\n== Modified case, tipping point: gpt-oss-20b alone vs nothing answered (120b alone: every question to a person) ==")
    w = mod[M120]
    e2 = (w["n0"] / N * A - a["per_q"]) / (a["w"] / N)
    print(f"0 + {w['n0']}/20 x A = {a['per_q']:.7f} + {a['w']}/20 x E  =>  E* = {e2:.4f} USD per error")


if __name__ == "__main__":
    main()
