# TD 3 report — Cost of each configuration, and a decision for a named use case

Session: 11 December 2026. Sub-group 3 (DIA 1). Repository shared from TD 1 to TD 3; the reports of
TD 1 ([`../td1/td1.md`](../td1/td1.md)) and TD 2 ([`../td2/README.md`](../td2/README.md)) are kept.
Every figure below is computed offline from files committed in this repository; **no model call and no
network call was made in TD 3**. Folder inventory, method and the call computed by hand:
[`README.md`](README.md).

**Nature of the data.** The 106 attempts of TD 1 are `real`. The 20 lines of the model of the day
(`inclusionai/ling-3.0-flash-sante:free`) are a **replay** of a run of 2026-09-25
([`data/traces-day-model.csv`](data/traces-day-model.csv)): they keep the counters of that run and are
not a consumption of the day. A configuration that uses them is `real + replay`. Nothing is synthetic.

## 1. What we attempted and what is done

State of the repository after the corrections of 11 December evening; section 6 lists what is still open.

| Step | Pair | Status | Evidence |
|---|---|---|---|
| 1. Configuration table, nine lines, 26 columns | A | Done | [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv), [`scripts/build_configuration_table.py`](scripts/build_configuration_table.py) |
| 1. Inputs checked against pair C's figures (37 checks) | A | Done, 0 difference | [`scripts/check_step1_inputs.py`](scripts/check_step1_inputs.py), [`outputs/check_step1_inputs.txt`](outputs/check_step1_inputs.txt) |
| 2. Outcomes and decision for a use case | B | Done | [`decision.md`](decision.md), [`scripts/decision_b.py`](scripts/decision_b.py), [`outputs/decision_b.txt`](outputs/decision_b.txt) |
| 3. Tipping point, uncertainty, limits | C | Done | [`analysis.md`](analysis.md), [`scripts/analysis_c.py`](scripts/analysis_c.py), [`outputs/analysis_c.txt`](outputs/analysis_c.txt) |
| 4. Cross-review A → B | A | Done, pair B's answer recorded | [`review-A.md`](review-A.md), [`scripts/review_a_check.py`](scripts/review_a_check.py) |
| 4. Cross-review C → A | C | Done | [`review-C.md`](review-C.md) |
| 4. Cross-review B → C | B | Done | [`review-B.md`](review-B.md), [`scripts/review_b_check.py`](scripts/review_b_check.py), [`outputs/review_b_check.txt`](outputs/review_b_check.txt) |
| 5. Modified case (`gpt-oss-120b` withdrawn): new table | A | Done | [`modified-case.md`](modified-case.md), [`analysis/csv/modified-case-table.csv`](analysis/csv/modified-case-table.csv) |
| 5. Modified case: new decision | B | Done | [`modified-case.md`](modified-case.md) section 2 |
| 6. Evidence for every figure of slide 3 | C | Done, check of three links by pair A to be confirmed | [`slide3-sources.md`](slide3-sources.md) |
| Slides | B | Done | [`slides/NextGenAI_DIA1_subgrp3.pptx`](slides/NextGenAI_DIA1_subgrp3.pptx) |

## 2. Results

### Cost method

Cost per call = (input tokens × input price + output tokens × output price) / 1 000 000, at the Groq
Developer prices read on 2026-12-02 ([`data/day-prices.csv`](data/day-prices.csv)): `gpt-oss-120b`
0.33 / 0.71, `gpt-oss-20b` 0.17 / 0.36, `qwen3.8-27b` 0.80 / 4.00 USD per million tokens
(input / output), excluding tax. Reasoning tokens are already inside the completion tokens and are
counted once. A refused call (HTTP 429, or 404 in the modified case) has no token counter, costs 0 and
stays in the attempts. A model with no paid route of the exact same model (`cohere/north-mini-code:free`,
`dots-3-note-preview:free`, the day model) has **N/A**, never 0; a line that calls one of them shows its
coverage (priced attempts / attempts with known usage) and a known subtotal, which is not the cost of the
configuration. Cost per question divides by the 20 questions asked. One call is computed by hand in
[`README.md`](README.md) (`gpt-oss-120b` on C01: 638 input, 102 output tokens, 0.00028296 USD).
**Real spend** is a separate column and is never added to the API equivalent: it is **0 on every line**. The
Groq routes return no cost (`cost_native` empty), but the calls ran on the Groq Free plan (`access_used` of
[`../td1/analysis/csv/five-model-summary-en.csv`](../td1/analysis/csv/five-model-summary-en.csv), plan confirmed by
PERKINS Luca on 2026-12-11; no invoice is committed); the OpenRouter `:free` routes and the replayed day-model
lines carry `cost_native = 0`.

### The configuration table (the nine lines are in the CSV; the six required plus the use split)

| Configuration | Nature | Attempts (refused) | Coverage | API equivalent per question (USD) | Right / wrong / no answer |
|---|---|---:|---:|---|---|
| `gpt-oss-20b` alone | real | 21 (1) | 20/20 | **0.0002056** | 18 / 2 / 0 |
| `gpt-oss-120b` alone | real | 20 (0) | 20/20 | **0.0003841** | 19 / 1 / 0 |
| day model alone | replay | 20 (0) | 0/20 | N/A | 18 / 2 / 0 |
| 2-of-3 quorum of TD 2 | real | 65 (5) | 40/60 | N/A (known subtotal 0.0287885 per 20 q) | 16 / 2 / 2 |
| 2-of-3 quorum of the day | real + replay | 61 (1) | 40/60 | N/A (known subtotal 0.0117944) | 19 / 1 / 0 |
| routing rule — dashboard | real | 45 (5) | 30/40 | N/A (known subtotal 0.0143596) | 18 / 0 / 2 |
| routing rule — customer | real | 74 (6) | 40/68 | N/A (known subtotal 0.0251337) | 18 / 0 / 2 |
| routing rule — payout | real | 21 (1) | 20/20 | **0.0002451** | 20 / 0 / 0 |
| 3-of-5 quorum (optional) | real | 106 (6) | 60/100 | N/A (known subtotal 0.0329008) | 16 / 1 / 3 |

Three lines are fully costed. The checking drives the number of calls more than the model does: the
same routing rule makes 21 attempts on the payout use and 74 on the customer use for the same twenty
questions.

### Decision for the named use case (pair B)

Use case: a revenue figure shown to a customer and used to calculate a refund or payout.
E = 50 USD per wrong answer and A = 5 USD per abstention are **hypothetical allowances** (correction and
rework; 10 minutes of analyst time at 30 USD/h), not measured losses. Total per question =
API equivalent + (wrong / 20) × E + (no answer / 20) × A.

| Configuration | Business cost (USD/q) | Total (USD/q) |
|---|---:|---|
| `gpt-oss-20b` alone | 5.00 | 5.000205615 |
| `gpt-oss-120b` alone | 2.50 | 2.500384103 |
| day model alone | 5.00 | N/A |
| 2-of-3 quorum of TD 2 | 5.50 | N/A |
| 2-of-3 quorum of the day | 2.50 | N/A |
| routing rule — customer | 0.50 | N/A |
| routing rule — payout | 0.00 | 0.000245075 |

Recommendation of pair B ([`decision.md`](decision.md) section 3): keep the customer routing rule with its
quorum checks and the deterministic check on C10, abstain on C15 and C17 and send them to an analyst, and
recompute and approve the amount independently before any payment (the payout line: 20 / 0 / 0 at 0.000245075
USD per question, fully priced, but it needs a reference query per question, whose cost is not measured). The
recommendation is conditional on E and A; the cost of the calls of the customer rule is N/A, so its total is
not a complete price.

**Tipping point** (pair C, [`analysis.md`](analysis.md) section 3). `gpt-oss-20b` alone and `gpt-oss-120b`
alone are the two lines whose cost is complete and whose error counts differ (2 and 1): they cost the same
at E\* = (0.0003841 − 0.0002056) / (2/20 − 1/20) = **0.00357 USD per error**. Above E\*, `gpt-oss-120b`
alone is cheaper in total. E = 50 is about 14 000 times E\*, so this choice does not depend on the exact
value of E. **Uncertainty:** the 95 % Wilson upper bound is 16.1 % for 0 wrong of 20 and 23.6 % for 1 wrong
of 20, and the intervals of 1 and 2 wrong answers overlap (0.9–23.6 % and 2.8–30.1 %): twenty questions do
not establish that `gpt-oss-120b` errs less often than `gpt-oss-20b`.

### Modified case: `gpt-oss-120b` withdrawn (HTTP 404, no token, cost 0)

Full table and reading line by line: [`modified-case.md`](modified-case.md). The withdrawal turns right
answers into abstentions, not into errors: the day quorum goes from 19 / 1 / 0 to 16 / 0 / 4, the quorum of
TD 2 from 16 / 2 / 2 to 11 / 2 / 7, the customer routing rule from 18 / 0 / 2 to 16 / 0 / 4, the payout
rule stays 20 / 0 / 0 and costs 0.0003521 USD per question instead of 0.0002451 (+43.7 %, `qwen3.8-27b`
replaces `gpt-oss-120b` on F2). `gpt-oss-120b` alone shows 0 / 0 / 20: a configuration that answers nothing
is absent, not cheap, and is excluded from the comparison. Recommendation after the withdrawal (pair B, section 2
of `modified-case.md`): the routing rule on the payout use, the only line that is fully costed (0.0003521 USD per
question) with no wrong answer and no abstention, checked by the deterministic recomputation of the amount.

## 3. Successes and failures, observed causes, hypotheses

- **C10 (age at the time of the order): shared error, fixed by a deterministic check.** Cohere, Qwen and
  Dots all return 119410 instead of 558980, so the TD 2 quorum keeps a wrong value. The routing rule does not
  vote on this family: it calls `gpt-oss-20b` and verifies the value with the local reference query, which
  is why the customer rule has 0 wrong answers. Observed cause (TD 1): the year difference without the
  month-day correction.
- **C19: a new wrong consensus in the day quorum.** `gpt-oss-120b` and the day model both return 0 against
  1990 (traces: [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv) and
  [`data/traces-day-model.csv`](data/traces-day-model.csv)). The day quorum (19 / 1 / 0) therefore corrects
  C10 but is wrong on C19, where the TD 2 quorum abstained. Hypothesis (pair C): the value 0 acts as an
  attractor for several models; we did not test it.
- **C15 and C17 (combined filters): abstentions.** The 3-of-5 check on F4 finds no majority; the customer
  and dashboard variants abstain on both. This is the price paid for 0 wrong answers.
- **Availability.** Refused calls are counted: 1 HTTP 429 for `gpt-oss-20b` (C19), 5 for `qwen3.8-27b`
  (C16–C20), all kept as attempts at cost 0.
- **Agreement is not correctness.** C10 (TD 2) and C19 (day) are two cases where a majority carries a wrong
  value; a quorum detects disagreement, not error.

## 4. Limitations

1. Twenty questions on one database, built in families: the scores support a routing hypothesis for this
   batch, not an error rate or a ranking. A rule with 0 wrong answers can still have a true rate up to 16.1 %.
2. The routing rule was built from these same questions: its score is in-sample. The deterministic check
   reproduces the reference only because this test bench has an answer key; in production there is none.
3. The day model is replayed (2026-09-25); its latency, tokens and `cost_native` come from that run.
4. Six of the nine cost lines are N/A: a known subtotal is not the cost of a configuration and is never
   projected over a year.
5. Prices are a snapshot of 2026-12-02. The input prices of `gpt-oss-120b` and `gpt-oss-20b` more than
   doubled since the kit's prices of 2026-10-05 (0.15 → 0.33 and 0.075 → 0.17), so the tipping point moves
   with the next change.
6. E = 50 and A = 5 USD are assumptions (decision.md), used in every file of this folder; E is about 14 000 times
   E\*, so the comparison of the two single models does not depend on its exact value, but with A = 5 the
   withdrawn model that answers nothing costs 5.00 USD per question, the same as `gpt-oss-20b` alone (E\* =
   49.9979): the modified case sits on a knife edge.
7. The real spend of 0 on the Groq lines rests on a written statement of the plan used, not on an invoice or a
   dated screenshot.

## 5. Contributions and use of AI

Pairs of TD 3 (they differ from TD 2). Within a pair the work was shared: what a pair produced is the work of
all its members; the commit history of `td3/` shows which account pushed it.

| Pair | Members | Work | Evidence |
|---|---|---|---|
| A | PERKINS Luca, VERDES Adrian | Step 1 table and script, inputs check against pair C, modified-case table and `modified-case.md` (sections 1 and 3), day data copied into `td3/`, cross-review of pair B (`review-A.md`, `review_a_check.py`), README of `td3/` | `scripts/build_configuration_table.py`, `scripts/check_step1_inputs.py`, `scripts/review_a_check.py`, `review-A.md` |
| B | NORAT Faizan, SAAID Myriam, DE GENTILE Océane | Outcomes and decision (`decision.md`, `decision_b.py`), slides, cross-review of pair C (`review-B.md`) | `decision.md`, `outputs/decision_b.txt`, `slides/`, `review-B.md` |
| C | KUETE Richard, KHADRAOUI Oussama, SAMSOM Clément | Tipping point, uncertainty and limits (`analysis.md`, `analysis_c.py`), cross-review of pair A (`review-C.md`), evidence for slide 3 (`slide3-sources.md`), folder reorganisation (pull request #4) | `analysis.md`, `review-C.md`, `slide3-sources.md` |

AI use. Pair B: ChatGPT revised code, calculations and wording of `decision.md` (declared there). Pair A: Claude
assisted `review_a_check.py`, `review-A.md` and the fix of the known subtotal. The folder reorganisation came from
the branch `copilot/td3-folder-reorganization` (pull request #4). On 11 December evening, at the request of
PERKINS Luca, Claude (AI) also made the corrections to the files of pairs B and C, each marked by a last line
"AI use" in the file: `decision.md` and `scripts/decision_b.py` (Ling subtotal N/A, 74 attempts, Payout routing
line), `review-B.md` with `scripts/review_b_check.py`, section 2 of `modified-case.md`, `analysis.md`,
`review-C.md`, `slide3-sources.md`, and the alignment of E, A and the real spend in `README.md` and the table
script. The pairs concerned must confirm them. The prompts of TD 1 are unchanged
([`../td1/prompt-td1.md`](../td1/prompt-td1.md)); TD 3 sends no prompt.

## 6. Open at the time of writing

- The parts written with AI on behalf of pairs B and C (list in section 5) are to be confirmed by those pairs.
- `slide3-sources.md` section 4: PERKINS Luca follows the three links himself to confirm the check.
- Slide 3 of the deck is unchanged: it does not show the tipping point E\* nor the two cost columns, and its
  figures are those of `slide3-sources.md`.
- The real spend of 0 on the Groq lines rests on a statement, not on an invoice.

## 7. Next steps

Close the points of section 6, re-run every script from a fresh clone and compare with the saved outputs, and
record in Moodle the full hash of the last commit pushed once the three pairs have finished.

*AI use: this report was written with Claude (AI) at the request of PERKINS Luca on 2026-12-11; every figure in it is read from the committed files and the members must verify it before the oral.*
