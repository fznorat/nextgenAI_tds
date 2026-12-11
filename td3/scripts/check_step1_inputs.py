#!/usr/bin/env python3
"""TD 3, pair A (step 1): independent recomputation of the figures the configuration table is built on.

Pair C's `analysis_c.py` computes the same quantities for its own analysis (step 3), and
`td3/analysis.md` states that they must equal the lines of pair A's table. This script is pair A
checking those inputs before they go into the table. It is not the step 4 cross-review: pair A
reviews pair B's work in `td3/review-A.md`, and pair C reviews pair A's table in `td3/review-C.md`.

Reads only committed files, no network call. Run from the repository root:
    python td3/scripts/check_step1_inputs.py

This is not a re-run of pair C's script: it recomputes the same quantities by a different route,
so that agreement means something. The differences of method are deliberate:

* the verdict of a cell is recomputed from `value` against `reference`, instead of trusting the
  `verdict` column written at collection time (the column is then compared with the recomputation);
* the final attempt of a cell is the row with the highest `attempts`, and a tie is reported
  instead of being resolved silently;
* the 2-of-3 vote is counted from scratch (a cell with no value stays in n and does not vote);
* the Wilson bounds use the other algebraic arrangement of the same interval;
* the tipping point is solved by substitution and checked by evaluating both configurations at E*.

Exit code 0 when every check passes, 1 when at least one fails.
"""
import csv
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACES = ROOT / "td1/data/traces/traces-td1.csv"
DAY_TRACES = ROOT / "td3/data/traces-day-model.csv"
PRICES = ROOT / "td3/data/day-prices.csv"
N = 20
Z = 1.96

M20 = "openai/gpt-oss-20b"
M120 = "openai/gpt-oss-120b"
LING = "inclusionai/ling-3.0-flash-sante:free"
COHERE = "cohere/north-mini-code:free"
QWEN = "qwen/qwen3.8-27b"
DOTS = "dots-studio/dots-3-note-preview:free"
MODELS = (M20, M120, LING, COHERE, QWEN, DOTS)

# The figures published by pair C in td3/analysis.md and td3/outputs/analysis_c.txt.
EXPECTED = {
    "cost_20q": {M20: 0.0041123, M120: 0.0076821, QWEN: 0.0211064},
    "per_q": {M20: 0.0002056, M120: 0.0003841, QWEN: 0.0010553},
    "rwn": {
        M20: (18, 2, 0),
        M120: (19, 1, 0),
        LING: (18, 2, 0),
        COHERE: (13, 6, 1),
        QWEN: (15, 4, 1),
        DOTS: (15, 4, 1),
    },
    "attempts": {M20: 21, M120: 20, LING: 20, COHERE: 20, QWEN: 25, DOTS: 20},
    "panels": {
        "TD 2 panel": {"rwn": (16, 2, 2), "wrong": ["C10", "C15"], "subtotal": 0.0287885,
                       "coverage": (45, 65)},
        "day panel": {"rwn": (19, 1, 0), "wrong": ["C19"], "subtotal": 0.0117944,
                      "coverage": (41, 61)},
    },
    "wilson": {0: (0.000, 0.161), 1: (0.009, 0.236), 2: (0.028, 0.301), 3: (0.052, 0.360)},
    "e_star": 0.00357,
}

failures = []
notes = []


def check(label, ok, got, want):
    """Record one comparison and print it."""
    print(f"  [{'OK ' if ok else 'FAIL'}] {label}: got {got}, pair C {want}")
    if not ok:
        failures.append(label)


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_prices():
    """model_id -> (input price, output price, date) or None when no paid route is documented."""
    out = {}
    for row in read(PRICES):
        try:
            out[row["model_id"]] = (float(row["input_usd_per_million"]),
                                    float(row["output_usd_per_million"]),
                                    row["price_date"])
        except ValueError:
            out[row["model_id"]] = None
    return out


def final_rows(rows):
    """(model, case) -> the row of the last attempt; ties are reported, not resolved."""
    by_cell = defaultdict(list)
    for row in rows:
        by_cell[(row["model_requested"], row["case_id"])].append(row)
    finals = {}
    for key, attempts in by_cell.items():
        top = max(int(r["attempts"] or 1) for r in attempts)
        tied = [r for r in attempts if int(r["attempts"] or 1) == top]
        if len(tied) > 1:
            notes.append(f"{key[0]} {key[1]}: {len(tied)} rows share attempts={top}, last one kept")
        finals[key] = tied[-1]
    return finals


def recomputed_verdict(row):
    """correct / incorrect / no value, from the value against the reference."""
    if row["value"] == "":
        return "no value"
    return "correct" if row["value"] == row["reference"] else "incorrect"


def tokens_and_attempts(rows):
    """model -> attempts, attempts with both token counters, input and output tokens."""
    agg = defaultdict(lambda: {"attempts": 0, "known": 0, "tin": 0, "tout": 0})
    for row in rows:
        a = agg[row["model_requested"]]
        a["attempts"] += 1
        if row["tokens_prompt"] and row["tokens_completion"]:
            a["known"] += 1
            a["tin"] += int(row["tokens_prompt"])
            a["tout"] += int(row["tokens_completion"])
    return agg


def vote_2of3(finals, panel, cases, refs):
    """Right, wrong and no-answer counts of a 2-of-3 quorum, and the wrong cases."""
    right = wrong = none = 0
    wrong_cases = []
    for case in cases:
        tally = defaultdict(int)
        for model in panel:
            value = finals[(model, case)]["value"]
            if value != "":
                tally[value] += 1
        winner = max(tally.items(), key=lambda kv: kv[1], default=None)
        if winner is None or winner[1] < 2:
            none += 1
        elif winner[0] == refs[case]:
            right += 1
        else:
            wrong += 1
            wrong_cases.append(case)
    return right, wrong, none, wrong_cases


def wilson(k, n=N, z=Z):
    """95 % Wilson interval, written as the two roots of the score equation."""
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def main():
    rows = read(TRACES) + read(DAY_TRACES)
    rows = [r for r in rows if r["model_requested"] in MODELS]
    prices = load_prices()
    finals = final_rows(rows)
    agg = tokens_and_attempts(rows)
    cases = sorted({r["case_id"] for r in rows})

    print(f"Pair A independent check of pair C's analysis_c.py — {len(rows)} attempts read")
    print(f"inputs: {TRACES.name} + {DAY_TRACES.name}, prices {PRICES.name}\n")

    # The reference of a question must be the same on every model, otherwise no vote can be scored.
    refs = {}
    for case in cases:
        values = {finals[(m, case)]["reference"] for m in MODELS if (m, case) in finals}
        if len(values) != 1:
            failures.append(f"reference of {case} differs between models: {values}")
        refs[case] = values.pop() if len(values) == 1 else None
    print(f"== Reference values ==\n  [{'OK ' if not failures else 'FAIL'}] "
          f"one reference per question on all six models, {len(cases)} questions\n")

    if len(cases) != N:
        failures.append(f"{len(cases)} questions instead of {N}")

    # The verdict column against the value/reference recomputation.
    print("== Verdict column recomputed from value against reference ==")
    mismatch = []
    for (model, case), row in sorted(finals.items()):
        mine = recomputed_verdict(row)
        theirs = row["verdict"]
        same = (mine == "correct" and theirs == "correct") or \
               (mine == "incorrect" and theirs == "incorrect") or \
               (mine == "no value" and theirs not in ("correct", "incorrect"))
        if not same:
            mismatch.append(f"{model} {case}: recomputed {mine}, column {theirs}")
    check("120 final cells agree with the verdict column", not mismatch,
          f"{len(finals) - len(mismatch)}/{len(finals)} agree", "all agree")
    for m in mismatch:
        print(f"         {m}")
    print()

    print("== Single models: attempts, cost and right/wrong/no answer ==")
    single = {}
    for model in MODELS:
        a = agg[model]
        price = prices.get(model)
        cost = None if price is None else a["tin"] * price[0] / 1e6 + a["tout"] * price[1] / 1e6
        tally = defaultdict(int)
        for case in cases:
            tally[recomputed_verdict(finals[(model, case)])] += 1
        rwn = (tally["correct"], tally["incorrect"], tally["no value"])
        single[model] = (cost, rwn)

        short = model.split("/")[-1]
        check(f"{short} attempts", a["attempts"] == EXPECTED["attempts"][model],
              a["attempts"], EXPECTED["attempts"][model])
        check(f"{short} right/wrong/no answer", rwn == EXPECTED["rwn"][model],
              "/".join(map(str, rwn)), "/".join(map(str, EXPECTED["rwn"][model])))
        if model in EXPECTED["cost_20q"]:
            want = EXPECTED["cost_20q"][model]
            check(f"{short} cost on 20 q (USD)", abs(cost - want) < 5e-8,
                  f"{cost:.7f}", f"{want:.7f}")
            want_q = EXPECTED["per_q"][model]
            check(f"{short} cost per question (USD)", abs(cost / N - want_q) < 5e-8,
                  f"{cost / N:.7f}", f"{want_q:.7f}")
        else:
            check(f"{short} price", cost is None, "N/A (no paid route)", "N/A (no paid route)")
        if rwn[0] + rwn[1] + rwn[2] != N:
            failures.append(f"{short}: right + wrong + no answer != {N}")
    print()

    print("== 2-of-3 panels ==")
    for name, panel in (("TD 2 panel", (M120, COHERE, QWEN)), ("day panel", (M120, M20, LING))):
        want = EXPECTED["panels"][name]
        right, wrong, none, wrong_cases = vote_2of3(finals, panel, cases, refs)
        subtotal = sum(agg[m]["tin"] * prices[m][0] / 1e6 + agg[m]["tout"] * prices[m][1] / 1e6
                       for m in panel if prices.get(m))
        priced = sum(agg[m]["attempts"] for m in panel if prices.get(m))
        total = sum(agg[m]["attempts"] for m in panel)

        check(f"{name} right/wrong/no answer", (right, wrong, none) == want["rwn"],
              f"{right}/{wrong}/{none}", "/".join(map(str, want["rwn"])))
        check(f"{name} wrong questions", wrong_cases == want["wrong"],
              wrong_cases or "-", want["wrong"])
        check(f"{name} known subtotal (USD)", abs(subtotal - want["subtotal"]) < 5e-8,
              f"{subtotal:.7f}", f"{want['subtotal']:.7f}")
        check(f"{name} coverage", (priced, total) == want["coverage"],
              f"{priced}/{total}", "/".join(map(str, want["coverage"])))
        if right + wrong + none != N:
            failures.append(f"{name}: right + wrong + no answer != {N}")
        if not any(prices.get(m) is None for m in panel):
            failures.append(f"{name}: every member is priced, the total should not be N/A")
    print()

    print("== Wilson 95 % intervals, n = 20 ==")
    for k, want in EXPECTED["wilson"].items():
        lo, hi = wilson(k)
        check(f"{k}/20 wrong", abs(lo - want[0]) < 5e-4 and abs(hi - want[1]) < 5e-4,
              f"{lo:.1%} to {hi:.1%}", f"{want[0]:.1%} to {want[1]:.1%}")
    print()

    print("== Tipping point, 20b alone against 120b alone ==")
    c20, (_, w20, _) = single[M20]
    c120, (_, w120, _) = single[M120]
    p20, p120 = c20 / N, c120 / N
    e_star = (p120 - p20) / (w20 / N - w120 / N)
    check("E* (USD per error)", abs(e_star - EXPECTED["e_star"]) < 5e-6,
          f"{e_star:.5f}", f"{EXPECTED['e_star']:.5f}")
    # At E* the two configurations must cost the same; this is the check of the substitution.
    at_20 = p20 + (w20 / N) * e_star
    at_120 = p120 + (w120 / N) * e_star
    check("both configurations cost the same at E*", abs(at_20 - at_120) < 1e-12,
          f"{at_20:.9f} and {at_120:.9f}", "equal")
    print()

    if notes:
        print("== Notes ==")
        for note in notes:
            print(f"  - {note}")
        print()

    if failures:
        print(f"RESULT: {len(failures)} difference(s) with pair C")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("RESULT: 0 difference with pair C on every figure checked above")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
