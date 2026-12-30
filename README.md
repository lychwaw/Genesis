# Project Genesis | Village lab

Extract the ZIP into a writable folder. Run python main.py from that folder or double-click Play.cmd on Windows. Use Python 3.11+ with Tk and SQLite. No API key, network or pip packages are needed. Only the optional art generator uses Pillow.

[Engineering log](ENGINEERING_LOG.md) · Playtests, fixes and open design questions

## You vs Theo

Open **You vs Theo** in the top bar. Pick a price for your first loaf. On seed 42, try R80 and read Ava's reply. Choose a new price each day or hold it until the end. Restart repeats the seed. To try a different seed, exit and use **New seed** in the main window.

Read the morning market before choosing. The five numbers show your surplus after reserving dinner, shoppers who need food, their spending limits, the average asking price across rival sellers and how many shoppers previously bought from you. Each price shows how many shoppers can pay it. They can still buy elsewhere. Dim prices are allowed, even when nobody can afford them. When a sale is impossible at every price, use Next day.

The cards above the chart describe the last completed day. Sold 2/5 means two of five available loaves sold. The morning panel projects the next day's wages, rent and harvest on copies of the residents. It stops before anyone buys.

Two independent villages start with identical conditions. Day 1 uses each resident's starting meal. From day 2 you set a take-it-or-leave-it price for one bakery. The other village's baker uses UCB1, a learning algorithm that tries each price and then favours both high average revenue and underexplored prices. It skips learning on days without an opportunity to sell. It never sees your prices or sales. The competing shops in each village use the original fixed rules.

Both villages experience a drought on days 10 through 14. A seed makes a strategy reproducible, though changing purchases can change later random draws. The market changes over time, so the learner has no guarantee of finding the best policy.

The lines show cumulative bakery revenue. Compare missed meals as well. The remarks are templates based on actual bids and sales, not language model responses. The challenge uses temporary SQLite databases, so exiting leaves your main run untouched and discards the challenge. It needs no API credentials.

## Can the village eat better while a farmer goes hungry?

Over 30 days, ten simulated residents grow, trade and eat food. Under fixed pricing, sellers keep their usual terms. With adaptive pricing, a seller with surplus stock increases tomorrow's discount by R10 after a day without sales and cuts it by R5 after selling. Discounts stay between R0 and R45. Both policies face the same drought rules.

Each row below compares 100 pairs of villages using seeds 0 through 99. The meal counts are mean total missed meals per village across all 30 days. The final column counts pairs where the village improved but at least one resident missed more meals.

| Conditions | Fixed | Adaptive | Village improved | Someone lost out |
| --- | ---: | ---: | ---: | ---: |
| Normal harvest | 29.33 | 0.00 | 100/100 | 0/100 |
| Drought on days 10 to 14 | 52.81 | 32.89 | 100/100 | 77/100 |

In the first drought pair, Kofi ended with R945 instead of R385, yet missed two dinners instead of one. Count both money and meals before deciding who benefited.

### Reproduce the comparison

Run from the project folder with Python 3.11 or later and SQLite JSON support. These figures were generated with Python 3.14. CSV export requires a new filename. Leave out the CSV option to print only the summary.

```sh
python pricing.py --runs 100 --csv normal.csv
python pricing.py --runs 100 --drought-day 10 --csv drought.csv
python compare.py --seed 0 --drought-day 10
python -m unittest -v
```

Each pair starts with the same seed. Different actions can change which random draws each resident receives. The results describe this particular model and seed range. They do not establish how real markets respond to drought. A next experiment could assign separate random streams to harvests, wages and buyer choices.

## First experiment

1. Leave seed 42 and adaptive prices off. Select Theo. Press Play and use 5x speed. Watch his wallet and memories. Sold is the number of sales today. Floor is the lowest offer a seller accepts.
2. Restart under the same seed. Tick Adaptive prices before pressing Play. Compare day 30. New seed changes the random draws. Each shock button also advances a day. Lottery pays the selected resident. Drought cuts production and raises prices for five days including today.
3. Run python compare.py for the full fixed and adaptive sales table. Run python -m unittest -v for accounting, reproducibility, rent, pricing and drought checks.

## How one day works

Read Resident.choose in village.py first. Then follow Village.step from work or rest to R35 rent, trading, dinner and price adjustment. Town wages and lottery winnings enter from outside. Rent leaves the village. A sale only transfers money. Hunger affects offers and priority. Repeated trades give a familiar seller a small preference. Surplus above four meals expires after dinner.

These are rule-based agents. Their names, jobs and behaviours are fictional. The map movement illustrates activity and does not determine trades. No residents die. The outcome measures missed meals. The town can pay unlimited wages, rent stops at zero and there is no debt. Matching seeds repeat a run with the same settings and inputs. Changing rules can change the number and order of random draws. One run cannot predict a real economy.

## Your first change

Before running compare.py, predict what happens to Theo if buyers without hunger offer R65 instead of R55. In village.py look for the offer calculation. Change only 55 in that line, run the comparison, then restore it. Why might he still lose a sale even when the bid meets his minimum? Follow the sorted quotes. Try writing a test for this case.

For a SQL challenge, open GenesisLab/village.sqlite next to main.py. Each restart records a new run. Find the two sellers who made no sales in the baseline using snapshots and a LEFT JOIN against ledger. Include sellers even if there is no matching payment. Compare your query with compare.py. That script uses temporary in-memory runs. The desktop log is saved locally and can be removed after closing the app.

## Inspect a sale

Using seed 42 with adaptive prices off, press +1 day twice, then Inspect trades and First. Day 1 has no buyers because everyone starts with a meal. Day 2 opens with Ava. Check her R55 limit against Theo's minimum. What would happen if he lowered his floor to R55 while keeping the same asking price?

Read the Price and Score columns separately. The buyer pays the lower of the bid and the asking price, provided the seller accepts. Each previous purchase from that seller reduces the ranking score by three points, up to twelve. Equal best scores trigger a seeded draw. Only sellers with surplus stock appear. Use the arrow keys to follow the remaining buyers. Close the inspector and press Play to resume.

The decisions table stores the day's available offers as JSON, including unsuccessful bids. This lets you compare what buyers could choose with the final payments recorded in ledger. Earlier runs made before this feature have no decisions saved.

## Who gets first choice of bread?

Run `python allocation.py --drought-day 10` to compare two queues with the same starting seeds (0 through 99), fixed pricing rules and a drought on days 10 through 14. Run `python allocation.py` for the same comparison without drought.

The game still uses hunger first. The experimental queue counts affordable sellers once at opening, then serves buyers with fewer options first. Hunger breaks ties. Each seller counts once regardless of stock quantity. The count can go stale as loaves sell.

Across the 100 drought runs, missed dinners fell from 5,281 to 5,055. Missed dinners among residents who began the day at hunger 75 or above rose from 262 to 286. The cutoff is a reporting choice on the 0 to 100 scale. These are counts of missed dinners, not distinct residents or the probability of going hungry. The two policies can change how often residents reach 75. The timer includes the full daily simulation and SQLite writes.

### Does moving urgent buyers to the front help?

I wanted to keep hunger in the decision after seeing the trade-off in the first two queues. The override serves buyers at 75 or higher in descending hunger order. Everyone else follows the fewest-options rule. The cutoff is experimental. Codex implemented the comparison and tests.

| Drought start | Queue | Missed dinners | Misses / resident-days starting at 75+ |
| --- | --- | ---: | ---: |
| Day 10 | Hunger | 5,281 | 262 / 1,075 |
| Day 10 | Fewest or override | 5,055 | 286 / 1,113 |
| Day 20 | Hunger | 5,406 | 391 / 1,379 |
| Day 20 | Fewest or override | 5,136 | 413 / 1,445 |

Run `python allocation.py --drought-day 20` for the later shock. Each resident contributes one day to the denominator each time they start a day at 75 or higher. Different queues can change who reaches that threshold.

Comparing the buyer order recorded in daily decisions, the override changed 4 of 3,000 market days for the early drought and none for the late drought. Under fewest options, 281 of 286 early-drought scenario misses at 75+ occurred on days when nobody opened with spare food. For the later scenario, 140 of 413 occurred on empty markets and the other 273 happened after stock ran out. Queue priority alone cannot create stock. These findings cover seeds 0 through 99 under the current rules.

## Could yesterday's shortage predict today's?

Run `python forecast.py --drought-day 10`, change 10 to 20, or omit the flag for no drought. The script uses the fewest-options queue and fixed pricing rules. The forecast never changes production.

A buyer needs one meal. Opening supply excludes each seller's own dinner. The physical shortage is the number of buyers beyond that supply, floored at zero. Missed dinners can exceed this minimum when trades fail. In seed 42 on day 10 of the early drought, seven buyers bid R85 to R90. Theo and Kofi had six spare meals between them but both required at least R100. All seven missed dinner even though only one meal was missing from supply.

SQLite joins daily stock to buyer decisions, keeping days with zero buyers. LAG uses the previous day's shortage as today's prediction. Days 2 through 30 across seeds 0 through 99 gave these mean absolute errors in meals per village per day.

| Drought start | Predict zero | Predict yesterday's shortage |
| --- | ---: | ---: |
| None | 0.000 | 0.000 |
| Day 10 | 0.997 | 0.718 |
| Day 20 | 1.084 | 0.632 |

A lower error tells us about prediction accuracy only. We still need a separate experiment to measure whether acting on the forecast improves access to food.

## Can Theo learn from previous shortages?

Run `python theo_memory.py` and then `python theo_memory.py --drought-day 20`. The first command caches 100 independent 30-day villages in GenesisLab/theo.sqlite. The second reuses those observations and moves the test drought. Use `--months 10` for a smaller training set. The cache assumes unchanged simulation rules. Use a new table version if the training setup changes.

Training uses seeds starting at 1000 and a day 10 drought. Each row records the seed, day, number of consecutive shortage days through yesterday and today's actual shortage. Theo averages the observed shortages for each prior streak. If a streak is unfamiliar he uses yesterday's shortage. He receives no drought countdown. This experiment assumes access to village-wide demand and stock.

Mean absolute error in meals on days 2 to 30 of seeds 0 through 99, with 100 training months:

| Test drought start | Yesterday | Up to three prior days | Theo |
| --- | ---: | ---: | ---: |
| Day 10 | 0.718 | 1.150 | 0.590 |
| Day 20 | 0.632 | 1.050 | 0.522 |

Both scenarios use five-day droughts. The seeds were held out from training but have been used in earlier project experiments. The result measures forecast accuracy only. The playable bakery still uses its original pricing algorithm.

### What if underestimating costs three times as much?

Run `python theo_memory.py --loss` and `python theo_memory.py --loss --drought-day 20`. Each forecast uses the same 100 training months and the same 2,900 evaluation days per scenario. P75 and P90 use nearest ranks within each shortage streak. All models fall back to yesterday's shortage for unseen streaks.

I wanted underestimates to carry more weight. I drafted the calculation with a 3-to-1 ratio suggested by Codex, which integrated it and ran the comparison. The ratio is a modelling assumption. Low days count forecasts below the observed shortage. Short and excess sum the errors in each direction, in meals. MAE adds those totals and divides by days. Weighted loss triples the short side before adding excess and dividing by days.

| Drought start | Mean loss/day | Median loss/day | P75 loss/day | P90 loss/day |
| --- | ---: | ---: | ---: | ---: |
| Day 10 | 1.193 | 1.073 | 0.885 | 0.901 |
| Day 20 | 1.167 | 1.233 | 0.642 | 0.649 |

P75 had the lowest weighted loss in both scenarios. P90 underestimated less often. These are forecast errors. Production and access to meals were unchanged.

## Should Theo pay for extra bread?

Run `python production.py --drought-day 10`, repeat with 20, or omit the flag for ordinary weather. This experiment uses the fewest-options queue and the P75 model trained on 100 months. The playable duel is unchanged.

Theo sets a target from prior days before seeing the harvest. He pays R15 per extra loaf after rent, keeping R105 aside for future expenses. Later rent or purchases can draw down that reserve. The order cannot go below zero. Existing stock already contributes to the village shortage calculation. Each day the model records the gap before the extra batch, including any leftovers from earlier days. The experiment assumes immediate production even during drought, with no capacity limit beyond cash. The usual storage limit of four meals still applies overnight.

Missed dinners across seeds 0 to 99:

| Extra production target | Ordinary weather | Day 10 drought | Day 20 drought |
| --- | ---: | ---: | ---: |
| No investment | 2648 | 5055 | 5136 |
| P75 minus 3 | 2648 | 4146 | 3901 |
| P75 | 2648 | 4132 | 3900 |
| P75 plus 2 daily | 2648 | 4127 | 3923 |
| P75 plus 3 daily | 2648 | 4127 | 3921 |
| P75 plus 2 only for a positive forecast | 2648 | 4130 | 3900 |

The daily two-loaf buffer came from my idea to bake eight when Theo expected a gap of six. Codex implemented the experiment and added a conditional version. In ordinary weather the daily buffer cost R42,945 across the 100 villages without reducing missed dinners. P75 alone cut misses in both drought scenarios. Subtracting three saved R18,090 and R18,255 respectively at the cost of 14 and 1 more missed dinners. These are simulated outcomes under assumed costs.
