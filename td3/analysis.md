# TD 3 — Analysis (pair C): tipping point, uncertainty, limits

Session 3, 11 December 2026. Pair C: KUETE Richard, KHADRAOUI Oussama *(other pair C members: to add)*.
No network call was made: every figure below is read from committed files.
Reproduce from the repository root:

```powershell
python td3/scripts/analysis_c.py --error-cost 200 --abstention-cost 2   # output saved in td3/outputs/analysis_c.txt
```

Inputs: [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv) (106 real attempts),
[`traces-day-model.csv`](traces-day-model.csv) (20 **replayed** lines of the day model),
[`day-prices.csv`](day-prices.csv) (Groq Developer prices dated 2026-12-02, USD excl. tax per million tokens).

> The cost figures below were recomputed by pair C, independently of pair A. They must equal the
> lines of pair A's configuration table. Any difference is recorded in `review-C.md`.

> **Use case and its two costs.** In this analysis the use case is a **figure shown to the customer**,
> with **E = 200 USD per wrong answer** and **A = 2 USD per question with no answer** (a person answers
> by hand). These values come from the example in Lecture 3, slide 33, not from a business. Pair B sets
> the final values in [`decision.md`](decision.md). If they differ, rerun the script with
> `--error-cost` and `--abstention-cost`. The tipping points E* in §3 do not depend on E. The totals
> (§2), the reading at the upper bound (§5) and the modified case (§7) do.

## 1. Formulas (written before the figures)

Total cost per question of a configuration X:

```
total_X = calls_X / 20 + (wrong_X / 20) × E + (no_answer_X / 20) × A
```

- `calls_X` is the API-equivalent cost of the calls of X on the twenty questions:
  Σ (input tokens × input price + output tokens × output price) / 10^6, retries included. On Groq,
  the reasoning tokens are already inside `tokens_completion` and are counted once. A call refused
  before any answer (HTTP 429 or 404) has no token counter, stays in `attempts` and costs 0.
- `wrong_X / 20` is the frequency of wrong answers observed on the twenty questions, at the final
  attempt.
- `no_answer_X / 20` counts the abstentions of a quorum, or a cell with no value (`sql_invalid`,
  `sql_rejected`).
- Coverage is costed calls over calls that returned an answer (`costed_attempts / known_usage_attempts`).
  Refused calls are not in the denominator.
- `E` is the cost of one error and `A` the cost of one abstention (see the box above).

## 2. Inputs read in the traces

| Configuration | Nature | Attempts (refused) | Coverage | Calls cost on 20 q (USD) | Per question (USD) | Right / wrong / no answer |
|---|---|---|---|---|---|---|
| `openai/gpt-oss-20b` alone | real | 21 (1 × HTTP 429, C19) | 20/20 | 0.0041123 | **0.0002056** | 18 / 2 / 0 (wrong C02, C11) |
| `openai/gpt-oss-120b` alone | real | 20 (0) | 20/20 | 0.0076821 | **0.0003841** | 19 / 1 / 0 (wrong C19) |
| Day model `inclusionai/ling-3.0-flash-sante:free` alone | **replay** | 20 (0) | 0/20 | N/A | N/A | 18 / 2 / 0 (wrong C18, C19) |
| 2-of-3 TD 2 panel: 120b + Cohere + Qwen | real | 65 (5 × HTTP 429, Qwen) | 40/60 | N/A, known subtotal 0.0287885 | N/A | 16 / 2 / 2 (wrong C10, C15; none C17, C19) |
| 2-of-3 day panel: 120b + 20b + day model | real + replay | 61 (1 × HTTP 429, 20b) | 40/60 | N/A, known subtotal 0.0117944 | N/A | 19 / 1 / 0 (wrong C19) |
| Our routing rule (TD 2) | real | from pair A's table | from pair A's table | from pair A's table | from pair A's table | TD 2 per-family panels: 17 / 0 / 3 ([`quorum-by-family-td1.csv`](../td2/C/analysis/csv/quorum-by-family-td1.csv), `rule_panel_*`) |

Only the two single Groq models are fully priced. Cohere, Dots and the day model have no paid route
of the exact same model (`day-prices.csv`), so every configuration that calls them is **N/A**, shown
with its coverage, never 0. A known subtotal is not the cost of the configuration.

**Total cost per question at E = 200 USD and A = 2 USD:**

| Configuration | Calls / q | Wrong | No answer | Errors + abstentions / q | Total / q |
|---|---|---|---|---|---|
| `gpt-oss-20b` alone | 0.0002056 | 2 of 20 | 0 of 20 | 20.0000 | **20.0002 USD** |
| `gpt-oss-120b` alone | 0.0003841 | 1 of 20 | 0 of 20 | 10.0000 | **10.0004 USD** |
| Day model alone | N/A | 2 of 20 | 0 of 20 | 20.0000 | N/A |
| TD 2 panel | N/A | 2 of 20 | 2 of 20 | 20.2000 | N/A |
| Day panel | N/A | 1 of 20 | 0 of 20 | 10.0000 | N/A |

On every line the error term is more than 26 000 times the call term: 10 USD against 0.0004 USD.

**A wrong consensus in the day panel.** On **C19**, `gpt-oss-120b` (`groq:openai/gpt-oss-120b:C19`) and the
day model (`openrouter:inclusionai/ling-3.0-flash-sante:free:C19`) both return **0**, while the reference
is 1990. The 2-of-3 day panel therefore keeps a wrong value. This is the same "attractor value 0" seen
on C15 in TD 2. The deterministic reference check of TD 2
([`age_guard_td2.py`](../td2/C/scripts/age_guard_td2.py)) recomputes C19 and would detect it.

## 3. Tipping points

### 3.1 Moving number: E, the cost of an error (`gpt-oss-20b` alone vs `gpt-oss-120b` alone)

These are the only two lines whose total cost is fully known, and they differ in wrong answers
(2 of 20 against 1 of 20), so the cost of an error can change the decision. Neither line abstains,
so `A` drops out.

```
total_20b  = 0.0002056 + (2/20) × E
total_120b = 0.0003841 + (1/20) × E

0.0002056 + 0.10 E = 0.0003841 + 0.05 E
E* = (0.0003841 − 0.0002056) / (0.10 − 0.05) = 0.00357 USD per error
```

- **Below 0.00357 USD per error** (about a third of a cent), `gpt-oss-20b` alone is cheaper.
- **Above 0.00357 USD per error**, `gpt-oss-120b` alone is cheaper: one error fewer in twenty
  questions outweighs the price difference of 0.000179 USD per question.
- **Our use case** is a figure shown to the customer at E = 200 USD per error. That is about
  **56 000 times E\***, so the use case sits far above the threshold. The price of the calls does not
  decide; the number of errors does.

### 3.2 Moving number: the price of the day model (`gpt-oss-120b` alone vs the day panel)

The two lines have the same outcome on this batch: 19 / 1 / 0. With equal wrong answers, E cannot
change the decision, so the number that moves is the one that is missing, the price of the day
model (`p`, USD per question).

```
calls_day_panel / q = 0.0005897 + p        calls_120b / q = 0.0003841
equal  =>  p = 0.0003841 − 0.0005897 = −0.0002056 USD per question
```

A price cannot be negative, so there is no tipping point. **For any price of the day model, the
day panel costs at least 0.0002056 USD per question more than `gpt-oss-120b` alone and gives the same
outcome on these twenty questions.** On C19 its second opinion agreed with the wrong answer.

## 4. Uncertainty (95 % Wilson interval, n = 20, z = 1.96)

| Wrong answers / 20 | Observed rate | 95 % interval | Used for |
|---|---|---|---|
| 0 | 0 % | 0 % to 16.1 % | TD 2 per-family panels (0 wrong); day panel in the modified case |
| 1 | 5 % | 0.9 % to 23.6 % | `gpt-oss-120b` alone, day panel |
| 2 | 10 % | 2.8 % to 30.1 % | `gpt-oss-20b` alone, day model alone, TD 2 panel |

The tipping point rests on 1 error against 2 in twenty questions. The two intervals overlap almost
entirely (0.9–23.6 % and 2.8–30.1 %), so **twenty questions do not establish that `gpt-oss-120b`
makes fewer errors than `gpt-oss-20b`.** A configuration with 0 wrong answers can still have a true
rate of up to 16.1 %, which is about 3 / n.

## 5. Decision read at the upper bound

The decision uses the wrong-answer frequency of `gpt-oss-120b`, the model that answers in the
cheapest fully costed configuration: 1 of 20. We replace it by the upper bound of its interval:

```
upper_120b = 0.0003841 + 0.2361 × 200 + 0/20 × 2 = 47.23 USD per question   (observed: 10.00)
upper_20b  = 0.0002056 + 0.3010 × 200 + 0/20 × 2 = 60.21 USD per question   (observed: 20.00)
```

- When both models are taken at their upper bound, the order does not change: 47.23 USD against
  60.21 USD. But the two intervals overlap, so this batch cannot settle the order.
- At its upper bound, `gpt-oss-120b` alone could be wrong on about one customer figure in four, at a
  cost of **47.23 USD per question** in errors. That is 4.7 times the observed 10.00 USD, and above
  the 20.00 USD observed for `gpt-oss-20b`.
- **Reading:** the recommendation holds only with a check. A figure shown to a customer needs a quorum
  or a deterministic check, and the day panel is no protection here, because it agreed on a wrong
  value on C19. The check that holds at the upper bound is the deterministic reference check, which
  catches a wrong value before the customer sees it. One model alone with no check is ruled out for
  this use case.

## 6. Limits

1. **The twenty questions are not independent and are not drawn from real traffic.** They are built
   in families (period, age, product, combined) on one database of 397 order lines
   (`SELECT COUNT(*) FROM orders` on the kit's `boutique.sqlite`). One SQL habit, the age clause, causes
   most failures at once: 10 of 20 questions carry an age clause (C02, C08–C11, C15–C19), and every
   wrong answer in §2 is one of them.
2. **The reference values exist only on this test bench.** In production there is no answer key. The
   deterministic check of our rule is the only stand-in, and it covers the age families only.
3. **The day-model lines are replayed** (`nature = replay`, run of 2026-09-25). Their latency, tokens
   and cost come from an earlier run, not from a call of 11 December, and they are not consumption of
   the day.
4. **Twenty questions give no general error rate, no permanent ranking and no guaranteed error
   bound from a quorum.** C10 (TD 2 panel) and C19 (day panel) show quorums agreeing on a wrong value.
5. **Half of the costs are unknown.** Three of the six models have no documented paid route, so every
   quorum and the day model are N/A. A known subtotal is not the cost of the configuration.
6. **The prices are a snapshot** (2026-12-02). The input prices of 120b and 20b more than doubled
   since 5 October (0.15 → 0.33 and 0.075 → 0.17 USD per million), so the tipping point moves with
   the next price change.
7. **One run per cell, at temperature 0.** The variation of a model between two calls is not measured,
   and the 429 refusals depend on the rate limits at the time of the run.
8. **E and A are assumed** (Lecture 3 example), not given by a business. E* does not depend on them,
   but the totals do.

## 7. Modified case: `openai/gpt-oss-120b` withdrawn (HTTP 404)

The same script prints the new table: every call to `gpt-oss-120b` becomes a call refused before any
answer, with no token and a cost of 0. The withdrawn member stays in n = 3 and does not vote, so a
panel answers only when its two other members return the same value.

| Configuration | Attempts (refused) | Coverage | Calls / q | Right / wrong / no answer | Total / q at E = 200, A = 2 |
|---|---|---|---|---|---|
| `gpt-oss-20b` alone | 21 (1) | 20/20 | 0.0002056 | 18 / 2 / 0 | 20.0002 USD (unchanged) |
| `gpt-oss-120b` alone | 20 (20 × HTTP 404) | N/A (0 answered calls) | 0 | 0 / 0 / 20 | 2.0000 USD (all to a person) |
| Day model alone | 20 (0) | 0/20 | N/A | 18 / 2 / 0 | N/A (unchanged) |
| TD 2 panel: Cohere + Qwen must agree | 65 (25) | 20/40 | N/A | 11 / 2 / 7 (wrong C10, C15) | N/A; errors + abstentions 20.70 |
| Day panel: 20b + day model must agree | 61 (21) | 20/40 | N/A | 16 / **0** / 4 (none C02, C11, C18, C19) | N/A; errors + abstentions 0.40 |

**The tipping point moves.** Line 2 of the first analysis no longer answers, so the 20b-against-120b
comparison disappears. The new comparison is `gpt-oss-20b` alone against the day panel. The panel
turns the 2 errors of 20b and the 2 errors of the day model into 4 abstentions, because the two
members never agree on a wrong value in this batch. With `p` the unknown cost of the day-model calls
per question:

```
0.0002056 + 2/20 × E  =  0.0002056 + p + 4/20 × 2
E* = 4.00 + 10 × p USD per error      (p = 0  =>  E* = 4.00 USD)
```

At E = 200 USD, the day panel is cheaper as long as the day-model calls cost less than **19.60 USD
per question**. The most expensive priced model on this bench, Qwen, costs 0.0011 USD per question.
The panel's total stays N/A because its price is missing.

**Uncertainty in the modified case.** The panel has 0 wrong of 20, but the 95 % interval is
**0 % to 16.1 %**. At the upper bound, its errors would cost 0.161 × 200 = **32.2 USD per question**,
on top of 0.40 USD of abstentions. The panel therefore still needs the deterministic reference check
for a customer figure: 0 wrong out of 20 is not proof that it makes no errors.

Sending everything to a person (120b withdrawn, 20 of 20 with no answer) costs 2.00 USD per
question. This beats `gpt-oss-20b` alone as soon as E > **20.00 USD** per error
(20/20 × 2 = 0.0002056 + 2/20 × E). At 200 USD per error, answering with one model and no check is
worse than not answering at all.
