# Who gets dinner? A study of allocation and forecasting in Genesis

[Project home](README.md) · [Experiment notebook](EXPERIMENTS.md) · [Development log](ENGINEERING_LOG.md)

**Abstract.** I used a 30-day simulated food market to investigate three reasons a buyer might go hungry. Someone else might take the last affordable loaf, the buyer might reject every price, or the village might run out of food. Giving priority to shoppers with fewer choices reduced total misses but increased misses at high hunger in two drought scenarios. A separate intervention let a baker buy extra production using a forecast learned from previous villages. Relative to the same queue without extra baking, missed dinners fell by 18.3% and 24.1% in the two drought scenarios. With ordinary harvests, even paying for extra production every day produced no aggregate improvement.

**Reading route** · [One sale](#one-sale) · [Queue design](#queue-design) · [Pricing](#pricing) · [Data](#data) · [Forecasting](#forecasting) · [Error costs](#error-costs) · [Production](#production) · [Evidence and limits](#evidence-and-limits)

## One sale

Start in [village.py](village.py). A `Resident` is a Python dataclass. Its fields describe one person's current state. A `Village` holds ten of these objects in a list. Calling `Village.step()` advances the same objects by one day. That matters because today's buyer can remember a good deal tomorrow.

```mermaid
flowchart TD
    UI["Desktop controls"] --> V["Village.step"]
    Duel["Duel.play"] --> V
    Scripts["Experiment scripts"] --> V
    V --> A["Work, harvest and rent"]
    A --> B["Optional extra baking"]
    B --> C["Queue buyers and compare offers"]
    C --> D["Transfer money and meals"]
    D --> E["Eat, update hunger and save"]
    C --> DB[("SQLite")]
    D --> DB
    E --> DB
```

[main.py](main.py) handles playback and the trade inspector. [bakery_view.py](bakery_view.py) draws the duel. The same engine settles trades when the experiments run without a window. Pixel positions have no influence on who gets bread.

### The R45 that went to Nia

Run the default village on seed 42 for two days. Ava is the first buyer on day 2. Her hunger is zero, yet she needs a meal. Hunger measures accumulated discomfort and inventory tells us whether someone needs to shop.

```python
return min(buyer.cash, 55 + buyer.hunger + (30 if dry else 0))
```

This is `Village.bid`. On an ordinary day Ava's limit is R55, even with far more cash in her wallet. A seller's **ask** is the preferred price. The **floor** is the lowest acceptable offer. A bid below the floor gets rejected. Otherwise the price is the smaller of ask and bid.

| Seller | Ask | Floor | Ava can pay | Result |
| --- | ---: | ---: | ---: | --- |
| Zola | R45 | R0 | R45 | Tied for best |
| Theo | R80 | R65 | — | Bid below floor |
| Kofi | R80 | R65 | — | Bid below floor |
| Pia | R60 | R45 | R55 | Eligible but dearer |
| Nia | R45 | R0 | R45 | Wins the seeded tie |

Previous purchases reduce the ranking score by three points each, capped at twelve. A R55 quote from a seller with four past purchases scores 43 and can beat a new seller charging R45. The buyer still pays R55. Ava has no purchase history here.

`Village.pay` moves R45 from Ava to Nia and writes a ledger row. The engine transfers one meal, increments the trust counter and records the exchange. Ava eats at day-end. A snapshot alone would show no food left in her pantry. The ledger explains how she ate.

### What persists overnight?

Everyone starts with R1,000, one meal and 85 energy. Work pays R80–130. Producers harvest 2–4 meals, falling to 0–1 during drought. Residents pay up to R35 rent without borrowing. Eating lowers hunger by 20, missing dinner raises it by 25. Hunger stays between 0 and 100. Each resident keeps up to four meals after dinner.

One useful accounting check is **closing cash = opening cash + receipts − payments**. A food sale cancels out across the village. Wages and lottery money enter from Town. Rent and extra baking costs leave the village. Total wallet balances can change even when every sale balances.

## Queue design

Suppose Ava can spend R80 and Sam can spend R55. Theo has one R45 loaf. A second seller has one R65 loaf. If hungrier Ava gets first choice, she takes the R45 loaf. Sam cannot buy the remaining loaf. If Sam goes first, both eat. This is a deliberately constructed test case in [test_allocation.py](test_allocation.py).

The alternative counts affordable sellers with spare stock at opening. Here's the ordering key inside `Village.step`.

```python
if self.allocation == "override" and p.hunger >= URGENT_HUNGER:
    return (0, 0, -p.hunger)
return (1, count_options(p, offered, self.dry), -p.hunger)
```

Python compares tuple entries from left to right. A leading zero moves urgent buyers ahead. In the ordinary group, one choice beats two. Negative hunger means the hungrier person comes first on a tie. A seeded shuffle before the stable sort settles exact ties. The default `hunger` queue skips the option count altogether.

**Where the shortcut fails.** A seller with ten spare loaves counts the same as one with a single loaf. Counts can go stale after the first purchase. A buyer with zero options can go first and still leave empty-handed. This greedy rule offers no guarantee of a globally best allocation.

**Cost.** With B buyers and S sellers, counting options takes O(S) per buyer and O(BS) for the queue. Sorting adds O(B log B). Trading itself scans all N residents for each buyer and evaluates remaining sellers. Worst-case daily work remains O(N²). Keeping every offer can also take O(N²) space per day. The 20-entry personal memory cap does not limit the decision log. To benchmark the queue itself, time it separately from database writes and vary the population.

### Why I kept the original queue

With drought starting on day 10, the fewest-options rule reduced missed dinners from 5,281 to 5,055. Among people starting a day at hunger 75 or higher, misses rose from 262 out of 1,075 resident-days to 286 out of 1,113. A resident at high hunger for three mornings contributes three observations. Queue choice can change who enters that group.

Giving the urgent group priority changed the order on only four of 3,000 market days and left aggregate misses unchanged. On 281 of those 286 missed dinners under fewest options, nobody opened with spare food. A better position in an empty market has little value. [Allocation results and commands](EXPERIMENTS.md#who-gets-first-choice-of-bread)

## Pricing

Three mechanisms can be easy to confuse.

| Mechanism | Information used | What changes |
| --- | --- | --- |
| Adaptive discounts in [pricing.py](pricing.py) | Did a seller with surplus sell anything? | Tomorrow's discount rises R10 after no sales or falls R5 after a sale, bounded by R0 and R45 |
| `PriceLearner` in [bakery.py](bakery.py) | The competing bakery's own revenue history | Today's posted price in the duel |
| [theo_memory.py](theo_memory.py) | Past village-wide shortages | An estimate used by the production experiment |

In the duel, `Duel.market` copies residents and rehearses the morning so the preview can show budgets without collecting rent twice. `Duel.play` advances two separate villages. Day 1 is setup, leaving 29 price decisions. The player's price replaces Theo's ask and floor in one village. The learner controls the other bakery.

### Why would Theo retry a poor price?

Theo tries R35, R45, R55, R65 and R80. After each has an observation, he chooses the price with the largest UCB1 score.

$$
U(p)=\frac{R_p}{480n_p}+\sqrt{\frac{2\ln T}{n_p}}
$$

Here $R_p$ is cumulative revenue earned at price $p$, $n_p$ counts its observed trials, and $T$ counts all observed trials. The code uses R480 as its scaling constant, six loaves at R80. The first term rewards earnings and the second rewards uncertainty. With equal average revenue, a price tried twice gets a larger bonus than a price tried eight times.

A day with no buyer opportunity contributes no observation. A genuine opportunity with no sale records zero revenue. The difference matters during drought. Revenue is the reward. Theo gets no direct penalty for missed dinners. Changing budgets, trust and inventory also mean each price's payoff can drift.

## Data

| Storage | Contents | Lifetime |
| --- | --- | --- |
| `GenesisLab/village.sqlite` | Desktop village runs, daily snapshots, payments and decision traces | Local file across restarts |
| SQLite `:memory:` | Each duel village and individual experimental simulation | Until its connection closes |
| `GenesisLab/theo.sqlite` | Training month, day, prior shortage streak and observed shortage | Local training cache |

A run has many snapshots keyed by run, day and resident. Each buyer's decision stores the winning seller or SQL `NULL` and a JSON list of offers. The ledger records the transfer separately. Keeping losing quotes lets us investigate why someone walked away.

Try this read-only query on a completed desktop run. It includes days with no buyers and keeps repeated runs separate.

```sql
WITH days AS (
    SELECT DISTINCT run, day FROM snapshots WHERE day > 0
)
SELECT days.run, days.day,
       COUNT(d.buyer) AS shoppers,
       COUNT(d.winner) AS purchases,
       COUNT(d.buyer) - COUNT(d.winner) AS unfilled
FROM days
LEFT JOIN decisions AS d
  ON d.run = days.run AND d.day = days.day
GROUP BY days.run, days.day
ORDER BY days.run, days.day
```

Why select distinct days? Each day has ten resident snapshots. Joining every snapshot directly to every buyer would multiply the count by ten. `COUNT(d.winner)` skips failed bids. `COUNT(*)` would count the placeholder row on an empty day. Old runs without decision logging cannot answer this question.

[compare.py](compare.py) uses a similar left join to retain residents with zero sales. [forecast.py](forecast.py) captures opening stock in a temporary table. It joins buyer decisions and applies `LAG(shortage, 1, 0)`, which reads the previous row in day order and supplies zero for the first row. Each temporary database contains a single simulation.

## Forecasting

On day 10 of seed 42, using the fewest-options queue, seven buyers bid R85–90. Theo and Kofi had six spare meals but each required R100. Nobody bought anything.

| Measurement | Calculation | Value |
| --- | --- | ---: |
| Physical shortage | max(0, buyers − spare meals) | 1 |
| Missed dinners | buyers − purchases | 7 |
| Unfilled demand beyond the physical shortage | 7 − 1 | 6 |

Across other markets the last quantity can reflect prices, order or both. Using missed dinners as the production target here would tell Theo to bake seven more loaves when six already went unsold.

### What does experience mean?

A streak counts consecutive days of positive physical shortage through yesterday. For a sequence of shortages `0, 4, 7, 0, 3`, the streaks available when forecasting those days are `0, 0, 1, 2, 0`. In `examples` the generator yields a training pair **before** updating the streak. Updating first would leak today's outcome into its own prediction.

The default dataset contains 100 separate simulated months with seeds 1000–1099 and a drought beginning on day 10. SQLite keys rows by seed and day. Training skips complete months and filters cached data to the requested range. Compare `--months 10` with `--months 100`. The smaller run reads only the first ten months even after caching 100.

For each streak length Theo collects the following day's shortages and estimates their mean, median or percentile. For an unseen streak he uses yesterday's shortage. A five-day streak predicted zero in this sample. Every training drought lasted five days. That outcome gives us no evidence that Theo can handle an unusually long drought.

## Error costs

Let $y$ be the actual shortage, $f$ the forecast and $N$ the number of scored days. Mean absolute error gives an equal cost to both directions.

$$
\mathrm{MAE}=\frac{1}{N}\sum_{i=1}^N |y_i-f_i|
$$

I wanted being short to hurt more than having leftovers. We tried a three-to-one ratio. The ratio is a design choice and the units are penalty points.

```python
def asymmetric_loss(actual, predicted):
    if predicted < actual:
        return 3 * (actual - predicted)
    return predicted - actual
```

At an actual gap of ten meals, predicting eight costs six points. Predicting twelve costs two. Neither value tells us how many people ate. That requires a separate intervention.

### Why the 75th percentile?

Imagine increasing a whole-meal prediction by one. On days when the shortage exceeds the old prediction, the extra meal saves three points. Otherwise it costs one. If $F(f)$ is the fraction of recorded shortages at or below $f$, the expected change in penalty is

$$
F(f)-3(1-F(f))=4F(f)-3.
$$

Increasing the prediction helps while this value is negative. The first value where $F(f)$ reaches 0.75 minimises the empirical penalty. For each streak the code sorts its observations and takes rank $\lceil 0.75n\rceil$, counting from one. Ties can give several equally good choices. Equal error costs would target the median.

### Rebuild one result by hand

Day 10 drought, 100 test seeds, 29 scored days per seed. The totals below count forecast errors in meal units across 2,900 days.

| Model | Days too low | Total short | Total excess | MAE | Penalty per day |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mean | 369 | 874.7 | 835.9 | 0.590 | 1.193 |
| Median | 285 | 864 | 519 | **0.477** | 1.073 |
| P75 | 187 | 423 | 1,297 | 0.593 | **0.885** |
| P90 | 158 | 377 | 1,483 | 0.641 | 0.901 |

For P75, $(3 \times 423 + 1297)/2900 = 0.885$ after rounding. P90 cuts the short side by another 46, saving 138 points. It adds 186 excess points, leaving a net cost of 48. The median wins on MAE and P75 wins on the chosen penalty. Which score we optimise changes the recommendation.

## Production

[production.py](production.py) turns the forecast into an order. Before the day starts, `trial` looks up the P75 forecast using prior streaks. After rent, `production_decision` checks the bakery's budget.

```python
affordable = max(0, cash - reserve) // cost_per_loaf
return min(affordable, max(0, forecast + buffer))
```

With R500 before rent, R465 remains after rent. Setting aside R105 leaves R360, enough for 24 extra loaves at R15. A predicted gap of six plus a buffer of two gives eight loaves. Theo pays R120 and keeps R345 before trading. The reserve limits today's order. Future expenses can still eat into it.

`base_gap` measures today's need immediately before the batch. Because every resident needs one meal, this is the positive part of population minus total meals. It matches buyers minus spare food after reserving dinners. Subtracting Theo's inventory from the forecast again would count his stock twice. The next streak reflects need before today's intervention, while leftovers from earlier batches still affect the village.

### What did the extra two loaves buy?

With the early drought, exact P75 cost R53,475 across 100 villages. The daily +2 policy cost R140,490 and reduced misses from 4,132 to 4,127. The incremental R87,015 bought a net improvement of five dinners in that comparison. When the drought began on day 20, +2 instead recorded 23 more misses. Baking early can change cash, later choices and inventory. These totals alone cannot isolate which mechanism caused the reversal.

If reducing expenditure matters, P75 minus three is worth comparing. It saved R18,255 in the late scenario while recording one additional missed dinner. [Full six-policy results](EXPERIMENTS.md#should-theo-pay-for-extra-bread)

## Evidence and limits

- **Comparison design.** Evaluation uses seeds 0–99. A fixed seed and identical inputs reproduce a trajectory. A policy change can consume random draws in a different order. A stronger design would give harvesting, wages and tie-breaking separate random streams.
- **Denominators.** Production totals cover 3,000 village-days per scenario per policy. Forecast scoring omits setup day. The 24.1% figure is $(5136-3900)/5136$ for day 20, relative to the same fewest-options queue without extra baking. It measures missed dinners across simulations, not unique people.
- **Scope.** These are descriptive results for a fictional ten-person economy. Repeated use of the evaluation seeds during development limits independent validation. Try fresh seeds and variable drought durations before generalising.
- **Assumptions.** Theo observes village-wide demand, can fund immediate production even on rest days, and faces no oven or ingredient limit beyond cash. Food above the four-meal overnight cap expires. Forecast error, discarded food and missed meals are separate quantities.
- **Reproducibility.** The cache assumes unchanged rules. Version the training table when changing the model. Desktop history and the training cache are local and excluded from Git. Recreate the training data by running the experiment.

### Code worth returning to

| If the result looks odd | Start here | What the check protects |
| --- | --- | --- |
| A wallet changes unexpectedly | [test_village.py](test_village.py) | Ledger reconciliation and rent bounds |
| Today's preview affects tomorrow | [test_bakery.py](test_bakery.py) | Preview isolation and independent villages |
| A village improves but a resident loses | [test_pricing.py](test_pricing.py) | Matching people by name across scenarios |
| Someone jumps the queue | [test_allocation.py](test_allocation.py) | Affordability and the 75-point boundary |
| A sale fails despite spare stock | [test_forecast.py](test_forecast.py) | Physical shortage versus failed trades |
| A short training run changes after a long one | [test_theo_memory.py](test_theo_memory.py) | Cache isolation, streak timing and loss arithmetic |
| Theo spends his rent money | [test_production.py](test_production.py) | Post-rent spending cap and stock accounting |

[Back to Genesis](README.md) · [Commands and complete comparisons](EXPERIMENTS.md)
