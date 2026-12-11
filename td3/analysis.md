# TD 3 — Analysis (pair C): tipping point, uncertainty, limits

Session 3, 11 December 2026. No network call: every figure is read from committed files.
Reproduce from the repository root:

```powershell
python td3/scripts/analysis_c.py      # output saved in td3/outputs/analysis_c.txt (E = 50, A = 5, pair B's values)
```

Inputs: [`../td1/data/traces/traces-td1.csv`](../td1/data/traces/traces-td1.csv) (106 real attempts),
[`data/traces-day-model.csv`](data/traces-day-model.csv) (20 **replayed** lines of the day model),
[`data/day-prices.csv`](data/day-prices.csv) (Groq Developer prices dated 2026-12-02, USD excl. tax per million tokens).

> The cost figures below were recomputed by pair C, independently of pair A. They must equal the
> lines of pair A's configuration table; any difference is recorded in `review-C.md`.

## 1. Formulas (written before the figures)

Total cost per question of a configuration X:

```
total_X = calls_X / 20 + (wrong_X / 20) × E + (no_answer_X / 20) × A
```

- `calls_X`: API-equivalent cost of the calls of X on the twenty questions =
  Σ (input tokens × input price + output tokens × output price) / 10^6, retries included.
  A call with no token counter (HTTP 429) costs 0 and is counted in `attempts`.
- `wrong_X / 20`: frequency of wrong answers observed on the twenty questions (final attempt).
- `no_answer_X / 20`: abstentions of a quorum, or a cell with no value (`sql_invalid`, `sql_rejected`).
- `E`: cost of one error in our use case, `A`: cost of one abstention — both set by pair B in
  `decision.md`, with their source.

## 2. Inputs read in the traces

| Configuration | Nature | Attempts | Calls cost on 20 q (USD) | Per question (USD) | Right / wrong / no answer |
|---|---|---|---|---|---|
| `openai/gpt-oss-20b` alone | real | 21 (1 × HTTP 429) | 0.0041123 | **0.0002056** | 18 / 2 / 0 (C02, C11) |
| `openai/gpt-oss-120b` alone | real | 20 | 0.0076821 | **0.0003841** | 19 / 1 / 0 (C19) |
| Day model `inclusionai/ling-3.0-flash-sante:free` alone | **replay** | 20 | N/A, 0/20 attempts priced | N/A | 18 / 2 / 0 (C18, C19) |
| 2-of-3 TD 2 panel: 120b + Cohere + Qwen | real | 65 | N/A, known subtotal 0.0287885 on 40/60 priced calls | N/A | 16 / 2 / 2 (wrong C10, C15) |
| 2-of-3 day panel: 120b + 20b + day model | real + replay | 61 | N/A, known subtotal 0.0117944 on 40/60 priced calls | N/A | 19 / 1 / 0 (wrong C19) |
| Our routing rule (TD 2), customer use | real | 74 (6 refused) | N/A, known subtotal 0.0251337 on 40/68 attempts | N/A | 18 / 0 / 2 (abstains on C15, C17) |

The routing rule on the **payout** use is also fully priced (21 attempts, 0.0049015 USD, 0.0002451 USD per question, 20 / 0 / 0): its check is the deterministic reference query, which adds no model call.
The first version of this row read 17 / 0 / 3, the score of the per-family quorums. The rule itself scores **18 / 0 / 2**: on C10 (F2b) it does not vote, it calls `gpt-oss-20b` and verifies the value with the reference query, so C10 is right (pair A's table, `README.md` section "Two readings of line 6").

Only the two single Groq models are fully priced among the single models: Cohere, Dots and the day model have no paid route
of the exact same model (`data/day-prices.csv`), so every configuration that calls them is **N/A** with
its coverage, never 0.

New fact visible in the day panel: on **C19**, `gpt-oss-120b` and the day model both return **0**
(reference 1990), so the 2-of-3 day panel keeps a wrong value — the same "attractor value 0" seen on
C15 in TD 2 (a hypothesis, not tested).

## 3. Tipping point

**Configurations:** `gpt-oss-20b` alone vs `gpt-oss-120b` alone — the only two lines whose total
cost is fully known, and they do not have the same number of wrong answers (2 vs 1), so the cost of
an error can change the decision.
**Moving number:** `E`, the cost of one error (USD). Neither line abstains, so `A` drops out.

```
total_20b  = 0.0002056 + (2/20) × E
total_120b = 0.0003841 + (1/20) × E

0.0002056 + 0.10 E = 0.0003841 + 0.05 E
E* = (0.0003841 − 0.0002056) / (0.10 − 0.05) = 0.00357 USD per error
```

- **Below 0.00357 USD per error** (about a third of a cent), `gpt-oss-20b` alone is cheaper.
- **Above 0.00357 USD per error**, `gpt-oss-120b` alone is cheaper: one error less in twenty
  questions outweighs the price difference of 0.000179 USD per question.
- **Our use case** ([`decision.md`](decision.md) section 1, pair B): a revenue figure shown to a customer and
  used to calculate a refund or payout. **E = 50 USD** per wrong answer (correction and rework) and **A = 5 USD**
  per abstention (10 minutes of analyst time at 30 USD/h) are hypothetical allowances, not measured losses.
  E = 50 is **14,007 times E\*** (`outputs/analysis_c.txt`), so the use case sits far **above** the threshold: the
  price of the calls does not decide, the number of errors does.
- **Second tipping point, 120b alone vs the day panel.** Both score 19 / 1 / 0, and the panel adds the 20b and
  day-model calls to the 120b calls (0.0005897 against 0.0003841 USD per question, day model counted at 0).
  There is no price of the day model at which the panel is cheaper (it would have to be negative).

## 4. Uncertainty (95 % Wilson interval, n = 20, z = 1.96)

| Wrong answers / 20 | Observed rate | 95 % interval | Used for |
|---|---|---|---|
| 0 | 0 % | 0 % to 16.1 % | our routing rule (0 wrong) |
| 1 | 5 % | 0.9 % to 23.6 % | `gpt-oss-120b` alone, day panel |
| 2 | 10 % | 2.8 % to 30.1 % | `gpt-oss-20b` alone, day model alone, TD 2 panel |

The tipping point rests on 1 error versus 2 in twenty questions. The two intervals overlap almost
entirely (0.9–23.6 % and 2.8–30.1 %): **twenty questions do not establish that `gpt-oss-120b`
errs less often than `gpt-oss-20b`.** A rule with 0 wrong answers can still have a true rate of
up to 16.1 %.

## 5. Decision read at the upper bound

Method: replace the observed frequency by the upper bound of its interval and recompute the error part per
question, `upper_X = calls_X / 20 + upper_bound_X × E + (no_answer_X / 20) × A`, with E = 50 and A = 5.

| Configuration | Wrong / 20 | Upper bound | Error part at the upper bound (USD/q) | Observed abstention part (USD/q) |
|---|---|---|---|---|
| Customer routing rule (recommended by pair B) | 0 | 16.1 % | 8.06 | 0.50 (2 / 20 × 5) |
| `gpt-oss-120b` alone | 1 | 23.6 % | 11.81 | 0 |
| `gpt-oss-20b` alone | 2 | 30.1 % | 15.05 | 0 |

- The recommended rule stays the cheapest of the three at the upper bound (8.56 USD/q against 11.81 and 15.05),
  unless its own calls cost more than about 3.25 USD per question; its known calls cost 0.0013 USD per question.
- Read only one model at its upper bound against the other at its observed rate and the order reverses:
  `gpt-oss-120b` at 23.6 % costs 11.81 USD/q in errors, above the 5.00 observed for `gpt-oss-20b`. Read both at
  their upper bounds and the order is kept (11.81 against 15.05). The intervals overlap, so the twenty questions
  cannot say which of the two errs less often.
- **Zero errors is not zero risk.** The rule's 0 wrong of 20 is observed on the questions it was built from, and
  its true rate can be up to 16.1 %. A use case with a customer or a payment keeps the deterministic check and
  the independent approval before payment.

## 6. Limits

1. **The twenty questions are not independent and not drawn from real traffic.** They are built
   in families (period, age, product, combined) on one database of 397 order lines; one SQL habit
   (the age clause) causes most failures at once.
2. **The reference values exist only on this test bench.** In production there is no answer key:
   the deterministic check of our rule is the only stand-in, and it covers the age families only.
3. **The day-model lines are replayed** (`nature = replay`): latency, tokens and cost come from an
   earlier run, not from a call of 11 December, and they are not consumption of the day.
4. **Twenty questions give no general error rate, no permanent ranking and no guaranteed error
   bound from a quorum.** C10 (TD 2) and C19 (day panel) show quorums agreeing on a wrong value.
5. **Half of the costs are unknown:** three of the six models have no documented paid route, so
   every quorum and the day model are N/A; a known subtotal is not the cost of the configuration.
6. **Prices are a snapshot** (2026-12-02): the input prices of 120b and 20b more than doubled
   since 5 October (0.15 → 0.33 and 0.075 → 0.17 USD per million), so the tipping point moves with
   the next price change.

## 7. Modified case (after 15:30)

`gpt-oss-120b` is withdrawn (HTTP 404, no token, cost 0). The first tipping point loses one of its two
configurations: `gpt-oss-20b` alone is the only single model with a complete cost. New table of pair A:
[`analysis/csv/modified-case-table.csv`](analysis/csv/modified-case-table.csv); the figures below are in
[`outputs/analysis_c.txt`](outputs/analysis_c.txt) (section "Modified case of the day").

- **Outcomes.** Day panel 19 / 1 / 0 → 16 / 0 / 4, TD 2 panel 16 / 2 / 2 → 11 / 2 / 7. The withdrawal turns right
  answers into abstentions, not into errors.
- **New tipping point, `gpt-oss-20b` alone against the day panel** (16 / 0 / 4). With p the price per question of
  the day-model calls, E\* = (4/20 × 5 + p) / (2/20) = 10 + 10 p USD per error. With p = 0, E\* = 10 USD; our
  E = 50 is above it, so the panel is cheaper as long as p stays below 4 USD per question. p is N/A (no paid
  route), but the known calls cost 0.0002 USD per question.
- **A knife edge to state out loud.** `gpt-oss-20b` alone against sending every question to a person (what the
  withdrawn model now amounts to): E\* = 49.9979 USD. With E = 50 and A = 5, two errors in twenty cost
  (2 / 20) × 50 = 5 USD, exactly the 20 / 20 × 5 = 5 USD of twenty abstentions. The model alone is therefore
  indifferent between answering and giving up, and any higher E or lower A tips it.
- **Interval of the new recommendation.** The recommended routing rule on the payout use (reference check on
  every answer, [`modified-case.md`](modified-case.md) section 2) still scores 20 / 0 / 0, so its upper bound is
  again 16.1 % (0 of 20): 8.06 USD per question in errors at the upper bound, against 15.05 for `gpt-oss-20b`
  alone (2 of 20, 30.1 %).

*AI use: the completion of this file after the cross-review — row 6 (18 / 0 / 2), the coverage of the two panels (40/60), sections 3, 5 and 7, and the alignment of E and A on pair B's values (50 and 5) — was done with Claude (AI) at the request of PERKINS Luca on 2026-12-11; pair C must confirm it.*
