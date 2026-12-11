# TD 3 — Step 2: outcomes and decision (Pair B)

11 December 2026 — Sub-group 3 (DIA 1). Pair B: SAAID Myriam, DE GENTILE Oceane (as listed in the original draft; confirm contributors).

## 1. Use case and assumptions

A revenue figure shown to a customer and used to calculate a refund or payout. A wrong amount may move money incorrectly and require correction, compensation and administrative rework. An abstention sends the question to an analyst before payment.

- E = 50 USD per wrong answer: hypothetical allowance for correction and rework.
- A = 5 USD per abstention: 10 minutes of analyst time at a hypothetical 30 USD/hour.

These are business assumptions, not measured losses or a currency conversion. All costs in the calculation are in USD. Revenue values in the traces remain euro cents.

## 2. Outcomes and API-equivalent costs

Run `python td3/scripts/decision_b.py` from the repository root. The script reads committed TD1 and day traces, final attempts, the TD1 reference CSV and dated prices, and imports the TD2 `vote_k_sur_n`. Missing values remain non-voting panel members. Retries count as calls, not extra votes. The day model is replayed, not a new consumption today.

The routing replay uses the Customer column of the TD2 rule and its actual family panels in `td2/C/scripts/atelier-routage-td2.py`: F1/F2 = 120B/Qwen/Dots; F3 = 120B/Cohere/Dots; F4 = all five; F2b (C10) = local reference only, no LLM call. This last branch uses the stored benchmark reference as a proxy for deterministic recomputation; it does not demonstrate a fresh SQL execution. Pair A must use the same interpretation of this branch and the same panels before merging tables.

| Configuration | Right | Wrong | No answer | Attempts / refusals | Priced / known | Known subtotal USD (20q) | API USD/q | Business USD/q | Total USD/q |
|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| 20B | 18 | 2 | 0 | 21/1 | 20/20 | 0.004112300 | 0.000205615 | 5.00 | 5.000205615 |
| 120B | 19 | 1 | 0 | 20/0 | 20/20 | 0.007682060 | 0.000384103 | 2.50 | 2.500384103 |
| Ling | 18 | 2 | 0 | 20/0 | 0/20 | 0.000000000 | N/A | 5.00 | N/A |
| TD2 quorum | 16 | 2 | 2 | 65/5 | 40/60 | 0.028788460 | N/A | 5.50 | N/A |
| Day quorum | 19 | 1 | 0 | 61/1 | 40/60 | 0.011794360 | N/A | 2.50 | N/A |
| Customer routing | 18 | 0 | 2 | 73/6 | 39/67 | 0.024939770 | N/A | 0.50 | N/A |

Each count is out of 20 questions. Coverage is priced attempts divided by attempts with known token usage. A known subtotal is not a full price. Refused HTTP 429 calls cost zero; missing dated prices remain N/A. No invoice or new spend is established by this replay; real spend and its evidence belong to Pair A's separate column.

## 3. Decision

Total USD/question = API-equivalent USD/question + (wrong/20) × E + (no answer/20) × A.

20B: 0.000205615 + 2/20 × 50 = 5.000205615 USD/q. 120B: 0.000384103 + 1/20 × 50 = 2.500384103 USD/q. Day quorum: 1/20 × 50 = 2.50 USD/q in business costs, total N/A. Customer routing: 0/20 × 50 + 2/20 × 5 = 0.50 USD/q in business costs, total N/A. Its known call subtotal is 0.024939770 USD over 20 questions (39/67 priced). We cannot claim a complete cost ranking while prices are missing.

**Recommendation:** retain Customer routing for the customer-facing figure, with its quorum checks and deterministic C10 reference check. Abstain on C15 and C17 and refer them to an analyst. Before actual payment, independently recompute and approve the amount using the stricter Payout policy of TD2; do not treat a customer-facing quorum as payment authorisation. The extra payment check is not included in the observed routing outcomes or call costs; its production cost has not been measured. A fallback must preserve the applicable check or defer.

C10: reference 558980; Cohere, Qwen and Dots agree on 119410. A larger panel does not eliminate correlated error. C19: 120B and Ling agree on 0 instead of 1990; the old quorum abstains. Agreement alone is not proof of correctness.

## 4. Sensitivity and limitations

For the fully priced single-model comparison, equal costs give E* = 20 × (0.000384103 − 0.000205615) = 0.00356976 USD/error. Above this, 120B alone has lower total cost than 20B alone, but neither is acceptable without a check for this use case. For routing versus 120B, let r be the unknown complete routing API cost/q: E* = 20 × (r − 0.000384103 + 0.50). At E=50, routing is cheaper if r < 2.000384103 USD/q. This is a conditional result, not a measured total.

Wilson 95% interval for routing's 0 wrong of 20 is 0–16.1%; its upper-bound error cost is about 8.06 USD/q, plus observed abstention cost 0.50 and unknown API cost. For 120B's 1 wrong of 20, the interval is 0.9–23.6%; upper-bound error cost about 11.81 USD/q. The observed preference is conditional, not a guarantee of superiority. Twenty correlated benchmark questions are not independent real traffic; references exist on this bench only; day traces are replayed; no general error rate, permanent ranking, guaranteed quorum bound or human-review cost follows.

## 5. Reproducibility and disclosure

Evidence: `outputs/decision_b.txt`, `scripts/decision_b.py`, `data/day-prices.csv`, TD1 traces and references, TD2 rule and vote. AI assistance (ChatGPT) was used to revise code, calculations and wording; script executed offline against the supplied repository snapshot. Group members must verify the assumptions, payment check, contributor names and agreement with Pair A/C before final submission. No human cross-review is claimed here.
