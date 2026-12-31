# Genesis, one decision at a time

Each section takes a few minutes. Read one, close the file and leave the next one for tomorrow. The examples come from the [matched market experiment](LAB.md). Its day numbers are simulation days.

1. [Why Theo got day 15 wrong](#1-why-theo-got-day-15-wrong)
2. [What a wrong prediction costs](#2-what-a-wrong-prediction-costs)
3. [What Theo can afford](#3-what-theo-can-afford)
4. [Why a higher price can lose money](#4-why-a-higher-price-can-lose-money)
5. [What makes a comparison fair](#5-what-makes-a-comparison-fair)
6. [When to do work early](#6-when-to-do-work-early)
7. [Does Theo change his mind too often?](#7-does-theo-change-his-mind-too-often)
8. [The morning the drought kept going](#8-the-morning-the-drought-kept-going)
9. [What a hundred droughts can teach Theo](#9-what-a-hundred-droughts-can-teach-theo)
10. [Same bread, different timing](#10-same-bread-different-timing)
11. [Who went hungry twice?](#11-who-went-hungry-twice)
12. [What a sold-out bakery misses](#12-what-a-sold-out-bakery-misses)
13. [Five days with nothing to learn](#13-five-days-with-nothing-to-learn)
14. [Same oven, same money](#14-same-oven-same-money)
15. [What if the drought is early?](#15-what-if-the-drought-is-early)

## 1. Why Theo got day 15 wrong

It's the evening of day 14. I have to decide how much extra bread the village might need tomorrow. Here are the last five shortages in one run.

| Day | 10 | 11 | 12 | 13 | 14 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Meals short | 2 | 3 | 7 | 9 | 9 |

My first instinct might be nine. That's what a simple rule called persistence predicts. Tomorrow looks like today.

Theo predicted zero. Here's the line in [lab.py](lab.py) that explains why.

```python
prediction = model.get(streak, last_gap)
```

The model is a dictionary. Its keys are the number of consecutive days the village has been short of food. Its values are forecasts. The fitted table for this experiment looks like this.

```python
{0: 0, 1: 6, 2: 9, 3: 10, 4: 8, 5: 0}
```

Look up key 5. Python finds a stored zero, so it returns zero. Only a missing key triggers the fallback. If the shortage continues to a sixth day, key 6 is missing and Theo uses the last gap instead.

Why store a zero? The training villages experienced five-day droughts. On all 91 occasions when Theo saw five consecutive shortages, the next gap was zero. He had plenty of examples of the same pattern and no experience of a longer one.

Now replay seed 2000 with the price fixed at R55 and extra production switched off. Both versions have exactly the history above.

| Day 15 | Predicted | Actual gap | Missed dinners |
| --- | ---: | ---: | ---: |
| Five-day drought | 0 | 0 | 0 |
| Seven-day drought | 0 | 6 | 6 |

The lesson is about information. Any deterministic rule given identical observations must make the same decision in both worlds. Giving Theo the hidden drought end date would let him look into the future. A fairer experiment asks what risk he should take before he knows which world he's in.

On day 16 of the longer drought, the fallback already works. It predicts six and the gap is seven. Adding a fallback for unseen streaks would duplicate existing behaviour. The difficult case is the familiar streak just before the surprise.

## 2. What a wrong prediction costs

I wanted underestimating a shortage to hurt more than overestimating it. The experiment tries three penalty points for each unit short and one for each unit over. Those weights are a judgement call.

```python
# From theo_memory.py, with notes
def asymmetric_loss(actual, predicted):
    if predicted < actual:
        return 3 * (actual - predicted)  # Too little
    return predicted - actual          # Too much, or exactly right
```

Suppose the gap tomorrow is either zero or six. Here is what each forecast would cost in those two worlds.

| Forecast | Gap of zero | Gap of six |
| ---: | ---: | ---: |
| 0 | 0 | 18 |
| 2 | 2 | 12 |
| 6 | 6 | 0 |

Let p be the chance that the gap is six in this simplified example. Predicting zero costs 18 points only when the shortage continues. Predicting six costs six points only when the market recovers.

$$
E[L(0)] = 18p, \qquad E[L(6)] = 6(1-p)
$$

The E means the average cost over many repetitions. Six becomes preferable when the cost of predicting six is smaller.

$$
6(1-p)<18p \quad\Rightarrow\quad 6<24p \quad\Rightarrow\quad p>0.25
$$

Even if recovery is more likely, it can be worth preparing for a shortage. At a 30% chance of continued shortage, the expected penalties are 5.4 for zero and 4.2 for six.

Where does 30% come from? I chose it to illustrate the decision. The simulation hasn't established that probability. Counting how many scenarios I chose to run would just tell me how I designed my experiment.

With many possible shortage sizes, the same idea leads to the 75th percentile. An extra unit saves three points when needed and costs one otherwise. Keep increasing the prediction while the chance of needing more exceeds one quarter. See [the full derivation](STUDY.md#error-costs).

## 3. What Theo can afford

A forecast describes a possible shortage. A production order spends cash. The function `production_decision` in [village.py](village.py) connects the two.

```python
affordable = max(0, cash - reserve) // cost_per_loaf
return min(affordable, max(0, forecast + buffer))
```

Start with R500. Rent takes R35, leaving R465. Keep R105 for later. At R15 per loaf, the remaining R360 can buy 24 loaves. If Theo expects six missing meals and adds two as a precaution, he orders eight. His cash before trading is R345.

The outer minimum stops him buying more than he can fund. The inner maximum stops a negative order. Integer division drops a fractional loaf. If he has only R119 after rent, spending R15 would break the reserve, so he orders zero.

One trap is counting bread twice. The training target already subtracts the village's existing stock. If Theo has two loaves, subtracting them again from a predicted gap of six changes the meaning of the forecast.

Another trap is calling the order a success because it matched the forecast. Customers still need to afford the bread. To measure the effect, compare actual missed dinners and closing cash after trade.

## 4. Why a higher price can lose money

Suppose one buyer can pay R55 and a rival offers bread at R55. Nobody has a loyalty advantage. At R55 Theo wins a fair tie half the time. At R45 he wins outright.

$$
55(0.5)=27.50 \qquad 45(1)=45
$$

The cheaper price earns more on average in this example. [Replay](lab.py) repeats this calculation for each buyer in yesterday's records, then adds the expected wins for each price.

```python
return max(PRICES, key=lambda p: (p * wins[p], -p))
```

Python tries each candidate price p. It compares estimated revenue first. If two revenues are equal, the larger negative price wins. Since -35 is larger than -45, the cheaper loaf wins the tie.

The weak point is yesterday's evidence. Customers may have different budgets today. A rival might sell out. Theo might have only two loaves despite predicting four sales. Replay is a quick ranking rule. The [playable duel](bakery.py) uses a different learner, UCB1, which balances past revenue against trying less familiar prices.

## 5. What makes a comparison fair

Imagine two identical villages. In one, a buyer gets no offers. In the other, she breaks a tie between two sellers. With one shared sequence of random numbers, the tie can consume a number intended for someone else's decision.

The experimental engine gives each event its own reproducible stream.

```python
# From DailyDraws in village.py
self.prefix = f"{seed}/{day}/"
return Random(self.prefix + "/".join((event, *names)))
```

Those two lines live in separate methods. Together they make a key such as `2000/15/tie/Ava/Theo`. The same event gets the same draw in another run, even when other buyers skip trades. A different policy can still change who has enough cash to participate.

For a clean pricing comparison, hold the baking rule fixed. Across 30 seven-day drought villages, changing R55 + P75 to Replay + P75 raised bakery revenue by R21,555 and increased missed dinners by 104. The village did worse in 26 pairs, better in two and tied in two.

Now look at seed 2019 under a five-day drought. Switching from R55 alone to Replay + P75 reduced total misses from 35 to 13. Zola missed one more dinner. This comparison changes two policies, so it shows a distributional trade-off without isolating which change caused it.

## 6. When to do work early

The game already anticipates a question. Before I choose a price, it shows how many buyers could afford it. [Duel.market](bakery.py) rehearses morning activity on copies of residents. The real turn still owns the actual payment and ledger entry.

Imagine precomputing an entire possible turn. Let h be the chance the result is still useful, B the value of avoiding the wait, C the cost of doing the work and V the cost of verifying it. Use one common unit for all three costs.

$$
\text{Expected benefit}=hB-C-V
$$

If B is 10 units, C is 6 and V is 1, usefulness must exceed 70% to make this worthwhile. A reused answer still has to be correct. If the seed, day, inventory, rules or prices changed, an old answer may be invalid even when the player's question sounds similar.

In the local profile the median morning preview took about 0.08 ms. The better reason to run alternative scenarios here is to learn what could go wrong. Speeding up that preview has little demonstrated value.

## 7. Does Theo change his mind too often?

I wanted Theo to reconsider a prediction when the evidence changed. I was worried one bad day would make him overreact. So we tested whether adjusting his trust daily was worth doing at all.

Theo hears two estimates every evening. One comes from the historical 75th percentile and the other repeats the last gap. Each gets its own running penalty. Lower is better.

$$
E_t=E_{t-1}+\alpha(L_t-E_{t-1})
$$

Read it as “move part of the way from the old score to today's penalty.” If the old score was 2 and today's penalty is 20, the difference is 18. With alpha 0.3 we move 30% of that distance. The new score is 7.4.

```python
# The update inside Blend.observe in adaptation.py
return old + self.alpha * (asymmetric_loss(actual, estimate) - old)
```

Both scores start at zero each month. For a score E, the model gives that forecaster a trust score of 1/(1+E). Adding one keeps the division safe even with a perfect record. Each forecaster's share is its trust score divided by the sum of both scores.

Suppose history predicts zero, yesterday suggests nine, and the real shortage is nine. History pays 27 penalty points and yesterday pays zero. Starting from zero with alpha 0.1, their running penalties become 2.7 and 0. If tomorrow's estimates are again zero and nine, history gets about 21% of the weight and the rounded order is seven. Even a small alpha can move the order sharply. This weighting rule is a heuristic, not a probability or a proof of optimality.

### How to measure a change of mind

Orders of 0, 2, 2, 0, 5 change three times. Total movement is 2 + 0 + 2 + 5 = 9 loaves. A big jump can be justified when the harvest fails. That is why the experiment also counts missed dinners.

Run `python adaptation.py`. It reads the same training design as [lab.py](lab.py), then uses 100 fresh seeds from 4000 to 4099. Each has a drought starting on day 10 lasting 3 to 7 days. The counts by duration were 15, 19, 13, 28 and 25. Each policy faces the same schedule at R55 per loaf.

First, score all forecasts on the same no-investment history for days 2 to 30. Then let each rule actually bake in its own village, using only past observations. Today's order comes before today's harvest. Only after the day is observed do the two error scores change.

| Rule | Penalty per day | Misses per month | Order changes per month | Movement per month |
| --- | ---: | ---: | ---: | ---: |
| Yesterday | 1.618 | 16.16 | 6.68 | 20.72 |
| History only | 1.424 | 13.21 | 7.10 | 30.50 |
| Equal shares | 1.328 | 12.86 | 6.63 | 24.22 |
| Alpha 0.1 | 1.383 | 13.63 | 6.77 | 25.26 |
| Alpha 0.3 | 1.390 | 13.62 | 6.83 | 25.55 |
| Alpha 0.8 | 1.358 | 13.37 | 6.73 | 25.34 |

The equal split never updates its weights. Its inputs still change every day. Compared with history alone, it moved less in 90 villages and tied in ten. Missed dinners were lower in 49, equal in 14 and higher in 37. On five-day droughts alone, history had fewer misses on average. The mix of weather matters.

Keep the equal split as a benchmark. Before adopting any policy, rerun on fresh seeds with equal numbers of each drought length. The three adaptive variants share one weighting formula, and this comparison cannot rule out other ways of learning.

[Experiment code](adaptation.py) | [Checks](test_adaptation.py) | Local output in `GenesisLab/adaptation.csv`

## 8. The morning the drought kept going

On day 14 in village 4000, the village was seven meals short. Theo's historical forecast had said eight. Pretty good. The next morning that same method said zero.

Why zero? Every drought in training lasted five days. After five consecutive shortage days, history suggested relief. This drought lasted six. The village was still seven meals short.

The fast learner had two clues. History said zero and yesterday said seven. Giving them equal weight predicts four after rounding. Theo trusted history more and predicted two. Each meal underestimated costs three points.

| Day 15 forecast | Prediction | Penalty |
|---|---:|---:|
| Equal weights | 4 | 3 × (7 − 4) = 9 |
| Fast learner | 2 | 3 × (7 − 2) = 15 |
| Fast learner skipping the latest update | 1 | 3 × (7 − 1) = 18 |

So the last update saved three points. Theo still lost to the equal split by six. Those are two different comparisons.

### How to check it

Run `python forecast_audit.py` from Genesis. Each forecast sees the same R55 village history. Save a copy of Theo just before he learns from today's outcome.

```python
prior = copy(agent)
agent.observe(h, y, actual)
```

Tomorrow, give both copies tomorrow's available clues. Only one copy learned from today's errors. This isolates one update at a time. We never tell either copy how long the drought will last.

Across seeds 4000–4099, positive numbers mean extra penalty compared with equal weights.

| Update speed | Day 15 | Other days combined | Total |
|---|---:|---:|---:|
| Slow | +161 | +1 | +162 |
| Medium | +197 | −17 | +180 |
| Fast | +139 | −51 | +88 |

For the fast learner, day 15 cost 156 extra points across the 53 longer droughts. It saved 17 across the 13 five-day droughts and broke even across the shorter ones.

I called a difference isolated when the two predictors tied on penalty for two days and then scored differently. Across 139 such cases, the fast update changed 55 next-day predictions and saved five points overall compared with skipping that update. This narrow check can hide individual bad calls.

These are forecast penalties. No extra bread was baked. To see whether training variety helps, keep the rule fixed and compare five-day training with mixed lengths on fresh, balanced villages. Check missed dinners and spending separately before changing the game.

## 9. What a hundred droughts can teach Theo

Imagine Theo has seen a hundred droughts. If every one lasted five days, how much practice has he had on a sixth dry morning? None.

Run `python diversity.py`. Both training sets use seeds 1000–1099. One always uses five days. The other cycles through three to seven days, averaging five. The line in `fit` that chooses the weather is

```python
length = lengths[(seed - 1000) % len(lengths)]
```

The remainder wraps the index back to zero every time we reach the end of the list. Only the simulator gets the duration. Theo counts consecutive shortage days, which can differ from dry days.

After five shortage days the historical estimate rose from zero meals to seven. That's the 75th percentile of recorded next-day shortages in that situation. It doesn't mean there's a 75% chance the drought will continue.

We replayed seeds 5000–5099, twenty per duration, at R55. Loss uses the same no-extra-baking histories for each forecast. Dinners and spending come from separate runs where Theo acts.

| Training | Rule | Loss per day | Missed meals per month | Extra baking per month |
|---|---|---:|---:|---:|
| Five days | Fast | 1.2324 | 12.82 | R562.95 |
| Mixed | Fast | 1.1052 | 11.64 | R587.40 |
| Five days | Equal | 1.2121 | 12.52 | R576.60 |
| Mixed | Equal | 1.1145 | 11.61 | R595.50 |

With fast updates, mixed training prevented 118 missed dinners in aggregate for R2,445 more in baking costs. That's R2,445 ÷ 118 ≈ R20.72 per missed dinner avoided. It measures additional production spending, before sales revenue.

The catch shows up when the drought really ends after five days. Fast Theo spent R54.75 more per village and misses rose from 12.35 to 12.40. In seven-day droughts he spent R18 more and misses fell from 14.85 to 11.65.

This test gave every duration equal weight and used the same range in training and evaluation. It leaves two questions open. Would the result hold if five-day droughts dominated? Could a simple rule get the same benefit with the same budget?

## 10. Same bread, different timing

In village 6084 both bakers spent R570. At R15 each, that bought 38 extra loaves. The mixed-training baker made three of those loaves on day 16 instead of day 18. Two fewer people missed dinner on day 16 and one fewer on day 17. Nobody missed dinner on day 18 in either village.

Village 6064 went the other way. Mixed training saved four dinners on day 15, lost four on day 16 and lost another on day 25. Stopping the experiment on day 15 would have told the wrong story.

Run `python budget_study.py`. Both fast learners use the same R55 price and seeds 6000–6099, with 20 villages per drought length. Each limit applies to extra baking over 30 days. The limit sits outside the predictor. Theo can still run out early.

```python
order = min(order, remaining // LOAF_COST)
# After the bakery checks its cash reserve and bakes
remaining -= v.extra_loaves * LOAF_COST
```

Integer division counts whole loaves. Charge for what actually came out of the oven. The totals below cover 100 villages per row.

| Monthly cap | Fixed spending | Mixed spending | Fixed misses | Mixed misses |
|---|---:|---:|---:|---:|
| R300 | R30,000 | R30,000 | 2,347 | 2,347 |
| R570 | R50,745 | R50,985 | 1,486 | 1,470 |
| R750 | R55,215 | R57,135 | 1,325 | 1,211 |

Equal limits allow unequal spending. Look at all 20 seven-day droughts at R570. Both bakers spent the full amount in every pair. Only the two villages above differed in monthly misses. Together they explain the entire difference of 467 versus 465. Timing can matter, but two villages are slim evidence for a general advantage.

## 11. Who went hungry twice?

Imagine two missed dinners. Ava misses both in one village. In another, Ava misses the first and Sam misses the second. Should those villages get the same score?

Run `python welfare.py`. Each person's burden starts at zero. Every evening we update it and add its square to the village total.

```python
burden = burden + 1 if missed else 0.5 * burden
penalty = burden ** 2
```

Ava missing twice costs 1 + 4 = 5 points. Splitting the misses costs 1 + 0.25 + 1 = 2.25. The quarter is Ava's remaining burden after dinner. This is a value judgement about recovery. Everyone still eats whole meals, and the score never changes the queue.

Each queue faced seeds 7000–7099 for 30 days, with a five-day drought starting on day 10 and Theo charging R55. Lower totals are better.

| Queue | Misses | No stock left | Bid too low despite cash | Squared burden |
|---|---:|---:|---:|---:|
| Hungriest first | 3,932 | 3,068 | 864 | 29,655.61 |
| Fewest options | 3,903 | 2,833 | 1,070 | 29,823.01 |
| Fewest with urgent override | 3,903 | 2,833 | 1,070 | 29,823.01 |

Fewest options saved 29 dinners but scored about 0.6% worse on squared burden. When eating erased all burden, hunger-first still scored better. When eating erased none, fewest options scored better. Compare queues within each recovery assumption. The ranking depends on our values and may change with different villages.

No unsuccessful buyer faced remaining offers they lacked the cash to meet. When nobody had stock, we cannot tell what price a seller would have accepted. A donation fund cannot buy missing bread.

Theo sold 2,354 loaves under fewest options. Another 3,624 buyer visits ended without food despite bids of at least R55, excluding Theo himself. This overlaps the missed dinners above. It measures potential demand at that price. Baking more would change later choices, so these are not guaranteed extra sales.

## 12. What a sold-out bakery misses

Theo sold three loaves. Did three people want bread, or did he only have three to sell? This is called censored demand. Once the shelf is empty, sales stop telling us how many people would have bought bread.

In [demand.py](demand.py), Theo can use yesterday's public market log. Say two other buyers left empty-handed with bids of at least R55. He targets five sales. With two loaves carried over, he keeps one for himself and orders four extra.

```python
target = sales + (unmet if include_unserved else 0)
return max(0, target - max(0, carried - 1))
```

Run `python demand.py`. Seeds 8000–8099 each face all three rules, with 20 villages per drought length from three to seven days. Each month has 30 days, R55 bread and a R570 cap on extra baking. These are monthly averages.

| Yesterday's signal | Missed dinners | Squared burden | Extra baking | Revenue |
|---|---:|---:|---:|---:|
| Sales | 27.70 | 167.86 | R388.20 | R2,017.95 |
| Sales plus unmet bids | 13.83 | 23.88 | R568.50 | R2,878.15 |
| Village shortage before extra baking | 18.19 | 32.95 | R470.25 | R2,648.25 |

Sales plus unmet bids reduced misses in every pair against sales alone. In village 8094, misses fell from 58 to 26 while spending rose from R150 to R570. The new rule almost exhausted the average budget. A useful next control is a simple schedule spending a similar amount without reading bids.

The first two rules differ only in counting unmet bids. The village shortage rule orders the previous gap directly. All three act before today's market. No guarantee exists that buyers return, and a real bakery may never see rival sellers' unsuccessful customers.

## 13. Five days with nothing to learn

Theo tries R55 and earns nothing. Did shoppers reject his price? If nobody saw bread for sale, that zero tells him nothing about pricing. He skips the update. If buyers saw the offer and passed, the zero counts.

Run `python price_memory.py`. Each learner gets its own village and sees only the outcome of its chosen price. Seeds 9000–9099 each run with and without drought on days 10–14. All three use the duel's five prices and exploration formula. The window keeps ten observed opportunities. Discounting multiplies both revenue totals and trial counts by 0.9 before adding the next observation. After ten updates, an old sale has about 35% of its original weight.

| Memory | No drought | Drought month | Days 15–19 alone | Missed dinners in drought month |
|---|---:|---:|---:|---:|
| All observations | R1,505.65 | R1,302.95 | R265.85 | 38.16 |
| Latest ten | R1,442.95 | R1,246.55 | R280.40 | 39.11 |
| Discounted | R1,486.20 | R1,279.35 | R273.90 | 38.27 |

Revenue is averaged across villages. Days 15–19 are included in the month. Local pricing and update time averaged about 9, 10 and 12 microseconds per day respectively, excluding the market simulation. Timings vary.

Every drought bakery had zero spare bread on days 10–14. Its learning clock stopped. The ordinary village kept trading, so the two prices could diverge without the drought learner changing its mind. The first price difference therefore cannot measure adaptation speed here.

The window earned R14.55 more during early recovery but R56.40 less over the month than full memory. It also trailed without drought. Keep the original learner for now. To study adaptation directly, change buyer budgets while keeping bread available and hide the change from Theo.

## 14. Same oven, same money

I wanted to know if Theo only helped because he spent more. Run `python schedule_study.py` to rebuild `GenesisLab/schedule.sqlite`. The even schedule spreads 38 extra loaves across days 2–30. Theo uses yesterday's sales and unsuccessful bids of at least R55, less spare inventory. Both have R570 and neither gets a weather forecast.

Across seeds 10000–10099, average misses fell from 28.32 to 13.34. Theo spent R568.20 on average versus R570. He had fewer misses in all 100 pairs, including all 95 with identical spending.

Try this on the seven-day drought in village 10014.

```sql
SELECT policy, day BETWEEN 10 AND 16 AS during_drought,
       SUM(baked) AS extra_loaves, SUM(missed) AS missed_meals
FROM daily WHERE seed = 10014
GROUP BY policy, during_drought;
```

Both baked 38 extra loaves. Theo baked 35 during the drought versus nine on schedule. He saved 26 dinners during the drought and lost one outside it. This compares timing rules. It doesn't isolate the value of bids alone. A stronger control would concentrate production around the usual drought dates without seeing bids.

## 15. What if the drought is early?

I worried that saving too much for tomorrow could make today worse. Run `python season.py`. One bakery schedules 38 extra loaves for days 10–16. Theo reacts to yesterday's sales and unmet bids. Both get R570 and neither sees the actual weather schedule. Each scenario reuses seeds 11000–11099. Droughts last three to seven days.

| Start | Scheduled misses | Reactive misses | Scheduled burden | Reactive burden |
|---|---:|---:|---:|---:|
| Day 5 | 32.84 | 11.37 | 188.72 | 16.27 |
| Day 10 | 14.23 | 13.66 | 22.76 | 23.78 |
| Day 15 | 24.17 | 13.08 | 133.33 | 22.61 |
| No drought | 4.45 | 3.14 | 6.00 | 4.21 |

These are monthly averages. Burden sums squared daily burdens with half retained after eating. On day 10 starts, the calendar lost on missed meals but won on burden. With early drought both spent R570 and the calendar lost on misses in every pair. This tests a rigid calendar, not every form of planning.

## My next entry

Keep it to four lines. One actual run is enough.

- I observed ___ on seed ___.
- I think it happened because ___.
- I would change ___ and keep ___ fixed.
- I would abandon that change if ___.

[Experiment instructions](LAB.md) | [System diagrams](SYSTEM_DESIGN.md) | [Full study](STUDY.md)
