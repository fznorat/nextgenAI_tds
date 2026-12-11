# TD 3 — configuration, cost and decision

Session 3, 11 December 2026. DIA 1, sub-group 3. Every figure in this folder is computed from
committed files; no script here makes a network call.

## Where each file is

| File | What it is | Step / pair |
|---|---|---|
| [`day-prices.csv`](day-prices.csv) | the prices of the day, dated and sourced, one line per model | data of the day |
| [`traces-day-model.csv`](traces-day-model.csv), [`traces-day-model.ndjson`](traces-day-model.ndjson) | the 20 **replayed** attempts of the day model | data of the day |
| [`modified-case-en.md`](modified-case-en.md) | the fact of the day, as received | statement |
| [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv) | **the configuration table** | step 1 — pair A |
| [`scripts/build_configuration_table.py`](scripts/build_configuration_table.py) | the file that computes the table | step 1 — pair A |
| [`step1-inputs-check.md`](step1-inputs-check.md), [`scripts/check_step1_inputs.py`](scripts/check_step1_inputs.py) | the figures the table rests on, recomputed independently | step 1 — pair A |
| [`analysis.md`](analysis.md), [`scripts/analysis_c.py`](scripts/analysis_c.py) | tipping point, uncertainty, limits | step 3 — pair C |
| [`modified-case.md`](modified-case.md) | the fact of the day applied: new table, line-by-line differences | step 5 — pair A |
| [`analysis/csv/modified-case-table.csv`](analysis/csv/modified-case-table.csv) | **the new table**, same columns as the first | step 5 — pair A |
| [`td3.md`](td3.md) | the folder's plan, written before the session | — |

Expected later: `decision.md` (step 2, pair B), `review-A.md` / `review-B.md` / `review-C.md`
(step 4, one per pair, the letter being the pair that **writes** it), the recommendation of
section 2 of `modified-case.md` (pair B), `slide3-sources.md` (step 6).

## Rebuilding the table from the root of a fresh clone

```powershell
git clone https://github.com/fznorat/nextgenAI_tds && cd nextgenAI_tds
python td3/scripts/build_configuration_table.py            # rewrites analysis/csv/configuration-comparison.csv
python td3/scripts/build_configuration_table.py --print     # print only, writes nothing
python td3/scripts/check_step1_inputs.py                    # 37 checks on the inputs, exit 0

# step 5, the modified case: the same six lines with the model of the day withdrawn
python td3/scripts/build_configuration_table.py --withdraw openai/gpt-oss-120b
```

Standard library only, Python 3.12 or 3.13. The database of the course is not needed: the table
reads the committed traces.

## The prices used, with their date and source

Groq Developer prices read on the [official catalogue](https://console.groq.com/docs/models) on
**2 December 2026**, in USD excluding tax per million tokens. The kit's own prices of 5 October are
kept in `day-prices.csv` for comparison: **the two gpt-oss routes more than doubled** since.

| Model | Paid route of the exact same model | Input | Output | Price date | Kit price (2026-10-05) |
|---|---|---:|---:|---|---|
| `openai/gpt-oss-120b` | Groq Developer | 0.33 | 0.71 | 2026-12-02 | 0.15 / 0.60 |
| `openai/gpt-oss-20b` | Groq Developer | 0.17 | 0.36 | 2026-12-02 | 0.075 / 0.30 |
| `qwen/qwen3.8-27b` | Groq Developer | 0.80 | 4.00 | 2026-12-02 | 0.80 / 4.00 (unchanged) |
| `cohere/north-mini-code:free` | none documented for the exact same model | N/A | N/A | 2026-10-14 | N/A |
| `dots-studio/dots-3-note-preview:free` | none documented for the exact same model | N/A | N/A | 2026-10-14 | N/A |
| `inclusionai/ling-3.0-flash-sante:free` | none: no endpoint serves this model | N/A | N/A | 2026-12-02 | — |

`N/A` means the price is not available. It is never replaced by 0, and the price of a model with a
similar name is never borrowed: a shared family name does not establish model identity.

## One call computed by hand

Trace line `groq:openai/gpt-oss-120b:C01`, read in
[`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv).

| Field | Value |
|---|---|
| Question | **C01** — "What is the revenue excluding VAT, in euro cents, of the orders placed from 2026-03-01 00:00:00 to 2026-06-01 00:00:00?" |
| Model | `openai/gpt-oss-120b` on the `groq` route, `model_returned` identical |
| `tokens_prompt` | **638** input tokens |
| `tokens_completion` | **102** output tokens |
| `tokens_reasoning` | 20 — **information only, not added**: on the Groq routes of the kit it is already inside `tokens_completion` |
| Prices | Groq Developer of 2026-12-02: **0.33** input, **0.71** output, USD excl. tax per million |
| `http_status` / `verdict` | 200 / `correct` (792800, equal to the reference) |
| `cost_native` | empty: the provider supplied no measurement |

```
API equivalent = (input_tokens x input_price + output_tokens x output_price) / 1 000 000
               = (638 x 0.33 + 102 x 0.71) / 1 000 000
               = (210.54 + 72.42) / 1 000 000
               = 282.96 / 1 000 000
               = 0.00028296 USD excl. tax
```

At the kit's prices of 5 October (0.15 / 0.60) the same call came to
`(638 x 0.15 + 102 x 0.60) / 1e6 = 0.00015690 USD` — the same call, **1.8 times dearer** at the
prices of the day. A price without its date cannot be checked.

**Real spend for this call: N/A, not 0.** `cost_native` is empty on the three Groq routes, and this
repository holds no dated proof of the plan actually used. `methode-cout-en.md` step 3 is explicit:
a zero is recorded only after the plan and route have been checked, with dated evidence —
"if the plan cannot be verified, real spend is N/A". The two OpenRouter `:free` routes do carry
`cost_native = 0`, so their real spend is 0 with the trace as evidence.

## The configuration table

Nine lines: the six the statement requires, the routing rule split into its three uses because the
use changes the calls, and the optional 3-of-5 quorum.

| Configuration | Attempts | Access fail. | Coverage | API equivalent | Per question | Real spend | Right / wrong / no answer |
|---|---:|---:|---:|---|---|---|---|
| `gpt-oss-20b` alone | 21 | 1 | 20/20 | 0.0041123 | **0.0002056** | N/A | 18 / 2 / 0 |
| `gpt-oss-120b` alone | 20 | 0 | 20/20 | 0.0076821 | **0.0003841** | N/A | 19 / 1 / 0 |
| day model alone (replay) | 20 | 0 | 0/20 | N/A | N/A | 0 | 18 / 2 / 0 |
| 2-of-3 quorum of TD 2 | 65 | 5 | 40/60 | N/A | N/A | N/A | 16 / 2 / 2 |
| 2-of-3 quorum of the day | 61 | 1 | 40/60 | N/A | N/A | N/A | 19 / 1 / 0 |
| routing rule — dashboard | 45 | 5 | 30/40 | N/A | N/A | N/A | 18 / 0 / 2 |
| routing rule — customer | 74 | 6 | 40/68 | N/A | N/A | N/A | 18 / 0 / 2 |
| routing rule — payout | 21 | 1 | 20/20 | 0.0049015 | **0.0002451** | N/A | **20 / 0 / 0** |
| 3-of-5 quorum (optional) | 106 | 6 | 60/100 | N/A | N/A | N/A | 16 / 1 / 3 |

On every line, right + wrong + no answer = 20, and the cost per question divides by the twenty
questions asked, not by the answers returned. The five models of TD 1 are those of the sub-group;
no model was replaced in TD 1, so the withdrawn model of the day is `openai/gpt-oss-120b` itself.

Known subtotals of the N/A lines — **a subtotal is not the cost of the configuration and is not
projected over a year**:

| Configuration | Known subtotal (USD excl. tax) | On |
|---|---|---|
| day model alone | 0.0000000 | 0 of 20 priced calls — nothing is priceable here, so the cost is unknown, not zero |
| 2-of-3 quorum of TD 2 | 0.0287885 | 40 of 60 |
| 2-of-3 quorum of the day | 0.0117944 | 40 of 60 |
| routing rule — dashboard | 0.0143596 | 30 of 40 |
| routing rule — customer | 0.0251337 | 40 of 68 |
| 3-of-5 quorum | 0.0329008 | 60 of 100 |

### Three things the table says

1. **Only two of the nine lines can be costed in full**, and one of them is the routing rule on the
   payout use: `cohere`, `dots` and the day model have no paid route of the exact same model, so
   every line that calls one of them is N/A with its coverage.
2. **The checking drives the calls, not the model.** The same rule costs 21 attempts on the payout
   use and 74 on the customer use, for the same twenty questions — a factor of 3.5 from the check
   alone.
3. **The routing rule on the payout use is the only line with no wrong answer and a complete cost**
   (0.0002451 USD per question, 20/0/0). Read it with its limitation: the rule was built from these
   same twenty questions, so the score is in-sample, and the deterministic check reproduces the
   reference because this test bench has an answer key. In production there is none.

### Two readings of line 6, for pair B's decision

**The customer variant pays 74 attempts for exactly the same answers as the dashboard variant's
45.** Both score 18 / 0 / 2. The extra 29 calls go to 2-of-3 checks on F1, F2 and F3, and on these
twenty questions the first call was already right on every one of those thirteen questions, so the
checks confirm and change nothing. The two abstentions (C15, C17) come from the 3-of-5 check on F4,
which both variants share. This is an in-sample observation, not a reason to drop the checks: their
value is in the questions this batch does not contain.

**A difference to settle with pair C on line 6.** [`analysis.md`](analysis.md) row 6 gives the rule
as **17 / 0 / 3**, citing the `rule_panel_*` columns of
[`../td2/C/analysis/csv/quorum-by-family-td1.csv`](../td2/C/analysis/csv/quorum-by-family-td1.csv).
We get **18 / 0 / 2**. The whole difference is **C10**:

- that CSV scores *quorums* per family. On F2b no panel is admissible — three of the five models
  share the same mistake on C10 — so its `rule_panel_decision` is `abstention`;
- but the rule does not vote on F2b. It calls `gpt-oss-20b`, which answers 558980, the reference,
  and verifies it with the deterministic check. The simulator agrees:
  `F2b age at the order / dashboard → run groq:openai/gpt-oss-20b, check reference, calls 1` —
  action `run`, not `abstain` ([`../td2/C/outputs/routing/routage-after.txt`](../td2/C/outputs/routing/routage-after.txt)).

So 17 / 0 / 3 is the score of the per-family quorums and 18 / 0 / 2 is the score of the rule. At
pair B's A = 2 USD per abstention the gap is 0.10 USD per question, which is not negligible in the
decision. To be confirmed in step 4.

### Assumptions written under the table

- Plain text calls, no context cache, no separately billed tool: nothing in the traces carries one
  of these categories.
- The routing rule is restated in `build_configuration_table.py` from
  [`../td2/C/scripts/atelier-routage-td2.py`](../td2/C/scripts/atelier-routage-td2.py) (families,
  first call, family panels, check per use). A quorum check calls every member of the family panel;
  a `reference` check is a local SQL execution and adds no model call.
- A `reference` check that rejects a value leaves the question without an answer: a check detects, it
  does not answer. On these twenty questions no first-call value is rejected, so this reading and
  the more generous one give the same counts.
- Replayed lines keep the counters of the run of 2026-09-25 and are not a consumption of the day.
