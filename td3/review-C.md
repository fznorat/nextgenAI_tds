# TD 3, step 4 — Cross-review of pair A's configuration table by pair C

**Reviewers (pair C):** KUETE Richard, KHADRAOUI Oussama, SAMSOM Clément — **Reviewed:** [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv)
and [`analysis/csv/modified-case-table.csv`](analysis/csv/modified-case-table.csv) (pair A), at commit `97efb2c`.
No network call: every figure is recomputed from committed files.

## 1. What was recomputed

**Line "our routing rule of TD 2 — payout"** (the only fully priced line of the rule), recomputed
independently of `build_configuration_table.py`:

- Calls of the payout rule: F2 (C02, C08, C09, C11) → `openai/gpt-oss-120b`; every other question →
  `openai/gpt-oss-20b`; check `reference` (local, no model call).
- Attempts read in [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv):
  4 × 120b + 17 × 20b, including the HTTP 429 on 20b C19 (no token, cost 0).
- Prices: [`data/day-prices.csv`](data/day-prices.csv), Groq Developer, 2026-12-02 — 120b 0.33 / 0.71,
  20b 0.17 / 0.36 USD per million tokens (input / output).

| Field | Pair A | Pair C recomputation | Difference |
|---|---|---|---|
| attempts | 21 | 21 | 0 |
| input / output tokens | 12814 / 4994 | 12814 / 4994 | 0 |
| API-equivalent, 20 questions (USD) | 0.0049015 | 0.0049015 | 0 |
| per question (USD) | 0.0002451 | 0.0002451 | 0 |

**Lines "gpt-oss-20b alone" and "gpt-oss-120b alone"**: equal to [`outputs/analysis_c.txt`](outputs/analysis_c.txt)
(0.0041123 and 0.0076821 USD; 18/2/0 and 19/1/0). **Modified case**: the outcomes of the two
panels (TD 2 panel 11/2/7, day panel 16/0/4) and the 120b line (20 × HTTP 404, 0/0/20) equal
§7 of [`analysis.md`](analysis.md).

## 2. What was found

1. **No difference on the recomputed lines.**
2. **Pair A and pair B do not count the same calls for "routing — customer".** Pair A: 74 attempts,
   coverage 40/68, known subtotal 0.0251337 USD. Pair B ([`decision.md`](decision.md)): 73 attempts,
   39/67, 0.0249398 USD. The gap is exactly one call: `gpt-oss-20b` on C10 (626 input + 243 output
   tokens = 0.0001939 USD). Pair A follows the TD 2 rule table (F2b: first call `gpt-oss-20b`, then the
   `reference` check, [`../td2/C/outputs/routing/rule-table.md`](../td2/C/outputs/routing/rule-table.md));
   pair B counts the reference check alone, with no model call. Outcomes are the same (18/0/2), only
   the call count and subtotal differ.
3. **E and A differ between pair B and pair C.** [`decision.md`](decision.md): E = 50 USD, A = 5 USD;
   [`analysis.md`](analysis.md): E = 200 USD, A = 2 USD (Lecture 3 example).

## 3. What was fixed

- Item 2: [`scripts/decision_b.py`](scripts/decision_b.py) and [`decision.md`](decision.md) now count the first call of `gpt-oss-20b` on C10 like pair A's table: 74 attempts, 40/68, 0.0251337 USD, outcomes unchanged (18/0/2).
- Item 3: E = 50 USD and A = 5 USD (pair B owns the use case) are now the defaults of
  [`scripts/analysis_c.py`](scripts/analysis_c.py); [`outputs/analysis_c.txt`](outputs/analysis_c.txt) and the totals of
  [`analysis.md`](analysis.md) and [`modified-case.md`](modified-case.md) section 2 are recomputed with them.

Commit before review: `97efb2c` — commit after review: `@@FIX@@`.

*AI use: the reviewer names and section 3 of this file were completed with Claude (AI) at the request of PERKINS Luca on 2026-12-11; pair C must confirm them.*
