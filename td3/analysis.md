# TD 3 — Analysis (pair C): tipping point, uncertainty, limits

Session 3, 11 December 2026. No network call: every figure is read from committed files.
Reproduce from the repository root:

```powershell
python td3/scripts/analysis_c.py      # output saved in td3/outputs/analysis_c.txt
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
| 2-of-3 TD 2 panel: 120b + Cohere + Qwen | real | 65 | N/A, known subtotal 0.0287885 on 45/65 attempts | N/A | 16 / 2 / 2 (wrong C10, C15) |
| 2-of-3 day panel: 120b + 20b + day model | real + replay | 61 | N/A, known subtotal 0.0117944 on 41/61 attempts | N/A | 19 / 1 / 0 (wrong C19) |
| Our routing rule (TD 2) | real | from pair A's table | from pair A's table | from pair A's table | TD 2 panel per family: 17 / 0 / 3 |

Only the two single Groq models are fully priced: Cohere, Dots and the day model have no paid route
of the exact same model (`data/day-prices.csv`), so every configuration that calls them is **N/A** with
its coverage, never 0.

New fact visible in the day panel: on **C19**, `gpt-oss-120b` and the day model both return **0**
(reference 1990), so the 2-of-3 day panel keeps a wrong value — the same "attractor value 0" seen on
C15 in TD 2.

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
- **Our use case:** *[to complete with pair B: use case, E = … USD, source]*. Any of the named use
  cases costs far more than a third of a cent per error (the statement's example is 200 USD for a
  figure shown to a customer), so the use case sits **above** the threshold: the price of the calls
  does not decide, the number of errors does.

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

*[to complete once pair B names the recommended configuration and E.]* Method: replace the
observed frequency of the recommended configuration by the upper bound of its interval and
recompute its error part per question:

```
upper_X = calls_X / 20 + upper_bound_X × E + (no_answer_X / 20) × A
```

Example with `gpt-oss-120b` alone: at 23.6 % instead of 5 %, its error part per question goes
from 0.05 × E to 0.236 × E, which is above the 0.10 × E observed for `gpt-oss-20b`. At the upper
bound the order of the two single models reverses: the choice between them is not robust, which is
why a use case with a customer or a payment needs a quorum or the deterministic check, not one
model alone.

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

*[to complete: with `gpt-oss-120b` withdrawn, the tipping point above loses one of its two
configurations; recompute it on the new table of pair A and re-read the interval of the new
recommendation.]*
