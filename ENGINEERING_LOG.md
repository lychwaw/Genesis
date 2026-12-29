# Genesis engineering log

[Back to the project](README.md)

## 29 December 2026 · Session 1 · You vs Theo

### Playtest 01 · A close win

Liam played seed 42 through day 30. The final screen showed the following totals.

| Measure | Liam | Theo |
| --- | ---: | ---: |
| Bakery revenue | R1,510 | R1,485 |
| Missed meals across the village | 39 | 37 |
| Last day's price | R35 | R35 |
| Last day's sales | 3 of 3 | 3 of 3 |

Liam won by R25 under the revenue rule. His village also missed two more meals. The screenshot shows the last price only. Without the full sequence of choices we cannot replay his strategy or explain the difference in missed meals. Record the daily choices in the next playtest if we want to compare strategies.

### UX-01 · Pricing felt arbitrary · Change shipped

**Observation.** Liam reported guessing at prices because he could not see what buyers could afford or what rivals charged.

**Change.** The [original challenge](https://github.com/lychwaw/Genesis/commit/ae5588d) showed outcomes after each sale. The [morning market](https://github.com/lychwaw/Genesis/commit/e846252) now shows stock, shoppers, budgets, rival asking prices and repeat buyers before the player chooses. It runs the morning rules on copies so looking at the market cannot spend money or move the clock.

**Check.** On day 2 of seed 42, all five shoppers can pay R55. At that price the bakery sells zero loaves. The automated tests compare projected budgets, stock and rival prices against the actual market. The playtest below shows that displaying correct numbers still left a usability problem.

### UX-02 · The labels and explanations compete for attention · Open

**Observation.** After winning, Liam still needed help interpreting the headings. He found the surrounding text distracting. This is one player's feedback.

**Proposed change.** Show the current choice first. Replace "Bid range" with "Customer budgets". Display "5 can afford this" beside a price and show the cheapest competing offer. Move Theo's learning statistics into an optional details view. Separate yesterday's results from today's decision.

**Next check.** On a fresh run, observe whether a player can choose a price, explain which day it affects and tell why five potential buyers might produce zero sales without coaching.

### Setup-01 · Desktop launch failed · Resolved

**Symptom.** The first desktop launch raised a permission error when creating a data folder in the home directory.

**Fix and check.** The app now creates GenesisLab beside the launcher. The desktop launched successfully from a writable project folder. This fix predates the first commit. The current design still requires a writable folder.

### Contribution record

Liam identified the pricing and readability problems and supplied the playtest result. The AI coding assistant implemented the market preview, tests and this log. The proposed readability changes are pending.

## Adding another entry

Copy this block when a problem changes a decision, produces a surprising result or takes time to debug. Let Git record routine edits.

### ID · Short title · Open / Fixed / Verified

- **Observed** — Include the seed, day, steps, expected outcome and actual result.
- **Cause** — Record the evidence or mark it unknown.
- **Decision** — Explain the change, trade-off and who contributed. Link the commit if available.
- **Check** — Give the test or replay result and any remaining uncertainty.
