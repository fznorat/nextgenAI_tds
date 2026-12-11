# TD 3, step 5 — the modified case of the day

**The fact** ([`data/modified-case-en.md`](data/modified-case-en.md)): this morning the provider withdrew
`openai/gpt-oss-120b`. Every call to it is refused before any answer — HTTP 404, no value, no token
counter — and no other route serves this exact model, so the paid route
`groq-developer:openai/gpt-oss-120b` of our routing rule is withdrawn with it. Prices and the other
models do not change. Our sub-group replaced no model in TD 1, so the withdrawn model is line 2 of
our table itself.

**Who writes what.** Pair A rebuilds the table (sections 1 and 3 below). Pair B decides again
(section 2, left to pair B, with the arithmetic prepared). No network call: everything is recomputed
from the committed traces.

## 1. The new table

[`analysis/csv/modified-case-table.csv`](analysis/csv/modified-case-table.csv) — same nine lines,
same 26 columns as [`analysis/csv/configuration-comparison.csv`](analysis/csv/configuration-comparison.csv),
which is kept untouched.

```powershell
python td3/scripts/build_configuration_table.py --withdraw openai/gpt-oss-120b
```

| Configuration | Attempts | Refused | Coverage | API equivalent | Per question | Right / wrong / no answer |
|---|---:|---:|---:|---|---|---|
| `gpt-oss-20b` alone | 21 | 1 | 20/20 | 0.0041123 | **0.0002056** | 18 / 2 / 0 |
| `gpt-oss-120b` alone **(withdrawn)** | 20 | **20** | 0/0 | 0.0000000 | 0.0000000 | **0 / 0 / 20** |
| day model alone (replay) | 20 | 0 | 0/20 | N/A | N/A | 18 / 2 / 0 |
| 2-of-3 quorum of TD 2 | 65 | 25 | 20/40 | N/A | N/A | 11 / 2 / 7 |
| 2-of-3 quorum of the day | 61 | 21 | 20/40 | N/A | N/A | 16 / 0 / 4 |
| routing rule — dashboard | 49 | 14 | 25/35 | N/A | N/A | 18 / 0 / 2 |
| routing rule — customer | 74 | 25 | 21/49 | N/A | N/A | 16 / 0 / 4 |
| routing rule — payout | 25 | 5 | 20/20 | 0.0070428 | **0.0003521** | **20 / 0 / 0** |
| 3-of-5 quorum (optional) | 106 | 26 | 40/80 | N/A | N/A | 14 / 1 / 5 |

Known subtotals of the N/A lines — never the cost of the configuration: TD 2 quorum 0.0211064 on
20/40; day quorum 0.0041123 on 20/40; rule dashboard 0.0140332 on 25/35; rule customer 0.0178009 on
21/49; 3-of-5 0.0252187 on 40/80; day model alone 0 on 0/20 priced calls.

**How the rule reacts.** Its text does not change. On F2 the first call `gpt-oss-120b` is refused,
so the rule moves to the next model of its "If unavailable" chain, `qwen/qwen3.8-27b`, and **both
calls are counted**: the refusal and the call that answers. On F1, F2b and F3 the first call is
`gpt-oss-20b`, which is unaffected. On F4 the 3-of-5 check keeps n = 5: the withdrawn member stays
in the panel and does not vote, so three of the four remaining must agree.

## 2. The new decision — pair B

To keep: the use case, the cost of an error `E` and the cost of an abstention `A`. The figures below
use the ones published in [`analysis.md`](analysis.md) — figure shown to the customer,
**E = 200 USD per error, A = 2 USD per abstention**. Recomputed on the new table with
`total = calls per question + (wrong / 20) x E + (no answer / 20) x A`:

| Configuration | Before | After | Total after |
|---|---|---|---|
| `gpt-oss-20b` alone | 20.0002056 | 20.0002056 | complete |
| `gpt-oss-120b` alone | 10.0003841 | 2.0000000 | complete, **and meaningless — see below** |
| routing rule — payout | 0.0002451 | **0.0003521** | complete |
| routing rule — dashboard | N/A, err+abst 0.20 | N/A, err+abst 0.20 | **N/A** |
| routing rule — customer | N/A, err+abst 0.20 | N/A, err+abst 0.40 | **N/A** |
| 2-of-3 quorum of the day | N/A, err+abst 10.00 | N/A, err+abst **0.40** | **N/A** |
| 2-of-3 quorum of TD 2 | N/A, err+abst 20.20 | N/A, err+abst 20.70 | **N/A** |
| 3-of-5 quorum | N/A, err+abst 10.30 | N/A, err+abst 10.50 | **N/A** |

More than three configurations are costed, and for every line whose cost of calls is N/A the error
and abstention part is written with the total declared N/A.

**The trap to state out loud.** The withdrawn model alone now shows the second lowest total,
2.0000000 USD per question, because it has no error: it answers nothing, so its 20 abstentions cost
20/20 x 2 = 2 USD and its calls cost 0. **A configuration that answers nothing is not cheap, it is
absent.** It must be excluded from the comparison, not ranked in it — the figure is only in the
table because the statement asks for every line.

**Recommendation and its check: pair B.** What the table supports: the routing rule on the payout
use is the only line that is both fully costed and without a wrong answer, and its check is the
deterministic reference recomputation. The use case named in `analysis.md` is a figure shown to the
customer, for which the rule applies a 2-of-3 quorum per family and a 3-of-5 on F4, and that
variant is N/A on cost with 4 abstentions out of 20.

**What the withdrawal costs per question**, for the payout variant of the rule:
`0.0003521 − 0.0002451 = +0.0001070 USD per question`, that is **+43.7 %** — because `qwen` replaces
`gpt-oss-120b` on F2 at 0.80 / 4.00 USD per million instead of 0.33 / 0.71. Pair B completes this
line for whichever configuration it recommends.

## 3. The difference explained, line by line

| Line | What changes |
|---|---|
| `gpt-oss-20b` alone | **Nothing.** It never calls the withdrawn model: 21 attempts, 1 refusal (the pre-existing HTTP 429 on C19), 20/20 coverage, 0.0002056 USD per question, 18 / 2 / 0. |
| `gpt-oss-120b` alone | **Everything.** 20 attempts kept, all 20 now refused, coverage 0/0, no token, calls cost 0, and 0 right / 0 wrong / 20 no answer. Its two cost columns read 0 because nothing was consumed, not because the service is free. |
| day model alone | **Nothing.** It does not call the withdrawn model. Still a replayed line, still N/A on 0/20 priced calls, 18 / 2 / 0. |
| 2-of-3 quorum of TD 2 | Attempts stay at 65, refusals go from 5 to 25 (the 20 refused calls to 120b join the 5 HTTP 429 of qwen), coverage falls from 40/60 to 20/40, the known subtotal from 0.0287885 to 0.0211064. Cohere and qwen must now agree alone: **16 / 2 / 2 becomes 11 / 2 / 7**. Five right answers become abstentions; the two errors, C10 and C15, are unchanged, because they come from the mistake cohere and qwen share, not from 120b. |
| 2-of-3 quorum of the day | Attempts stay at 61, refusals 1 to 21, coverage 40/60 to 20/40, subtotal 0.0117944 to 0.0041123. 20b and the day model must agree alone: **19 / 1 / 0 becomes 16 / 0 / 4**. It **loses its only error**: on C19 the wrong value 0 was carried by 120b and the day model together; without 120b the 0 no longer reaches 2 votes, so C19 becomes an abstention (with C02, C11 and C18). |
| routing rule — dashboard | Attempts rise 45 to 49: on the four F2 questions the rule now pays a refusal plus a call to qwen. Refusals 5 to 14, coverage 30/40 to 25/35. **The answers do not change: 18 / 0 / 2.** qwen is 4/4 on F2, exactly where 120b was, so the fallback holds. |
| routing rule — customer | Attempts stay at 74 — the panels are unchanged, 120b is simply refused inside them — refusals 6 to 25, coverage 40/68 to 21/49. **18 / 0 / 2 becomes 16 / 0 / 4**: on the F1 and F2 panels qwen and dots must now agree alone, and they disagree on C02 and C08. |
| routing rule — payout | Attempts 21 to 25 (four refusals plus four calls to qwen on F2), refusals 1 to 5, coverage stays **20/20**, so the line stays fully costed: 0.0049015 to 0.0070428 USD, 0.0002451 to 0.0003521 per question. **Answers unchanged: 20 / 0 / 0.** |
| 3-of-5 quorum (optional) | Attempts stay at 106, refusals 6 to 26, coverage 60/100 to 40/80. **16 / 1 / 3 becomes 14 / 1 / 5.** C10 stays wrong: cohere, qwen and dots still share 119410, and three votes still carry it — losing a member does not repair a shared mistake. |

### What the withdrawal does, in one sentence

**It turns right answers into abstentions, not into errors.** No line gains a wrong answer; the day
quorum even loses its only one. Every quorum becomes more silent, and the rule survives on the
families where its fallback chain names an available model that was already right there. Two
consequences for the oral:

1. **The abstention cost `A` now decides.** Before the withdrawal the comparison turned on errors;
   after it the surviving panels abstain 4, 5 and 7 times out of 20, so the arithmetic moves to `A`,
   which rests on one line of `decision.md` and not on a measurement.
2. **The tipping point of [`analysis.md`](analysis.md) §3 loses one of its two configurations.**
   `gpt-oss-120b` alone no longer answers, so `gpt-oss-20b` alone is the only single model left with
   a complete cost, and it must be compared with the rule instead.

## Checks before the commit

- [x] On each line of the new table, right + wrong + no answer = 20, and the cost per question is
      divided by 20 — verified on all nine lines.
- [x] The refused calls are in `attempts` and in `access_failures`, and not in
      `known_usage_attempts` — verified on all nine lines.
- [x] A line with a model that has no dated price keeps N/A, its coverage and its known subtotal.
- [x] A use case with a customer or a payment keeps a quorum or a deterministic check, for the next
      model of the routing rule too: the fallback to qwen on F2 is covered by the same check as the
      first call (`reference` on the payout use, 2-of-3 on the customer use).
- [x] Each figure of section 2 is read in the new table.
- [ ] Section 2's recommendation and the `E` / `A` of `decision.md` — pair B.
