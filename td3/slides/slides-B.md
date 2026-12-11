# TD3 — three slides (Pair B)

## Slide 1 — The models compared

Final attempts on 20 questions (OK = equals reference; WRONG = executed wrong value; INVALID/REJECTED = no answer).

| Case | 20B | 120B | Cohere | Qwen | Dots | Ling |
|---|---|---|---|---|---|---|
| C01 | OK | OK | OK | OK | OK | OK |
| C02 | WRONG | OK | INVALID | OK | WRONG | OK |
| C03 | OK | OK | OK | OK | OK | OK |
| C04 | OK | OK | OK | OK | OK | OK |
| C05 | OK | OK | OK | OK | OK | OK |
| C06 | OK | OK | OK | OK | OK | OK |
| C07 | OK | OK | OK | OK | OK | OK |
| C08 | OK | OK | WRONG | OK | WRONG | OK |
| C09 | OK | OK | WRONG | OK | OK | OK |
| C10 | OK | OK | WRONG | WRONG | WRONG | OK |
| C11 | WRONG | OK | WRONG | OK | OK | OK |
| C12 | OK | OK | OK | REJECTED | OK | OK |
| C13 | OK | OK | OK | OK | OK | OK |
| C14 | OK | OK | OK | OK | OK | OK |
| C15 | OK | OK | WRONG | WRONG | WRONG | OK |
| C16 | OK | OK | OK | OK | OK | OK |
| C17 | OK | OK | WRONG | WRONG | INVALID | OK |
| C18 | OK | OK | OK | OK | OK | WRONG |
| C19 | OK | WRONG | OK | WRONG | OK | WRONG |
| C20 | OK | OK | OK | OK | OK | OK |

| Model | Input / output USD per million | Dated price source |
|---|---|---|
| 20B | 0.17 / 0.36 | Groq, 2026-12-02 |
| 120B | 0.33 / 0.71 | Groq, 2026-12-02 |
| Qwen | 0.80 / 4.00 | Groq, 2026-12-02 |
| Cohere | N/A | kit cost method, 2026-10-14 |
| Dots | N/A | kit cost method, 2026-10-14 |
| Ling | N/A | OpenRouter endpoints, 2026-12-02 |

Failure causes (inspect SQL in traces): 20B C02/C11 wrong birth-year windows; 120B C19 exact birthday only; Cohere C02 and Dots C17 syntax errors; Qwen C12 malformed SQL fence rejected. C08–C11 and C15–C19 wrong values mostly reflect incorrect age windows or birthday boundaries; Ling C18 requires the order to fall on the birthday, C19 restricts the birth date to an exact birthday. Six TD1 HTTP 429 retries are access failures, not reasoning errors. See `../data/day-prices.csv` for exact sources.

---

## Slide 2 — Quorum and wrong consensus

| Case | TD2 vote | Day vote |
|---|---:|---:|
| C01 | 792800 OK | 792800 OK |
| C02 | 590320 OK | 590320 OK |
| C03 | 936350 OK | 936350 OK |
| C04 | 2826250 OK | 2826250 OK |
| C05 | 38480 OK | 38480 OK |
| C06 | 0 OK | 0 OK |
| C07 | 13970 OK | 13970 OK |
| C08 | 605580 OK | 605580 OK |
| C09 | 487980 OK | 487980 OK |
| C10 | 119410 WRONG | 558980 OK |
| C11 | 446690 OK | 446690 OK |
| C12 | 1666490 OK | 1666490 OK |
| C13 | 107740 OK | 107740 OK |
| C14 | 0 OK | 0 OK |
| C15 | 0 WRONG | 168680 OK |
| C16 | 376740 OK | 376740 OK |
| C17 | ABSTAIN | 258180 OK |
| C18 | 62480 OK | 62480 OK |
| C19 | ABSTAIN | 0 WRONG |
| C20 | 1106090 OK | 1106090 OK |

- TD2 2-of-3: 16 correct, 2 wrong, 2 abstentions. Day 2-of-3: 19 correct, 1 wrong, 0 abstentions (each out of 20).
- C10: 119410 instead of 558980; three of the original five share the error. A deterministic age-window recomputation detects it.
- C15: wrong consensus becomes correct; C17: abstention becomes correct. C19: abstention becomes wrong consensus (0 instead of 1990); 120B and Ling agree incorrectly. A deterministic date-window check detects this too.

---

## Slide 3 — Recommended configuration

**Customer-facing amount used for refund/payout.** E = 50 USD/error; A = 5 USD/abstention (hypotheses). Customer routing: 18 right, 0 wrong, 2 abstentions of 20 (C15, C17). Quorums by family, deterministic C10 check; separate deterministic verification and approval before any payment.

| Configuration | API-equivalent USD/q | Error + abstention USD/q |
|---|---:|---:|
| 20B | 0.000205615 | 5.00 |
| 120B | 0.000384103 | 2.50 |
| Ling | N/A | 5.00 |
| TD2 quorum | N/A | 5.50 |
| Day quorum | N/A | 2.50 |
| Customer routing | N/A | 0.50 |

Routing total N/A; known subtotal 0.024939770 USD/20q, coverage 39/67. Fully priced 20B total 5.000205615 USD/q; 120B total 2.500384103 USD/q.

Tipping point: 20B vs 120B at E = 0.00356976 USD/error. Routing vs 120B: at E=50, routing is cheaper only if its full API cost is below 2.000384103 USD/q. Single models without a check are not admissible for this use case.

Wilson 95%: 0/20 wrong for routing -> 0–16.1%; upper-bound error cost about 8.06 USD/q. Limits: small correlated benchmark, stored references, replayed Ling, missing prices, no real-traffic or payment-validation cost measurement, no guaranteed correctness.

Evidence: `../decision.md`, `../outputs/decision_b.txt`, `../data/day-prices.csv`, TD1 traces and Pair C analysis (rerun with E=50, A=5).
