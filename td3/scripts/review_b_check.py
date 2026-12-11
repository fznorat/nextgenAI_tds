#!/usr/bin/env python3
"""TD 3, step 4: pair B's recomputation of the tipping points of pair C (td3/analysis.md, td3/outputs/analysis_c.txt).

Plain Python, standard library only, no network call. Independent of td3/scripts/analysis_c.py: it reads the
committed traces and prices itself and re-implements the 2-of-3 vote (two identical values among three
members win; a member with no value stays in n and does not vote). Run from the repository root:
    python td3/scripts/review_b_check.py            # output saved in td3/outputs/review_b_check.txt

E = 50 USD per wrong answer and A = 5 USD per abstention are the values of td3/decision.md (pair B).
Written with Claude (AI) at the request of PERKINS Luca on 2026-12-11 for pair B; pair B must confirm it.
"""
import csv
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
E, A = 50.0, 5.0
M120, M20, LING = "openai/gpt-oss-120b", "openai/gpt-oss-20b", "inclusionai/ling-3.0-flash-sante:free"


def read(path):
    with open(ROOT / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


rows = read("td1/data/traces/traces-td1.csv") + read("td3/data/traces-day-model.csv")
price = {r["model_id"]: (float(r["input_usd_per_million"]), float(r["output_usd_per_million"]))
         for r in read("td3/data/day-prices.csv") if r["input_usd_per_million"] != "N/A"}

final, cost = {}, {}
for r in rows:
    m, c = r["model_requested"], r["case_id"]
    if (m, c) not in final or int(r["attempts"] or 1) >= int(final[(m, c)]["attempts"] or 1):
        final[(m, c)] = r
    if m in price and r["tokens_prompt"] != "" and r["tokens_completion"] != "":
        cost[m] = cost.get(m, 0.0) + (int(r["tokens_prompt"]) * price[m][0] + int(r["tokens_completion"]) * price[m][1]) / 1e6

cases = sorted({c for (_, c) in final if c.startswith("C")})
assert len(cases) == 20


def value(m, c):
    r = final[(m, c)]
    return int(r["value"]) if r["verdict"] in ("correct", "incorrect") and r["value"] != "" else None


ref = {c: int(final[(M120, c)]["reference"]) for c in cases}


def outcomes(decisions):
    wrong = sum(1 for c, v in decisions.items() if v is not None and v != ref[c])
    none = sum(1 for v in decisions.values() if v is None)
    return 20 - wrong - none, wrong, none


def vote_2_of_3(members, c):
    counts = Counter(v for v in (value(m, c) for m in members) if v is not None)
    top = counts.most_common(1)
    return top[0][0] if top and top[0][1] >= 2 else None


def wilson(k, n=20, z=1.96):
    p = k / n
    d = 1 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - half) / d, (centre + half) / d


single = {m: outcomes({c: value(m, c) for c in cases}) for m in (M20, M120)}
p20, p120 = cost[M20] / 20, cost[M120] / 20
w20, w120 = single[M20][1], single[M120][1]
print("1. Single models, final attempts, retries counted in the cost")
print("   20b  right/wrong/none", single[M20], "cost per question %.7f" % p20)
print("   120b right/wrong/none", single[M120], "cost per question %.7f" % p120)

e_star = (p120 - p20) / ((w20 - w120) / 20)
print("\n2. Tipping point 1 (20b alone vs 120b alone)")
print("   E* = (%.7f - %.7f) / (%d/20 - %d/20) = %.5f USD per error" % (p120, p20, w20, w120, e_star))
print("   E = %g is %s times E*" % (E, format(round(E / e_star), ",")))
print("   totals at E = %g: 20b %.7f, 120b %.7f" % (E, p20 + w20 / 20 * E, p120 + w120 / 20 * E))

day = {c: vote_2_of_3([M120, M20, LING], c) for c in cases}
print("\n3. Tipping point 2 (120b alone vs the day panel, same outcome)")
print("   day panel right/wrong/none", outcomes(day), "known calls per question %.7f (day model counted 0)" % (p120 + p20))
print("   120b alone known calls per question %.7f -> no price >= 0 of the day model makes the panel cheaper" % p120)

print("\n4. Wilson 95 % interval, n = 20")
for k in (0, 1, 2):
    lo, hi = wilson(k)
    lo = max(lo, 0.0)
    print("   %d/20: %.1f %% to %.1f %%, error part at the upper bound %.2f USD per question" % (k, 100 * lo, 100 * hi, hi * E))
hi0, hi1, hi2 = wilson(0)[1], wilson(1)[1], wilson(2)[1]
print("   recommended routing rule (0 wrong, 2 none): %.2f + %.2f = %.2f USD/q; 120b alone %.2f; 20b alone %.2f"
      % (hi0 * E, 2 / 20 * A, hi0 * E + 2 / 20 * A, hi1 * E + p120, hi2 * E + p20))
print("   routing rule beats 120b at the upper bounds while its own calls cost less than %.2f USD/q"
      % (hi1 * E + p120 - hi0 * E - 2 / 20 * A))

print("\n5. Modified case: gpt-oss-120b withdrawn (it answers nothing and stays in n, it does not vote)")
panel = {c: vote_2_of_3([M20, LING], c) for c in cases}   # n = 3, k = 2, 120b is a non-voting member
r_p, w_p, n_p = outcomes(panel)
print("   day panel right/wrong/none", (r_p, w_p, n_p), "(pair C: 16/0/4)")
e_panel = (n_p / 20 * A) / ((w20 - w_p) / 20)
print("   20b alone vs day panel: E* = (%d/20 x %g + p) / (%d/20 - %d/20) = %.4f + %d x p USD per error"
      % (n_p, A, w20, w_p, e_panel, 20 / (w20 - w_p)))
print("   panel cheaper at E = %g while p < %.4f USD per question" % (E, (E - e_panel) * (w20 - w_p) / 20))
e_none = (A - p20) / (w20 / 20)
print("   20b alone vs answering nothing: 20/20 x A = %g = %.7f + %d/20 x E -> E* = %.4f USD per error" % (A, p20, w20, e_none))
print("   total of the withdrawn model alone: 0 + 20/20 x %g = %g USD/q; 20b alone %.7f USD/q" % (A, A, p20 + w20 / 20 * E))

print("\n6. Comparison with outputs/analysis_c.txt and analysis.md (text found = same figure)")
text = (ROOT / "td3/outputs/analysis_c.txt").read_text(encoding="utf-8") + (ROOT / "td3/analysis.md").read_text(encoding="utf-8")
checks = [
    ("E* of tipping point 1", "%.5f" % e_star), ("E over E*", format(round(E / e_star), ",") + " times E*"),
    ("20b per question", "%.7f" % p20), ("120b per question", "%.7f" % p120),
    ("day panel known calls", "%.7f" % (p120 + p20)), ("Wilson 1/20", "%.1f%% to %.1f%%" % (100 * wilson(1)[0], 100 * wilson(1)[1])),
    ("modified panel outcome", "16/0/4"), ("modified E* with p = 0", "%.4f USD" % e_panel),
    ("E* against answering nothing", "%.4f" % e_none),
]
diff = 0
for name, token in checks:
    ok = token in text
    diff += 0 if ok else 1
    print("   [%s] %s: %s" % ("OK " if ok else "DIFF", name, token))
print("\nRESULT: %d difference with pair C on the figures checked above" % diff)
