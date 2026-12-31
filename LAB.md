# When does a bakery forecast stop working?

[Genesis](README.md) | [Python experiment](lab.py) | [Market engine](village.py) | [Tests](test_lab.py)

This experiment asks whether a rule that learns from five-day droughts still helps when scarcity lasts two days longer. A second comparison gives Theo a choice of prices and tracks who benefits. These are exploratory simulation results.

## Repeat the run

From a clean checkout with Python 3.11+ and SQLite JSON support, use the standard library only.

```sh
python -m unittest
python lab.py
```

Open `GenesisLab/experiment/index.html` locally. The report contains the measured results and needs no server. The adjacent `daily.csv` contains one row per policy, weather condition, seed and day. Keep the files together for the download link. Each invocation replaces the two generated files. Use `--runs 3` for a smaller evaluation. Training always uses 100 months and ignores the desktop database and the old training cache.

Try a five-day drought and seed 2019. Compare R55 with Replay + P75. Total missed dinners fall from 35 to 13, but Zola misses one more. Switch to all seeds and compare R55 + P75 with Replay + P75 to isolate the pricing rule. The first comparison changes production too.

## Controls

Each 30-day village has ten residents and the fewest-options queue. Extra production costs R15 per loaf after rent and protects R105 at purchase time. The fixed baseline posts R55 even in drought. Earlier [production experiments](EXPERIMENTS.md#should-theo-pay-for-extra-bread) used Theo's ordinary seller rules. Their totals answer a different question.

A single random stream can shift after a skipped purchase. In controlled mode, DailyDraws keys each draw by seed, day, event and resident, plus seller for tie breaks. Changing a buyer's options cannot shift another resident's random draw. Actions and outcomes can still diverge. The desktop defaults remain unchanged.

Training uses seeds 1000 through 1099 at R55 with no extra baking and a five-day drought from day 10. Evaluation uses seeds 2000 through 2029 under ordinary weather or a drought starting day 10 lasting five or seven days. Each policy sees the same scenarios. The staggered outcomes are paired by seed. These are separate simulated months. Thirty days of one village are dependent observations.

## The two decisions

1. Quantity. Before observing today's weather, look up the prior consecutive shortage count. A shortage is the positive part of residents minus meals before today's extra batch. Last night's leftovers count. Underprediction costs three per meal and overprediction costs one. Raising an integer forecast by one changes expected penalty by 4F(x) - 3, where F(x) is the historical fraction at or below x. The first nonnegative change occurs at the 75th percentile. The model uses the nearest rank for each streak and yesterday's gap for unseen streaks. [Derivation](STUDY.md#error-costs)
2. Price. Replay scores each of R35, R45, R55, R65 and R80 against yesterday's recorded bids. An unaffordable price gets zero. Subtract Theo's recorded loyalty bonus and compare with the best eligible rival score. A strict win gets one, a loss zero and a tie with k rivals gets 1/(k+1). Multiply the sum by price. Choose the largest result, breaking ties toward the cheaper price. If no candidate scores, use R55. The revenue objective is provisional.

Replay is a one-day heuristic. The score assumes yesterday's rival quotes remain available and ignores capacity. It sets loyalty to zero when Theo was absent from the offers. A different price could have changed stock, buyer order and later quotes. A score is therefore a demand estimate, not a reconstructed sale or guaranteed revenue. Access to all bids is a strong information assumption. The price learner in the playable duel only sees its own revenue.

## What failed

Weighted forecast error per day on the same R55 baseline. Each column uses 870 observations per weather condition, excluding setup days.

| Drought duration | Predict zero | Yesterday | P75 |
| --- | ---: | ---: | ---: |
| None | 0.045 | 0.060 | 0.114 |
| Five days | 3.500 | 1.490 | 0.840 |
| Seven days | 5.603 | 1.651 | 1.733 |

The fitted forecasts for streaks zero through five were 0, 6, 9, 10, 8 and 0. After five days of shortages the model expects recovery. It has no examples of a longer drought. The seventh-day scenario exposes the cost of relying on that pattern. Under ordinary weather, even predicting zero beats this trained forecast.

## Acting on the forecast

Each cell below counts missed dinners across 30 matched villages. The price-only and production-only comparisons reveal which change matters.

| Policy | No drought | Five days | Seven days |
| --- | ---: | ---: | ---: |
| R55 | 174 | 1174 | 1736 |
| Replay | 159 | 1147 | 1736 |
| R55 + yesterday | 172 | 513 | 488 |
| R55 + P75 | 171 | 332 | 500 |
| Replay + P75 | 146 | 351 | 604 |

With seven dry days and P75 production, Replay raised combined revenue from R106,480 to R128,035. Missed meals increased in 26 villages, decreased in two and tied in two. Revenue excludes costs. A village-wide improvement can also hide a personal loss. Without drought, 12 of the 17 villages that improved under Replay + P75 versus R55 + P75 had at least one resident who missed more meals.

The run took about 22 seconds on this Windows machine with Python 3.14.4, including training, 450 evaluation months and writing 13,500 daily rows. This is a local timing observation. The scenarios are artificial, the test set is small and the pricing rule has only one fixed-price comparator. The results cannot establish a universally best policy.

## Decisions still open

Liam proposed learning from experience, assigning more weight to shortages and testing safety stock. Codex implemented this experimental harness and proposed the replay heuristic. Its objective still needs a decision. Should a policy that raises revenue remain eligible if it increases missed dinners? Record the acceptance rule before the next evaluation, keep the existing baselines, and reserve new seeds for that comparison.
