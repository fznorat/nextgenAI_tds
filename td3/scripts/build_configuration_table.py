#!/usr/bin/env python3
"""TD 3, step 1 (pair A): build the configuration table on the data of the day.

Reads only committed files, makes no network call. Run from the repository root:

    python td3/scripts/build_configuration_table.py            # writes the CSV, prints the summary
    python td3/scripts/build_configuration_table.py --print     # print only, write nothing

Inputs
    td1/data/traces/traces-td1.csv    106 real attempts on the five TD 1 models
    td3/data/traces-day-model.csv     20 replayed attempts on the day model
    td3/data/day-prices.csv           prices of the day, 2026-12-02, with their source
    td2/C/scripts/atelier-routage-td2.py   the routing rule of TD 2 (read, restated below)

Output
    td3/analysis/csv/configuration-comparison.csv

Columns follow the kit template `templates/configuration-comparison-en.csv`, extended with the
columns the step 1 statement names (costed_attempts, input/output tokens, known subtotal, cost per
question, the evidence of the real spend, the price date and source) and with `coverage`, which the
statement requires on every line.

Rules applied (step 1 statement, and `methode-cout-en.md` steps 1 to 4):

* one call costs (input tokens x input price + output tokens x output price) / 1e6; output tokens
  are counted once, because on the Groq routes of the kit the reasoning tokens are already inside
  `tokens_completion`;
* every call is counted in `attempts`, retries included, and every member of a quorum counts;
* a call refused before any answer has no token counter: it stays in `attempts`, it is counted in
  `access_failures`, and it costs 0;
* a call that returned an answer is paid even when the answer is wrong or could not be executed;
* the total is N/A as soon as one call cannot be costed; the sum of the calls that can be costed is
  then written as a known subtotal, never as the cost of the configuration;
* coverage is costed_attempts / known_usage_attempts;
* the cost per question divides by the twenty questions asked, not by the answers returned;
* real spend is a separate column, never added to the API equivalent. `cost_native` is used when the
  provider supplies it. It is empty on the three Groq routes, but those calls ran on the Groq Free
  plan (`td1/analysis/csv/five-model-summary-en.csv`, column `access_used`; confirmed by PERKINS Luca,
  pair A, on 2026-12-11; no invoice is committed), so their real spend is 0. A route with an empty
  `cost_native` and no such evidence stays N/A, not 0 (`methode-cout-en.md`, step 3).
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACES = ROOT / "td1/data/traces/traces-td1.csv"
DAY_TRACES = ROOT / "td3/data/traces-day-model.csv"
PRICES = ROOT / "td3/data/day-prices.csv"
OUT_CSV = ROOT / "td3/analysis/csv/configuration-comparison.csv"
N_QUESTIONS = 20

M120 = "openai/gpt-oss-120b"
M20 = "openai/gpt-oss-20b"
QWEN = "qwen/qwen3.8-27b"
COHERE = "cohere/north-mini-code:free"
DOTS = "dots-studio/dots-3-note-preview:free"
DAY = "inclusionai/ling-3.0-flash-sante:free"

TRACE_OF = {DAY: "td3/data/traces-day-model.csv"}     # everything else is the TD 1 trace file
TD1_FILE = "td1/data/traces/traces-td1.csv"

# --------------------------------------------------------------------------
# The routing rule of TD 2, restated from td2/C/scripts/atelier-routage-td2.py.
# Families and cases: td2/C/outputs/routing/rule-table.md.
# --------------------------------------------------------------------------
FAMILIES = {
    "F1":  {"label": "period",                        "cases": ["C01", "C04", "C05", "C06", "C07", "C20"]},
    "F2":  {"label": "completed age on a reference date", "cases": ["C02", "C08", "C09", "C11"]},
    "F2b": {"label": "age at the time of the order",  "cases": ["C10"]},
    "F3":  {"label": "product list",                  "cases": ["C03", "C12", "C13", "C14"]},
    "F4":  {"label": "combined filters",              "cases": ["C15", "C16", "C17", "C18", "C19"]},
}
FIRST_CALL = {"F1": M20, "F2": M120, "F2b": M20, "F3": M20, "F4": M20}
PANEL = {
    "F1":  [M120, QWEN, DOTS],
    "F2":  [M120, QWEN, DOTS],
    "F2b": None,                                       # no vote admissible on this family
    "F3":  [M120, COHERE, DOTS],
    "F4":  [M120, M20, COHERE, QWEN, DOTS],            # the five free routes
}
CHECK = {
    "F1":  {"dashboard": "none",         "customer": "quorum_2of3", "payout": "reference"},
    "F2":  {"dashboard": "none",         "customer": "quorum_2of3", "payout": "reference"},
    "F2b": {"dashboard": "reference",    "customer": "reference",   "payout": "reference"},
    "F3":  {"dashboard": "none",         "customer": "quorum_2of3", "payout": "reference"},
    "F4":  {"dashboard": "quorum_3of5",  "customer": "quorum_3of5", "payout": "reference"},
}
# "If unavailable" column of td2/C/outputs/routing/rule-table.md, in order. The paid route
# groq-developer:openai/gpt-oss-120b is the same model as groq:openai/gpt-oss-120b, so it is
# withdrawn with it and never acts as a fallback here.
FALLBACK = {
    "F1":  [M120, QWEN, COHERE, DOTS],
    "F2":  [QWEN],
    "F2b": [M120],
    "F3":  [M120, COHERE, DOTS],
    "F4":  [],                                         # defer, then billed route, then abstain
}

# Models withdrawn by the provider: every call is refused before any answer (HTTP 404), it stays
# in attempts, goes into access_failures, carries no token counter and costs 0.
WITHDRAWN = set()


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_prices():
    """model -> (input price, output price, date, source) or None when no paid route is documented."""
    out = {}
    for row in read(PRICES):
        try:
            out[row["model_id"]] = (float(row["input_usd_per_million"]),
                                    float(row["output_usd_per_million"]),
                                    row["price_date"], row["price_source"])
        except ValueError:
            out[row["model_id"]] = None
    return out


def has_tokens(row):
    return bool(row["tokens_prompt"]) and bool(row["tokens_completion"])


def load_traces():
    """(model, case) -> every attempt, and (model, case) -> the final attempt."""
    rows = read(TRACES) + read(DAY_TRACES)
    attempts = defaultdict(list)
    for row in rows:
        attempts[(row["model_requested"], row["case_id"])].append(row)
    finals = {}
    for key, group in attempts.items():
        finals[key] = max(group, key=lambda r: int(r["attempts"] or 1))
    return attempts, finals


def value_of(row):
    """The value a cell answers with, or None when the SQL produced no value."""
    return row["value"] if row["value"] != "" else None


def answer_of(finals, model, case):
    """What a model returns on a question. A withdrawn model returns nothing at all."""
    if model in WITHDRAWN:
        return None
    return value_of(finals[(model, case)])


def vote(finals, panel, case, k):
    """A k-of-n quorum on `panel`: the winning value, or None when no value reaches k.

    A withdrawn member stays in n and does not vote: k is unchanged, so a 2-of-3 whose third
    member is withdrawn needs the two others to agree.
    """
    tally = defaultdict(int)
    for model in panel:
        v = answer_of(finals, model, case)
        if v is not None:
            tally[v] += 1
    if not tally:
        return None
    best, votes = max(tally.items(), key=lambda kv: kv[1])
    return best if votes >= k else None


def rule_plan(use):
    """case -> (models actually called, the check applied, the family).

    When the first call is withdrawn, the rule moves to the next model of its "If unavailable"
    chain, and both calls are counted: the refused one and the one that answers. When the chain
    holds no available model, the rule abstains and only the refused call is counted.
    """
    plan = {}
    for family, spec in FAMILIES.items():
        check = CHECK[family][use]
        for case in spec["cases"]:
            if check == "quorum_2of3":
                models = list(PANEL[family])            # a withdrawn member stays in n
            elif check == "quorum_3of5":
                models = list(PANEL["F4"])
            else:                                       # none, reference: the first call only
                first = FIRST_CALL[family]
                models = [first]
                if first in WITHDRAWN:
                    nxt = next((m for m in FALLBACK[family] if m not in WITHDRAWN), None)
                    if nxt is not None:
                        models.append(nxt)              # the refused call plus the next model
            plan[case] = (models, check, family)
    return plan


def outcome_single(finals, model, case, reference):
    v = answer_of(finals, model, case)
    if v is None:
        return "abstention"
    return "correct" if v == reference else "incorrect"


def outcome_rule(finals, case, models, check, reference):
    """What the rule returns on one question. `models[-1]` is the model expected to answer:
    on a withdrawn first call it is the next model of the chain."""
    if check == "none":
        return outcome_single(finals, models[-1], case, reference)
    if check == "reference":
        # The deterministic check recomputes the reference and rejects a value that disagrees.
        # A rejected value leaves the question without an answer: a check detects, it does not answer.
        v = answer_of(finals, models[-1], case)
        if v is None:
            return "abstention"
        return "correct" if v == reference else "abstention"
    k = 2 if check == "quorum_2of3" else 3
    v = vote(finals, models, case, k)
    if v is None:
        return "abstention"
    return "correct" if v == reference else "incorrect"


REFUSED = {"tokens_prompt": "", "tokens_completion": "", "latency_ms": "", "cost_native": "",
           "http_status": "404", "value": "", "verdict": "access_failure", "attempts": "1"}


def measure(attempts, prices, calls):
    """Count and cost a list of (model, case) calls. `calls` may repeat a model across cases.

    A call to a withdrawn model is one refused call: no token counter, no cost, and the retries of
    the original run do not happen, because the refusal comes before any answer.
    """
    rows = []
    for model, case in calls:
        if model in WITHDRAWN:
            rows.append(dict(REFUSED, model_requested=model, case_id=case))
        else:
            rows.extend(attempts[(model, case)])
    known = [r for r in rows if has_tokens(r)]
    costed = [r for r in known if prices.get(r["model_requested"])]
    tin = sum(int(r["tokens_prompt"]) for r in known)
    tout = sum(int(r["tokens_completion"]) for r in known)
    subtotal = sum(int(r["tokens_prompt"]) * prices[r["model_requested"]][0] / 1e6
                   + int(r["tokens_completion"]) * prices[r["model_requested"]][1] / 1e6
                   for r in costed)
    elapsed = sum(float(r["latency_ms"]) for r in rows if r["latency_ms"]) / 1000.0
    models = sorted({r["model_requested"] for r in rows})
    # The total is known when every call that returned an answer can be costed. A refused call is
    # not an unknown: it costs 0 and its HTTP status is the proof, so it does not force an N/A.
    complete = len(costed) == len(known)
    return {
        "attempts": len(rows),
        "access_failures": len(rows) - len(known),
        "known": len(known),
        "costed": len(costed),
        "input_tokens": tin,
        "output_tokens": tout,
        "subtotal": subtotal,
        "complete": complete,
        "elapsed": elapsed,
        "models": models,
    }


def spend(models, attempts, calls):
    """Real spend and its evidence. Never mixed with the API equivalent."""
    rows = []
    for model, case in calls:
        if model not in WITHDRAWN:
            rows.extend(attempts[(model, case)])
    if not rows:                     # every call refused: nothing was consumed, nothing was paid
        return "0.0000000", ("no call returned an answer: every attempt was refused before any "
                             "answer (HTTP 404), so nothing was consumed and nothing was paid")
    live = [m for m in models if m not in WITHDRAWN]
    native = {m: {r["cost_native"].strip() for r in rows if r["model_requested"] == m}
              for m in live}
    # an empty cost_native on a Groq route is a plan fact, not a measurement: the calls ran on the
    # Groq Free plan (td1/analysis/csv/five-model-summary-en.csv, access_used)
    on_plan, missing = [], []
    for m, v in native.items():
        if "" in v or not v:
            groq = all(r["provider"] == "groq" for r in rows if r["model_requested"] == m)
            (on_plan if groq else missing).append(m)
    if missing:
        return "N/A", ("cost_native empty on " + ", ".join(sorted(missing))
                       + "; no evidence of the plan used is committed, so N/A and not 0"
                         " (methode-cout-en.md step 3)")
    total = sum(float(r["cost_native"]) for r in rows if r["cost_native"].strip())
    files = sorted({TRACE_OF.get(m, TD1_FILE) for m in models})
    parts = []
    if on_plan:
        parts.append("cost_native empty on " + ", ".join(sorted(on_plan)) + ": 0 because these calls ran "
                     "on the Groq Free plan (td1/analysis/csv/five-model-summary-en.csv, access_used; "
                     "confirmed by PERKINS Luca, 2026-12-11; no invoice committed)")
    supplied = [m for m in live if m not in on_plan]
    if supplied:
        parts.append("cost_native supplied by the provider on every attempt of " + ", ".join(sorted(supplied))
                     + f" (0), read in {' and '.join(files)}")
    return f"{total:.7f}", "; ".join(parts) + f"; sum {total:.7f} USD"


def price_cite(models, prices):
    dates, sources = [], []
    for m in sorted(models):
        p = prices.get(m)
        if p:
            dates.append(f"{m.split('/')[-1]} {p[2]}")
            sources.append(p[3])
        else:
            dates.append(f"{m.split('/')[-1]} N/A")
    return "; ".join(dates), "; ".join(sorted(set(sources))) or "N/A"


def line(name, panel_text, threshold, nature, calls, outcomes, attempts, prices, limitations,
         case_ids="C01-C20"):
    m = measure(attempts, prices, calls)
    sp, evidence = spend(m["models"], attempts, calls)
    pdate, psource = price_cite(m["models"], prices)
    api = f"{m['subtotal']:.7f}" if m["complete"] else "N/A"
    # a total that is N/A keeps its known subtotal; with no costable call at all the subtotal is N/A too, not 0
    known_sub = "" if m["complete"] else (f"{m['subtotal']:.7f}" if m["costed"] > 0 else "N/A")
    per_q = f"{m['subtotal'] / N_QUESTIONS:.7f}" if m["complete"] else "N/A"
    files = sorted({TRACE_OF.get(x, TD1_FILE) for x in m["models"]})
    if m["known"] == 0 and m["attempts"] > 0:
        limitations = ("Every call was refused before any answer, so this line costs 0 and answers "
                       "nothing: the 0 per question is the price of twenty refusals, not the price "
                       "of a service. It cannot be compared with a line that answers. " + limitations)
    return {
        "configuration": name,
        "panel": panel_text,
        "threshold": threshold,
        "case_ids": case_ids,
        "nature": nature,
        "questions_submitted": N_QUESTIONS,
        "attempts": m["attempts"],
        "access_failures": m["access_failures"],
        "known_usage_attempts": m["known"],
        "costed_attempts": m["costed"],
        "coverage": f"{m['costed']}/{m['known']}",
        "input_tokens": m["input_tokens"],
        "output_tokens": m["output_tokens"],
        "api_equivalent_usd_ex_tax": api,
        "known_subtotal_usd_ex_tax": known_sub,
        "api_equivalent_per_question_usd_ex_tax": per_q,
        "actual_spend_usd_ex_tax": sp,
        "actual_spend_evidence": evidence,
        "correct": outcomes["correct"],
        "incorrect": outcomes["incorrect"],
        "abstentions": outcomes["abstention"],
        "elapsed_seconds": f"{m['elapsed']:.1f}",
        "price_date": pdate,
        "price_source": psource,
        "trace_file": " + ".join(files),
        "limitations": limitations,
    }


FIELDS = ["configuration", "panel", "threshold", "case_ids", "nature", "questions_submitted",
          "attempts", "access_failures", "known_usage_attempts", "costed_attempts", "coverage",
          "input_tokens", "output_tokens", "api_equivalent_usd_ex_tax",
          "known_subtotal_usd_ex_tax", "api_equivalent_per_question_usd_ex_tax",
          "actual_spend_usd_ex_tax", "actual_spend_evidence", "correct", "incorrect",
          "abstentions", "elapsed_seconds", "price_date", "price_source", "trace_file",
          "limitations"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true", dest="print_only",
                    help="print the table, write no file")
    ap.add_argument("--withdraw", metavar="MODEL", default=None,
                    help="model withdrawn by the provider (HTTP 404 on every call): rebuilds the "
                         "same six lines for the modified case of the day, and writes "
                         "td3/analysis/csv/modified-case-table.csv instead")
    args = ap.parse_args()

    out_csv = OUT_CSV
    if args.withdraw:
        WITHDRAWN.add(args.withdraw)
        out_csv = OUT_CSV.with_name("modified-case-table.csv")
        print(f"modified case: {args.withdraw} withdrawn, every call refused (HTTP 404)\n")

    attempts, finals = load_traces()
    prices = load_prices()
    cases = sorted({c for (_m, c) in finals})
    assert len(cases) == N_QUESTIONS, f"{len(cases)} questions, expected {N_QUESTIONS}"
    reference = {c: finals[(M20, c)]["reference"] for c in cases}

    def tally(fn):
        out = {"correct": 0, "incorrect": 0, "abstention": 0}
        for c in cases:
            out[fn(c)] += 1
        assert sum(out.values()) == N_QUESTIONS
        return out

    lines = []

    # Lines 1 to 3: one model alone.
    for model, nature, limits in (
        (M20, "real",
         "One run per cell at temperature 0 on twenty questions: no error rate, no ranking. "
         "The HTTP 429 on C19 was retried and the retry answered, so the line has no abstention."),
        (M120, "real",
         "One run per cell at temperature 0 on twenty questions: no error rate, no ranking. "
         "The model withdrawn by the provider on 11 December, see td3/data/modified-case-en.md."),
        (DAY, "replay",
         "Replayed line: the counters come from the run of 2026-09-25, not from a call of "
         "11 December, and are not a consumption of the day. No paid route of the exact same "
         "model is documented, so the API equivalent is unknown, not zero: the subtotal covers "
         "0 of 20 priced calls."),
    ):
        lines.append(line(
            name=f"{model} alone", panel_text=model, threshold="1 of 1", nature=nature,
            calls=[(model, c) for c in cases],
            outcomes=tally(lambda c, m=model: outcome_single(finals, m, c, reference[c])),
            attempts=attempts, prices=prices, limitations=limits))

    # Lines 4 and 5: the two 2-of-3 quorums.
    for name, panel, nature, limits in (
        ("2-of-3 quorum of TD 2", [M120, COHERE, QWEN], "real",
         "A quorum measures agreement, not correctness: on C10 three members share the same SQL "
         "mistake and the quorum keeps 119410 instead of 558980. Total N/A: cohere has no paid "
         "route of the exact same model."),
        ("2-of-3 quorum of the day", [M120, M20, DAY], "real + replay",
         "Mixes real attempts and replayed attempts of the day model, so its counters are not a "
         "consumption of the day. On C19 gpt-oss-120b and the day model both answer 0 against the "
         "reference 1990, while gpt-oss-20b answers 1990: the quorum keeps the wrong value by two "
         "votes to one. Total N/A: the day model has no paid route."),
    ):
        lines.append(line(
            name=name, panel_text=" + ".join(panel), threshold="2 of 3", nature=nature,
            calls=[(m, c) for c in cases for m in panel],
            outcomes=tally(lambda c, p=panel: (
                "abstention" if vote(finals, p, c, 2) is None
                else "correct" if vote(finals, p, c, 2) == reference[c] else "incorrect")),
            attempts=attempts, prices=prices, limitations=limits))

    # Line 6: our routing rule of TD 2, one line per use, because the use changes the calls.
    USE_LIMITS = {
        "dashboard":
            "The rule was built from these same twenty questions: its score is in-sample, not a "
            "measured error rate. Total N/A: the 3-of-5 check on F4 calls cohere and dots, which "
            "have no paid route.",
        "customer":
            "In-sample as above. The 2-of-3 checks call the family panels, which include cohere "
            "and dots: total N/A. More calls than the dashboard variant for the same twenty "
            "questions.",
        "payout":
            "In-sample as above, and the only fully priced line among the six. The deterministic "
            "check reproduces the reference because this bench has an answer key; in production "
            "there is none, and the check covers the age families only. No abstention here means "
            "no first-call value was rejected on these twenty questions, not that the check "
            "never rejects.",
    }
    for use in ("dashboard", "customer", "payout"):
        plan = rule_plan(use)
        calls = [(m, c) for c, (models, _chk, _f) in plan.items() for m in models]
        checks = sorted({plan[c][1] for c in cases})
        lines.append(line(
            name=f"our routing rule of TD 2 — {use}",
            panel_text="per family: " + ", ".join(
                f"{f} {'/'.join(x.split('/')[-1] for x in (PANEL['F4'] if CHECK[f][use] == 'quorum_3of5' else PANEL[f] if CHECK[f][use] == 'quorum_2of3' else [FIRST_CALL[f]]))}"
                for f in FAMILIES),
            threshold="per family: " + ", ".join(f"{f} {CHECK[f][use]}" for f in FAMILIES),
            nature="real",
            calls=calls,
            outcomes=tally(lambda c: outcome_rule(finals, c, plan[c][0], plan[c][1], reference[c])),
            attempts=attempts, prices=prices, limitations=USE_LIMITS[use]))

    # Extra line, allowed by the statement: the 3-of-5 quorum of our five models.
    five = [M120, M20, COHERE, QWEN, DOTS]
    lines.append(line(
        name="3-of-5 quorum of our five models (optional line)",
        panel_text=" + ".join(five), threshold="3 of 5", nature="real",
        calls=[(m, c) for c in cases for m in five],
        outcomes=tally(lambda c: (
            "abstention" if vote(finals, five, c, 3) is None
            else "correct" if vote(finals, five, c, 3) == reference[c] else "incorrect")),
        attempts=attempts, prices=prices,
        limitations=("Five calls per question for one answer. On C10 the quorum still returns "
                     "119410: three members share the same mistake. Total N/A: cohere and dots "
                     "have no paid route.")))

    # ---------------------------------------------------------------- report
    width = max(len(x["configuration"]) for x in lines)
    print(f"{'configuration':{width}} {'att':>4} {'fail':>4} {'known':>5} {'cost':>5} "
          f"{'cover':>6} {'in':>6} {'out':>6} {'api_equiv':>10} {'per_q':>10} {'spend':>6}  R/W/A")
    for x in lines:
        print(f"{x['configuration']:{width}} {x['attempts']:>4} {x['access_failures']:>4} "
              f"{x['known_usage_attempts']:>5} {x['costed_attempts']:>5} {x['coverage']:>6} "
              f"{x['input_tokens']:>6} {x['output_tokens']:>6} "
              f"{x['api_equivalent_usd_ex_tax']:>10} "
              f"{x['api_equivalent_per_question_usd_ex_tax']:>10} "
              f"{x['actual_spend_usd_ex_tax']:>6}  "
              f"{x['correct']}/{x['incorrect']}/{x['abstentions']}")
    print("\nknown subtotals of the N/A lines (not the cost of the configuration):")
    for x in lines:
        if x["known_subtotal_usd_ex_tax"]:
            print(f"  {x['configuration']:{width}} {x['known_subtotal_usd_ex_tax']} USD"
                  f" on {x['coverage']} priced calls")

    if not args.print_only:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with open(out_csv, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(lines)
        print(f"\nwritten: {out_csv.relative_to(ROOT)} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
