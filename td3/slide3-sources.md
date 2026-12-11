# TD 3, step 6 — Every figure of slide 3, linked to its evidence

**Slide:** slide 3 of [`slides/NextGenAI_DIA1_subgrp3.pptx`](slides/NextGenAI_DIA1_subgrp3.pptx), "TD3 | Risk-driven business decision".
**Written by:** pair C (KUETE Richard, KHADRAOUI Oussama, SAMSOM Clément). **Checked by:** Claude (AI) for PERKINS Luca, pair A, who confirms by following the same three links — see §4.
No network call: every figure is read from committed files.

Commands that reproduce the figures, from the repository root:

```powershell
python td3/scripts/decision_b.py                      # output: td3/outputs/decision_b.txt
python td3/scripts/build_configuration_table.py       # output: td3/analysis/csv/configuration-comparison.csv
python td3/scripts/analysis_c.py                   # output: td3/outputs/analysis_c.txt (E = 200, A = 2, pair C's example; no figure of slide 3 comes from it)
```

Formula of the "Business $/q" column ([`decision.md`](decision.md) §3):
`business per question = (wrong / 20) × E + (no answer / 20) × A`, with E = 50 USD and A = 5 USD.
It contains no call price, so no dated price line enters it.

## 1. Assumptions shown on the slide

| # | Figure on the slide | Value | Unit | Evidence | Inputs |
|---|---|---|---|---|---|
| 1 | Use case | figure shown to a customer, used for a refund or payout | — | [`decision.md`](decision.md) §1 | pair B's choice |
| 2 | Error cost | 50 | USD per wrong answer | [`decision.md`](decision.md) §1; line 1 of [`outputs/decision_b.txt`](outputs/decision_b.txt) | business assumption (correction and rework), not a measured loss |
| 3 | Abstention cost | 5 | USD per question with no answer | [`decision.md`](decision.md) §1; line 1 of [`outputs/decision_b.txt`](outputs/decision_b.txt) | 10 min of analyst time × 30 USD/h (assumption) |
| 4 | 20 questions | 20 | questions | [`../td1/data/references/reference-td1.csv`](../td1/data/references/reference-td1.csv) | 20 lines C01–C20 |

## 2. The three configurations

| # | Figure on the slide | Value | Unit | Evidence (file, question, model) | Inputs |
|---|---|---|---|---|---|
| 5 | 120B alone — right | 19 | questions of 20 | line 6 of [`outputs/decision_b.txt`](outputs/decision_b.txt); line "openai/gpt-oss-120b alone" of [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv) | 20 final attempts of `openai/gpt-oss-120b` in [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv), column `verdict` |
| 6 | 120B alone — wrong | 1 | question | cell `groq:openai/gpt-oss-120b:C19` in [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv) | `value` 0, `reference` 1990, `verdict` incorrect |
| 7 | 120B alone — none | 0 | questions | line 6 of [`outputs/decision_b.txt`](outputs/decision_b.txt) | no `sql_invalid` / `sql_rejected` final attempt for 120b |
| 8 | 120B alone — business $/q | 2.50 | USD per question | line 6 of [`outputs/decision_b.txt`](outputs/decision_b.txt) (`2.500000000`) | 1/20 × 50 + 0/20 × 5 |
| 9 | Day quorum — right | 19 | questions of 20 | line 9 of [`outputs/decision_b.txt`](outputs/decision_b.txt); line "2-of-3 quorum of the day" of [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv) | final attempts of 120b and 20b in `traces-td1.csv` + 20 replayed lines of [`data/traces-day-model.csv`](data/traces-day-model.csv); vote `vote_k_sur_n` of TD 2 |
| 10 | Day quorum — wrong | 1 | question (C19) | cells `groq:openai/gpt-oss-120b:C19` ([`traces-td1.csv`](../td1/data/traces/traces-td1.csv)) and `openrouter:inclusionai/ling-3.0-flash-sante:free:C19` ([`data/traces-day-model.csv`](data/traces-day-model.csv)) | both `value` 0 against `reference` 1990: two votes of three agree on a wrong value |
| 11 | Day quorum — none | 0 | questions | line 9 of [`outputs/decision_b.txt`](outputs/decision_b.txt) | — |
| 12 | Day quorum — business $/q | 2.50 | USD per question | line 9 of [`outputs/decision_b.txt`](outputs/decision_b.txt) | 1/20 × 50 + 0/20 × 5 |
| 13 | Customer routing — right | 18 | questions of 20 | line 10 of [`outputs/decision_b.txt`](outputs/decision_b.txt); line "our routing rule of TD 2 — customer" of [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv) | rule: [`../td2/C/outputs/routing/rule-table.md`](../td2/C/outputs/routing/rule-table.md), column Customer |
| 14 | Customer routing — wrong | 0 | questions | same two lines | C10 handled by the `reference` check (F2b) |
| 15 | Customer routing — none | 2 | questions (C15, C17) | line 10 of [`outputs/decision_b.txt`](outputs/decision_b.txt) (`- / C15,C17`) | no 3-of-5 majority in the F4 panel (all five models) on C15 and C17 |
| 16 | Customer routing — business $/q | 0.50 | USD per question | line 10 of [`outputs/decision_b.txt`](outputs/decision_b.txt) (`0.500000000`) | 0/20 × 50 + 2/20 × 5 |

## 3. The comparison and the cost note

| # | Figure on the slide | Value | Unit | Evidence | Inputs |
|---|---|---|---|---|---|
| 17 | Lower observed business cost vs 120B alone | 80 | % | computed from rows 8 and 16: (2.50 − 0.50) / 2.50 | business cost only: call costs are not included |
| 18 | Full API-inclusive routing cost | N/A | USD per question | line "our routing rule of TD 2 — customer" of [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv): known subtotal 0.0251337 USD on 40/68 priced calls | prices: lines 2–4 of [`data/day-prices.csv`](data/day-prices.csv) (120b, 20b, Qwen, Groq Developer, 2026-12-02); lines 5–6: Cohere and Dots N/A, no paid route of the exact same model |

Note on row 18: `decision_b.txt` now counts the same 74 calls as pair A's table (40/68, 0.0251337 USD). An earlier
version counted 73 (39/67, 0.0249398 USD): the gap was the `gpt-oss-20b` call on C10 (0.0001939 USD), see
[`review-A.md`](review-A.md) item 3 and [`review-C.md`](review-C.md) item 2. It is a known subtotal, not the cost
of the configuration; the slide shows N/A.

## 4. Check by another pair

| Link followed | Value found | Same as the slide? |
|---|---|---|
| Row 6: cell `groq:openai/gpt-oss-120b:C19` of [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv) | `value` 0, `reference` 1990, `verdict` incorrect, 1 attempt | Yes: 120B alone has 1 wrong |
| Row 10: cell `openrouter:inclusionai/ling-3.0-flash-sante:free:C19` of [`data/traces-day-model.csv`](data/traces-day-model.csv) | `value` 0, `reference` 1990, `verdict` incorrect, `nature` replay | Yes: with the 120B cell above, two votes of three agree on 0 |
| Row 18: line "our routing rule of TD 2 — customer" of [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv) | 74 attempts, coverage 40/68, known subtotal 0.0251337, 18 / 0 / 2; the total is N/A | Yes: the slide shows N/A and 18 / 0 / 2 |

Checked by Claude (AI) for PERKINS Luca (pair A), on commit `@@PARENT@@`; PERKINS Luca confirms by following the three links above.

Lines 6, 9 and 10 of [`outputs/decision_b.txt`](outputs/decision_b.txt) (rows 5–8, 9–12 and 13–16) read 19 / 1 / 0 and 2.50, 19 / 1 / 0 and 2.50, 18 / 0 / 2 and 0.50: the values of the slide.

*AI use: the author names, the correction of row 15, the note under row 18 and the check of section 4 were completed with Claude (AI) at the request of PERKINS Luca on 2026-12-11; pair C must confirm them.*
