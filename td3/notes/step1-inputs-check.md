# TD 3, step 1 (pair A) — the figures the configuration table is built on, checked

**Who:** pair A — VERDES Adrian (this file) and PERKINS Luca.
**Session:** 3, 11 December 2026. **Repository state checked:** commit `9427061`.
**Inputs checked:** [`analysis.md`](../analysis.md) and [`scripts/analysis_c.py`](../scripts/analysis_c.py)
(pair C, Kuete Tiomela Richard), [`traces-day-model.csv`](../data/traces-day-model.csv),
[`day-prices.csv`](../data/day-prices.csv) and [`modified-case-en.md`](../data/modified-case-en.md)
(Luca Perkins, commit `2aaf5e2`).

**What this file is, and is not.** [`analysis.md`](../analysis.md) states that pair C's cost figures
*"must equal the lines of pair A's configuration table"*. Before building that table, pair A checked
those figures: **0 difference**, on the re-run and on an independent recomputation. So this is
step 1 evidence, the ground the table stands on.

It is **not** a step 4 cross-review file. In step 4 each pair reviews another's work and signs its
own file: pair A reviews pair B in `../review-A.md`, pair B reviews pair C in
`../review-B.md`, pair C reviews pair A's table in `../review-C.md`. Those three stay for their authors;
the result below is simply that pair C's `../review-C.md` has no difference to report.

No network call was made. Every figure below is read from committed files.

## 1. What I ran, from the repository root

```powershell
python td3/scripts/analysis_c.py         > td3/outputs/rerun-analysis_c-pairA.txt
python td3/scripts/check_step1_inputs.py > td3/outputs/check_step1_inputs.txt     # exit code 0
```

| My output | What it is |
|---|---|
| [`outputs/rerun-analysis_c-pairA.txt`](../outputs/rerun-analysis_c-pairA.txt) | pair C's script, run on my machine (Python 3.13.16, Windows) |
| [`outputs/check_step1_inputs.txt`](../outputs/check_step1_inputs.txt) | my independent recomputation, 37 comparisons |
| [`scripts/check_step1_inputs.py`](../scripts/check_step1_inputs.py) | the script of that recomputation |

## 2. Re-run of pair C's script: identical

My output and the committed [`outputs/analysis_c.txt`](../outputs/analysis_c.txt) are the **same 1 634
bytes**, and `diff` returns nothing. The script reads only committed files, so this shows that the
committed output really comes from the committed script and traces — it does not by itself confirm
the figures, which is why section 3 recomputes them.

## 3. Independent recomputation: 0 difference on 37 figures

[`scripts/check_step1_inputs.py`](../scripts/check_step1_inputs.py) recomputes the same quantities by a
different route, so that agreement means something. The deliberate differences of method:

- the verdict of a cell is **recomputed from `value` against `reference`**, instead of trusting the
  `verdict` column written at collection time;
- the final attempt of a cell is the row with the highest `attempts`, and a tie is reported instead
  of being resolved silently (no tie was found);
- the 2-of-3 vote is counted from scratch (a cell with no value stays in n and does not vote);
- the Wilson bounds use the other algebraic arrangement of the same interval;
- the tipping point is solved by substitution, then checked by evaluating both configurations at
  `E*` (they must cost the same: 0.000562591 USD both, to 12 decimals).

### 3.1 Single models

| Model | Attempts | Cost on 20 q (USD excl. tax) | Per question | Right / wrong / no answer | Agrees with pair C |
|---|---|---|---|---|---|
| `openai/gpt-oss-20b` | 21 (1 × HTTP 429) | 0.0041123 | **0.0002056** | 18 / 2 / 0 | yes |
| `openai/gpt-oss-120b` | 20 | 0.0076821 | **0.0003841** | 19 / 1 / 0 | yes |
| `qwen/qwen3.8-27b` | 25 | 0.0211064 | **0.0010553** | 15 / 4 / 1 | yes |
| `inclusionai/ling-3.0-flash-sante:free` (day, replay) | 20 | N/A, 0/20 priced | N/A | 18 / 2 / 0 | yes |
| `cohere/north-mini-code:free` | 20 | N/A, 0/20 priced | N/A | 13 / 6 / 1 | yes |
| `dots-studio/dots-3-note-preview:free` | 20 | N/A, 0/20 priced | N/A | 15 / 4 / 1 | yes |

On all six lines, right + wrong + no answer = 20. The `verdict` column agrees with my
value-against-reference recomputation on **120 / 120 final cells**, and the reference of each
question is the same on all six models.

### 3.2 2-of-3 panels

| Panel | Right / wrong / no answer | Wrong on | Known subtotal (USD) | Coverage | Agrees |
|---|---|---|---|---|---|
| TD 2: 120b + Cohere + Qwen | 16 / 2 / 2 | C10, C15 | 0.0287885 | 45 / 65 attempts | yes |
| Day: 120b + 20b + day model | 19 / 1 / 0 | C19 | 0.0117944 | 41 / 61 attempts | yes |

Both totals are **N/A, not 0**: Cohere and the day model have no paid route of the exact same
model. The subtotals above are known subtotals, not the cost of the configuration.

### 3.3 Uncertainty and tipping point

Wilson 95 %, n = 20: 0/20 → 0.0 %–16.1 %; 1/20 → 0.9 %–23.6 %; 2/20 → 2.8 %–30.1 %;
3/20 → 5.2 %–36.0 %. All four match.

`E* = (0.0003841 − 0.0002056) / (2/20 − 1/20) = 0.00357 USD per error` — matches, and both
configurations do cost the same at `E*`. I also confirm pair C's reading: the intervals for 1 and 2
wrong answers overlap almost entirely, so **twenty questions do not establish that 120b errs less
often than 20b**; the tipping point says which model is cheaper under an assumed cost of error, not
which model is better.

## 4. The day's data (Luca's files): usable as they are

| Check on `../data/traces-day-model.csv` | Result |
|---|---|
| Rows / questions | 20 rows, C01 to C20 complete, one model only (`ling-3.0-flash-sante:free`) |
| `nature` | `replay` on all 20 rows — correctly labelled, these are **not** calls of 11 December |
| `date_utc` | all 2026-09-25, which is what makes `replay` the right label |
| HTTP status | 200 on all 20, token counters present on all 20 |
| References | identical to the TD 1 references on the 20 questions |
| `verdict` column | consistent with value against reference on all 20 rows |
| `../data/traces-day-model.ndjson` | agrees with the CSV on `case_id` and `value`, 20 lines |
| `cost_native` | 0 on all 20 rows → real spend 0 on the free route; the API equivalent stays N/A |

`../data/day-prices.csv` carries the six models with `price_date`, `price_source` and `status`, and keeps
the kit's older prices in separate columns — which is what lets us see that **the two Groq prices
more than doubled** since 5 October (120b 0.15/0.60 → 0.33/0.71; 20b 0.075/0.30 → 0.17/0.36) while
Qwen is unchanged. The three free routes are `N/A`, dated and sourced, never 0.

Nothing to correct in these two files. One point to settle between us: the real-spend column of our
table should cite `cost_native = 0` **and** the evidence of the free plan used (source and date),
as Step 1 of the assignment requires — the file gives the 0, not yet the evidence.

## 5. What pair A still owes, measured against the assignment

The inputs are confirmed, so the table can be built directly on them. What is **not** done, and is
pair A's:

1. **The configuration table file itself.** Step 1 asks for one line per configuration on the
   template `configuration-comparison-en.csv`, with the six required lines (each model alone, the
   two 2-of-3 quorums, the routing rule). Section 3 above gives lines 1 to 5; **line 6 is missing**.
2. **Four counting columns that section 3 does not separate.** The template splits `attempts` into
   `access_failures`, `known_usage_attempts` and `costed_attempts`. `analysis_c.py` prints
   `attempts` and `known` only, so the split has to be written out — it is exactly what makes the
   coverage figures (45/65, 41/61) auditable.
3. **The real-spend column.** `actual_spend_usd_ex_tax` with its `actual_spend_evidence`. The day
   traces give `cost_native = 0` on all 20 rows, but the proof of the free plan used (source and
   date) is not in the repository yet. 0 without evidence is not an answer.
4. **`td3/README.md` with one call computed by hand** — question, model, input and output tokens,
   prices, result — plus the command that rebuilds the table from the root of a fresh clone. This
   is a named step 1 deliverable and nothing in the repository covers it.
5. **The routing-rule line.** [`analysis.md`](../analysis.md) row 6 says *"from pair A's table"* for
   the cost of our TD 2 rule — a placeholder pointing at us, not a result.
6. **The 3-of-5 quorum** (optional, "you can add it"). Neither `analysis_c.py` nor `analysis.md`
   has it, although [`td3.md`](../td3.md) §1.2 hands it over as N/A with coverage 3/5 priced and a
   known subtotal of 0.0013277 USD. Either the line goes in with its coverage, or we write why not.

Not pair A's, but blocking: **`E` and `A`**, the cost of an error and of an abstention, are pair B's
(`../decision.md`). Pair C's sections 3 and 5 are stalled on them (`[to complete with pair B]`), and so
is pair A's step 4 review — `../review-A.md` cannot recompute a decision that is not
written yet.

## 6. Appendix — first figures of the withdrawal (Step 5, **not** part of the cross-check above)

`../data/modified-case-en.md` withdraws `openai/gpt-oss-120b`: HTTP 404, no value, no token counter, cost 0;
the member stays in n and does not vote. Our sub-group called 120b directly in TD 1, so the
withdrawn model is 120b itself. Recomputed from the same traces, for us to compare before we write
`modified-case-table.csv`:

| Line | Before | After the withdrawal |
|---|---|---|
| `gpt-oss-20b` alone | 18 / 2 / 0 — 0.0002056 USD/q | **unchanged** (never calls 120b) |
| `gpt-oss-120b` alone | 19 / 1 / 0 — 0.0003841 USD/q | **0 / 0 / 20**, calls cost 0 (20 refused, 0 token) |
| TD 2 panel | 16 / 2 / 2 — subtotal 0.0287885 on 45/65 | **11 / 2 / 7** — subtotal 0.0211064 on 25/65 |
| Day panel | 19 / 1 / 0 — subtotal 0.0117944 on 41/61 | **16 / 0 / 4** — subtotal 0.0041123 on 21/61 |

Attempts do not fall: the 20 refused calls stay in `attempts` and go into `access_failures`, as the
statement requires. Two readings worth keeping for the oral:

- **The withdrawal turns right answers into abstentions, not into errors.** Both panels keep exactly
  the wrong answers they already had (C10 and C15 on the TD 2 panel; the day panel even loses its
  only error, C19, because 120b was one of the two voices that agreed on the wrong value 0). A
  quorum that loses a member becomes more silent, not more wrong.
- **The tipping point of section 3.3 loses one of its two configurations.** With 120b gone, `20b`
  alone is the only fully priced line that still answers, so the comparison has to be rebuilt — and
  its cost per question only makes sense once `A`, the cost of an abstention, is set, since the
  surviving panels now abstain 7 and 4 times out of 20.

These four lines are a starting point, not the deliverable: the new table needs its six lines and
its two cost columns.

*Update of 2026-12-11 (written with Claude, AI, at the request of PERKINS Luca): the real spend of the Groq lines is now 0, on the evidence of the Groq Free plan (`td1/analysis/csv/five-model-summary-en.csv`, confirmed by PERKINS Luca); see `td3/README.md`. The sentence of this note on the missing proof of the plan dates from the first version of the table.*
