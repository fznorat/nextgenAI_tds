# TD 3, step 4 — Cross-review of pair B's decision by pair A

**Reviewers (pair A):** PERKINS Luca, VERDES Adrian — **Reviewed:** [`decision.md`](decision.md) (pair B), with
[`scripts/decision_b.py`](scripts/decision_b.py) and [`outputs/decision_b.txt`](outputs/decision_b.txt), at commit
`03b61a0` of `main`. No network call: every figure is recomputed from committed files, with
[`scripts/review_a_check.py`](scripts/review_a_check.py) (plain Python, independent of pair B's script and of ours),
output in [`outputs/review_a_check.txt`](outputs/review_a_check.txt).

## 1. What was recomputed

**The decision between `gpt-oss-20b` alone and `gpt-oss-120b` alone, and the figures that depend on it**
(section 2, section 3 and section 4 of `decision.md`), from `traces-td1.csv`, `reference-td1.csv` and `data/day-prices.csv`
(Groq Developer, 2026-12-02), with E = 50 USD per wrong answer and A = 5 USD per abstention:

| Figure | Pair B | Pair A recomputation | Difference |
|---|---|---|---|
| 20B: right / wrong / no answer | 18 / 2 / 0 | 18 / 2 / 0 | 0 |
| 20B: attempts, API USD per question | 21, 0.000205615 | 21, 0.000205615 | 0 |
| 20B: total USD per question | 5.000205615 | 5.000205615 | 0 |
| 120B: right / wrong / no answer | 19 / 1 / 0 | 19 / 1 / 0 | 0 |
| 120B: total USD per question | 2.500384103 | 2.500384103 | 0 |
| E* between 20B and 120B (USD per error) | 0.00356976 | 0.00356976 | 0 |
| Routing, business cost per question (0 wrong, 2 no answer) | 0.50 | 0.50 | 0 |
| Threshold on the routing API cost r | r < 2.000384103 | r < 2.000384103 | 0 |
| Wilson 95 % upper bound, 0 of 20 / 1 of 20 | 16.1 % / 23.6 % | 16.1 % / 23.6 % | 0 |
| Upper-bound error cost, 0 of 20 / 1 of 20 | 8.06 / 11.81 USD per question | 8.06 / 11.81 USD per question | 0 |

The outcomes of the routing line (18 / 0 / 2), of the two quorums (16 / 2 / 2 and 19 / 1 / 0) and the call counts of
the five other lines equal [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv).
The reading of the recommendation (retain customer routing, abstain on C15 and C17, recompute the amount before any
payment) follows from the figures of section 2 of `decision.md`; it is written as conditional, and it is.

## 2. What was found

1. **No difference on the recomputed figures.**
2. **Known subtotal of the day-model line.** `decision.md` writes 0.000000000 for "Ling" while 0 of 20 calls are priced.
   With no costable call the subtotal is unknown, not zero (missing data is N/A, never 0). Pair A made the same correction
   in its table (known subtotal N/A for that line).
3. **"Customer routing": 73 attempts (39/67) in `decision.md`, 74 attempts (40/68) in pair A's table.** The gap is one
   call, `gpt-oss-20b` on C10 (626 input + 243 output tokens = 0.0001939 USD). `decision.md` asks pair A to use the same
   interpretation of the F2b branch before merging tables. Pair A keeps its count: the TD 2 rule table gives
   `gpt-oss-20b` as the first call of F2b, behind the `reference` check
   ([`../td2/C/outputs/routing/rule-table.md`](../td2/C/outputs/routing/rule-table.md)), and the model value is what the
   check compares. Outcomes are the same (18 / 0 / 2) in both counts. We ask pair B to align on 74, or to write its reading
   down as an alternative, and not to merge the two subtotals.
4. **The payout line is not in the decision table.** On pair B's own formula, the fully priced payout line of pair A
   (20 right / 0 wrong / 0 no answer, API 0.00024507 USD per question) totals 0.000245 USD per question, against
   0.50 USD of business cost for customer routing plus an unknown API cost. The recommendation already asks for the
   stricter payout policy before any payment, so that line is exactly the extra check it describes. Two caveats to
   write next to it: the 20 / 0 / 0 comes from a check that recomputes the reference query on a bench where it exists
   for every question, and the cost of writing and maintaining that query for a new question is not measured. We suggest
   adding the line to the table or saying why it is left out.

## 3. What was fixed

- Item 2 (known subtotal of the day-model line): [`decision.md`](decision.md) and [`scripts/decision_b.py`](scripts/decision_b.py) now write N/A, not 0.000000000, for a line with no costable call.
- Item 3 (73 against 74 attempts): pair B aligns on pair A's count — first call of `gpt-oss-20b` on C10, then the reference check — so the customer line reads 74 attempts, 40/68, 0.025133670 USD in both tables; outcomes unchanged (18 / 0 / 2).
- Item 4 (payout line): a "Payout routing" line is added to the table of `decision.md` and to `decision_b.txt` (line 11): 20 / 0 / 0, 21 attempts, 20/20 priced, 0.000245075 USD per question, with the caveat that the reference query for a new question is not measured.
- The recommendation does not change; `outputs/decision_b.txt` and the lines cited in `slide3-sources.md` (lines 6, 9 and 10) are unchanged.

Commit before review: `03b61a0` — commit after review: `@@FIX@@`.

*AI use: section 3 of this file (pair B's answer) was written with Claude (AI) at the request of PERKINS Luca on 2026-12-11, together with the changes to `decision.md` and `scripts/decision_b.py` it lists; pair B must confirm them.*
