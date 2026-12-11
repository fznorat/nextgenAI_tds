"""TD 3, pair A: cross-review of pair B's decision (td3/decision.md). Plain Python, no network.

Recomputes, from the committed traces and prices only (not from pair B's script nor from ours):
  1. outcomes and API-equivalent cost of gpt-oss-20b alone and gpt-oss-120b alone,
  2. their total cost per question with E = 50 USD per wrong answer and A = 5 USD per abstention,
  3. the break-even error cost E* between the two,
  4. the business cost of the routing line from its outcomes (18 right, 0 wrong, 2 no answer),
  5. the Wilson 95 % upper bounds quoted in section 4 and the conditional threshold on r.
Run from the repository root:  python3 td3/scripts/review_a_check.py
"""
import csv, math

E, A, Z = 50.0, 5.0, 1.96
PRICE = {}
for r in csv.DictReader(open("td3/data/day-prices.csv", encoding = "utf-8", newline = "")):
    if r["input_usd_per_million"] != "N/A":
        PRICE[r["provider"] + ":" + r["model_id"]] = (float(r["input_usd_per_million"]), float(r["output_usd_per_million"]))
reference = {r["case_id"]: int(r["revenue_cents"]) for r in csv.DictReader(open("td1/data/references/reference-td1.csv", encoding = "utf-8", newline = ""))}
rows = [r for r in csv.DictReader(open("td1/data/traces/traces-td1.csv", encoding = "utf-8", newline = "")) if r["nature"] == "real"]

def single(model):
    cell = [r for r in rows if r["provider"] + ":" + r["model_requested"] == model]
    final = {}
    for r in cell:                                   # last attempt of each question settles the outcome
        if r["case_id"] not in final or int(r["attempts"]) >= int(final[r["case_id"]]["attempts"]):
            final[r["case_id"]] = r
    right = wrong = none = 0
    for case in sorted(reference):
        r = final[case]
        if r["verdict"] in ("correct", "incorrect") and r["value"] != "":
            if int(float(r["value"])) == reference[case]: right += 1
            else: wrong += 1
        else: none += 1
    price = PRICE[model]
    cost = sum((int(r["tokens_prompt"]) * price[0] + int(r["tokens_completion"]) * price[1]) / 1e6 for r in cell if r["http_status"] == "200")
    return len(cell), right, wrong, none, cost

def wilson_upper(k, n = 20):
    p = k / n
    return (p + Z * Z / (2 * n) + Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))) / (1 + Z * Z / n)

totals = {}
for model in ("groq:openai/gpt-oss-20b", "groq:openai/gpt-oss-120b"):
    attempts, right, wrong, none, cost = single(model)
    per_q = cost / 20
    total = per_q + wrong / 20 * E + none / 20 * A
    totals[model] = per_q
    print(model, "| attempts", attempts, "| right/wrong/none", right, wrong, none, "| API total %.9f" % cost, "| per question %.9f" % per_q, "| business %.2f" % (wrong / 20 * E + none / 20 * A), "| total per question %.9f" % total)

estar = 20 * (totals["groq:openai/gpt-oss-120b"] - totals["groq:openai/gpt-oss-20b"])
print("E* (20B versus 120B) = 20 x (%.9f - %.9f) = %.8f USD per error" % (totals["groq:openai/gpt-oss-120b"], totals["groq:openai/gpt-oss-20b"], estar))
routing_business = 0 / 20 * E + 2 / 20 * A
print("routing, 18 right / 0 wrong / 2 no answer: business cost = 0/20 x 50 + 2/20 x 5 = %.2f USD per question" % routing_business)
c120 = totals["groq:openai/gpt-oss-120b"] + 1 / 20 * E
print("routing is cheaper than 120B alone if r + %.2f < %.9f, that is r < %.9f USD per question" % (routing_business, c120, c120 - routing_business))
for k in (0, 1):
    up = wilson_upper(k)
    print("Wilson 95%% upper bound for %d wrong of 20: %.1f %% -> upper-bound error cost %.2f USD per question" % (k, up * 100, up * E))
