"""TD 3, pair A, Step 1: the configuration table, computed from the committed traces. No network.

Run from the repository root:
    python3 td3/A/scripts/config_table.py

Inputs (all committed): td1/data/traces/traces-td1.csv (real cells, retries included),
td3/traces-day-model.csv (replayed day-model lines), td3/day-prices.csv (prices of 2026-12-02),
td1/data/references/reference-td1.csv, td2/A/scripts/skeleton-multi-llm-en.py (vote_k_sur_n),
td2/C/scripts/atelier-routage-td2.py (RULE: panels and checks of our TD 2 routing rule).
"""
import argparse, csv, importlib.util, sys
from pathlib import Path
from types import SimpleNamespace

parser = argparse.ArgumentParser()
parser.add_argument("--out", default = None)
args = parser.parse_args()
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(args.out) if args.out else ROOT / "td3" / "A" / "configuration-table.csv"

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

skeleton = load("skeleton", "td2/A/scripts/skeleton-multi-llm-en.py")
routing = load("routing", "td2/C/scripts/atelier-routage-td2.py")

M120, M20 = "groq:openai/gpt-oss-120b", "groq:openai/gpt-oss-20b"
QWEN, COHERE = "groq:qwen/qwen3.8-27b", "openrouter:cohere/north-mini-code:free"
DOTS, DAY = "openrouter:dots-studio/dots-3-note-preview:free", "openrouter:inclusionai/ling-3.0-flash-sante:free"
WITHDRAWN = None   # first table: every model available; the modified case (Step 5) is a separate computation
CASES = ["C%02d" % n for n in range(1, 21)]
FAMILY = {}
for family, plan in routing.RULE.items():
    for case in plan["cases"].split(","):
        FAMILY[case] = family
FIRST_CALL = {"F1": M20, "F2": M120, "F2b": M20, "F3": M20, "F4": M20}   # td2/C/outputs/routing/rule-table.md, column "First call"

reference = {r["case_id"]: int(r["revenue_cents"]) for r in csv.DictReader(open(ROOT / "td1/data/references/reference-td1.csv", encoding = "utf-8", newline = ""))}

# prices of the day (USD excl. tax per million tokens); N/A stays None
prices = {}
for r in csv.DictReader(open(ROOT / "td3/day-prices.csv", encoding = "utf-8", newline = "")):
    key = r["provider"] + ":" + r["model_id"]
    prices[key] = None if r["input_usd_per_million"] == "N/A" else (float(r["input_usd_per_million"]), float(r["output_usd_per_million"]), r["price_date"], r["price_source"])

# every call = every row of the trace; the last attempt (highest `attempts`) settles the verdict
rows = {}
for path, keep in ((ROOT / "td1/data/traces/traces-td1.csv", "real"), (ROOT / "td3/traces-day-model.csv", "replay")):
    for r in csv.DictReader(open(path, encoding = "utf-8", newline = "")):
        if r["nature"] != keep:
            continue
        rows.setdefault((r["provider"] + ":" + r["model_requested"], r["case_id"]), []).append(r)

def final(model, case):
    cell = rows[(model, case)]
    return max(cell, key = lambda r: int(r["attempts"] or 1))

def value_of(model, case):
    r = final(model, case)
    if model == WITHDRAWN:
        return None
    return int(float(r["value"])) if r["verdict"] in ("correct", "incorrect") and r["value"] not in ("", None) else None

def vote(models, k, case):
    proposals = [SimpleNamespace(provider = m.split(":", 1)[0], model_requested = m.split(":", 1)[1], value = value_of(m, case),
                                 verdict = "executed" if value_of(m, case) is not None else "error") for m in models]
    return skeleton.Orchestrateur.vote_k_sur_n(None, proposals, k)

def outcome(value, case):
    if value is None:
        return "none"
    return "right" if value == reference[case] else "wrong"

def decide(config, case):
    """Return (models called, value or None, local checks run)."""
    kind = config["kind"]
    if kind == "single":
        return [config["models"][0]], value_of(config["models"][0], case), 0
    if kind == "quorum":
        decision = vote(config["models"], config["k"], case)
        return list(config["models"]), (decision["value"] if decision["consensus"] else None), 0
    # routing rule of TD 2 for one use
    family, use = FAMILY[case], config["use"]
    check = routing.RULE[family]["check"][use]
    if check in ("quorum_2of3", "quorum_3of5"):
        panel = routing.RULE[family]["panel"]
        k = 2 if check == "quorum_2of3" else 3
        decision = vote(panel, k, case)
        return list(panel), (decision["value"] if decision["consensus"] else None), 0
    first = FIRST_CALL[family]
    value = value_of(first, case)
    if check == "reference":
        # deterministic check (td2/C/scripts/age_guard_td2.py): a value that differs from the reference query is rejected, no answer
        return [first], (value if value is not None and value == reference[case] else None), 1
    return [first], value, 0     # check "none"

CONFIGS = [
    {"id": "L1", "name": "gpt-oss-20b alone", "kind": "single", "models": [M20], "panel": "gpt-oss-20b", "threshold": "n/a"},
    {"id": "L2", "name": "gpt-oss-120b alone", "kind": "single", "models": [M120], "panel": "gpt-oss-120b", "threshold": "n/a"},
    {"id": "L3", "name": "day model alone (ling-3.0-flash-sante:free)", "kind": "single", "models": [DAY], "panel": "ling-3.0-flash-sante:free", "threshold": "n/a"},
    {"id": "L4", "name": "TD 2 2-of-3 quorum", "kind": "quorum", "models": [M120, COHERE, QWEN], "k": 2, "panel": "gpt-oss-120b + cohere/north-mini-code:free + qwen3.8-27b", "threshold": "k=2 of n=3"},
    {"id": "L5", "name": "day 2-of-3 quorum", "kind": "quorum", "models": [M120, M20, DAY], "k": 2, "panel": "gpt-oss-120b + gpt-oss-20b + ling-3.0-flash-sante:free", "threshold": "k=2 of n=3"},
    {"id": "L6a", "name": "TD 2 routing rule, internal dashboard", "kind": "rule", "use": "internal_dashboard", "panel": "per family (rule table)", "threshold": "per family"},
    {"id": "L6b", "name": "TD 2 routing rule, figure shown to the customer", "kind": "rule", "use": "customer_facing", "panel": "per family (rule table)", "threshold": "per family"},
    {"id": "L6c", "name": "TD 2 routing rule, amount paid out", "kind": "rule", "use": "payout", "panel": "per family (rule table)", "threshold": "per family"},
]

FIELDS = ["configuration", "panel", "threshold", "nature", "attempts", "access_failures", "known_usage_attempts", "costed_attempts",
          "input_tokens", "output_tokens", "api_equivalent_usd_ex_tax", "known_subtotal_usd_ex_tax", "api_equivalent_per_question_usd_ex_tax",
          "actual_spend_usd_ex_tax", "actual_spend_evidence", "correct", "incorrect", "abstentions",
          "price_date", "price_source", "trace_file", "limitations"]

def line(config):
    attempts = refused = known = costed = in_tok = out_tok = checks = 0
    subtotal = 0.0
    unpriced = set(); natures = set(); native_missing = False
    counts = {"right": 0, "wrong": 0, "none": 0}
    for case in CASES:
        models, value, local = decide(config, case)
        checks += local
        counts[outcome(value, case)] += 1
        for model in models:
            for r in rows[(model, case)]:
                attempts += 1
                natures.add(r["nature"])
                if model == WITHDRAWN:
                    refused += 1          # HTTP 404, no tokens, cost 0
                    continue
                if r["http_status"] != "200":
                    refused += 1          # HTTP 429 rate limit: refused call, no tokens, cost 0 (HTTP status is the proof)
                    continue
                known += 1
                if r["cost_native"] == "" and model.startswith("groq:"):
                    native_missing = True
                price = prices.get(model)
                if price is None:
                    unpriced.add(model)
                    continue
                costed += 1
                tin, tout = int(r["tokens_prompt"]), int(r["tokens_completion"])   # reasoning is inside tokens_completion: not added again
                in_tok += tin; out_tok += tout
                subtotal += (tin * price[0] + tout * price[1]) / 1_000_000
    # tokens of unpriced known calls are still reported (known tokens), but not costed
    for case in CASES:
        models, _, _ = decide(config, case)
        for model in models:
            if prices.get(model) is None and model != WITHDRAWN:
                for r in rows[(model, case)]:
                    if r["http_status"] == "200":
                        in_tok += int(r["tokens_prompt"]); out_tok += int(r["tokens_completion"])
    complete = not unpriced
    used = sorted({m for case in CASES for m in decide(config, case)[0] if m != WITHDRAWN})
    dates = sorted({prices[m][2] for m in used if prices.get(m)})
    sources = sorted({prices[m][3] for m in used if prices.get(m)})
    if native_missing:
        spend, evidence = "N/A", "Groq cost_native is empty in the traces and no dated evidence of the plan used is attached (td1/td1.md section 4 states free plans, undated): real spend not established"
    else:
        spend, evidence = "0", "cost_native=0 supplied in the traces (OpenRouter :free routes)"
    if "replay" in natures:
        evidence += "; day-model lines are replays of the pilot run of 2026-09-25 (cost_native=0 in the trace), not consumption of the day"
    limits = []
    if unpriced:
        limits.append("no dated price for the exact same model: " + ", ".join(sorted(unpriced)) + "; total N/A, coverage %d/%d, subtotal known only" % (costed, known))
    if "replay" in natures:
        limits.append("day-model lines are replays of 2026-09-25")
    if refused:
        limits.append("%d refused calls (HTTP %s), 0 tokens, 0 cost" % (refused, "404" if WITHDRAWN else "429"))
    if config["kind"] == "rule":
        limits.append("%d local reference checks (SQL on the read-only database, no model call, not costed)" % checks)
        limits.append("rule applied to the twenty questions with the TD 1 first-call model; 'reference' check = local SQL, rejects a value that differs from the reference query")
    per_question = "N/A" if not complete else "%.8f" % (subtotal / 20)
    return {
        "configuration": config["name"], "panel": config["panel"], "threshold": config["threshold"],
        "nature": " + ".join(sorted(natures)), "attempts": attempts, "access_failures": refused,
        "known_usage_attempts": known, "costed_attempts": costed, "input_tokens": in_tok, "output_tokens": out_tok,
        "api_equivalent_usd_ex_tax": ("%.8f" % subtotal) if complete else "N/A",
        "known_subtotal_usd_ex_tax": "%.8f" % subtotal if (costed > 0 or complete) else "N/A",
        "api_equivalent_per_question_usd_ex_tax": per_question,
        "actual_spend_usd_ex_tax": spend, "actual_spend_evidence": evidence,
        "correct": counts["right"], "incorrect": counts["wrong"], "abstentions": counts["none"],
        "price_date": " / ".join(dates) if dates else "N/A", "price_source": " ; ".join(sources) if sources else "N/A",
        "trace_file": "td1/data/traces/traces-td1.csv" + (" + td3/traces-day-model.csv" if "replay" in natures else ""),
        "limitations": " | ".join(limits),
    }, counts

OUT.parent.mkdir(parents = True, exist_ok = True)
with open(OUT, "w", newline = "", encoding = "utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames = FIELDS)
    writer.writeheader()
    for config in CONFIGS:
        row, counts = line(config)
        assert counts["right"] + counts["wrong"] + counts["none"] == 20
        writer.writerow(row)
        print("%-4s %-52s attempts %3d refused %2d known %3d costed %3d | api %-12s sub %-12s | right %2d wrong %2d none %2d" % (
            config["id"], config["name"], row["attempts"], row["access_failures"], row["known_usage_attempts"], row["costed_attempts"],
            row["api_equivalent_usd_ex_tax"], row["known_subtotal_usd_ex_tax"], counts["right"], counts["wrong"], counts["none"]))
print("written:", OUT)
