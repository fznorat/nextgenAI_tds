# TD 3, step 4 — Cross-review of pair C's tipping point by pair B

**Reviewers (pair B):** NORAT Faizan, SAAID Myriam, DE GENTILE Océane — **Reviewed:** [`analysis.md`](analysis.md)
(pair C), with [`scripts/analysis_c.py`](scripts/analysis_c.py) and [`outputs/analysis_c.txt`](outputs/analysis_c.txt), at
commit `7024de2` of `main`. No network call: every figure is recomputed from committed files, with
[`scripts/review_b_check.py`](scripts/review_b_check.py) (plain Python, it reads the traces and the day prices itself and
re-implements the 2-of-3 vote; it does not import pair C's script), output in
[`outputs/review_b_check.txt`](outputs/review_b_check.txt). E = 50 USD and A = 5 USD are the values of
[`decision.md`](decision.md).

## 1. What was recomputed

**The tipping point of `analysis.md` §3** (`gpt-oss-20b` alone against `gpt-oss-120b` alone, moving number E), and the
figures that hang on it:

| Figure | Pair C | Pair B recomputation | Difference |
|---|---|---|---|
| 20B: right / wrong / none; cost per question (USD) | 18 / 2 / 0; 0.0002056 | 18 / 2 / 0; 0.0002056 | 0 |
| 120B: right / wrong / none; cost per question (USD) | 19 / 1 / 0; 0.0003841 | 19 / 1 / 0; 0.0003841 | 0 |
| E\* = (0.0003841 − 0.0002056) / (2/20 − 1/20) | 0.00357 USD per error | 0.00357 USD per error | 0 |
| E = 50 over E\* | 14,007 times | 14,007 times | 0 |
| Second tipping point: day panel 19 / 1 / 0, known calls per question | 0.0005897 against 0.0003841: none for a price ≥ 0 | 0.0005897 against 0.0003841: none for a price ≥ 0 | 0 |
| Wilson 95 % interval, 0 / 1 / 2 wrong of 20 | 0–16.1 %, 0.9–23.6 %, 2.8–30.1 % | 0–16.1 %, 0.9–23.6 %, 2.8–30.1 % | 0 |
| Modified case: day panel outcome | 16 / 0 / 4 | 16 / 0 / 4 | 0 |
| Modified case: 20B alone against the day panel | E\* = 10 + 10 p USD per error | E\* = 10 + 10 p USD per error | 0 |
| Modified case: 20B alone against answering nothing | E\* = 49.9979 USD per error | E\* = 49.9979 USD per error | 0 |

## 2. What was found

On the version of `analysis.md` at `7024de2`:

1. **No difference on the recomputed figures** of the table above.
2. **§5 read the two models at different points.** Its example (the section was a placeholder) compared `gpt-oss-120b` at its upper bound (23.6 %, 11.81 USD
   per question in errors) with `gpt-oss-20b` at its *observed* rate (5.00), and concluded that the order reverses.
   Both read at their upper bounds give 11.81 against 15.05: the order is kept. What the intervals show is that they
   overlap, so twenty questions cannot rank the two models.
3. **Coverage of the two panels.** `analysis.md` wrote "45/65" and "41/61 attempts" for the known subtotals; the
   definition (priced calls / calls with a token counter) gives **40/60** for both, which is what
   `outputs/analysis_c.txt` and pair A's table print.
4. **E and A differed from pair B's.** `analysis.md` and the script defaults used E = 200 and A = 2 USD (the lecture
   example); `decision.md`, the slides and `slide3-sources.md` use E = 50 and A = 5 USD. Both are far above E\*, so the
   conclusion on the two single models does not change, but the totals could not be compared between files.
5. **Row 6 of §2 read 17 / 0 / 3 for the routing rule** (score of the per-family quorums). The rule scores 18 / 0 / 2:
   on C10 it verifies the value of `gpt-oss-20b` with the reference query instead of voting.
6. **§3, §5 and §7 were placeholders**; the modified case had no tipping point yet.
7. **A knife edge the analysis should state.** At E = 50 and A = 5, `gpt-oss-20b` alone (2 errors of 20) costs the
   same as sending all twenty questions to a person (E\* = 49.9979 USD): the single model is indifferent between
   answering and giving up.

## 3. What was fixed

Items 2 to 7 are corrected in [`analysis.md`](analysis.md) (new sections 3, 5 and 7, row 6, the coverage of the two
panels, the second tipping point and the knife edge), in [`scripts/analysis_c.py`](scripts/analysis_c.py) (the full
version of pair C restored, defaults E = 50 and A = 5) and in [`outputs/analysis_c.txt`](outputs/analysis_c.txt)
(regenerated). Commit before review: `7024de2` — commit after review: `2c22969`.

*AI use: this review was written with Claude (AI) at the request of PERKINS Luca (pair A), on behalf of pair B, from a recomputation with `scripts/review_b_check.py`; pair B must confirm it.*
