# Genesis

I beat Theo by R25. My village also missed two more dinners than his. I had been guessing at prices, and the final scoreboard couldn't tell me why I'd won. That playtest gave me a question I could investigate with code. When the village misses dinner, is the problem the price, the queue or the amount of bread?

Genesis is a Python simulation of ten residents trading food over 30 days. You can run a bakery against a learning agent, inspect individual trades, or replay hundreds of villages to compare policies.

[Study](STUDY.md) | [System design and UML](SYSTEM_DESIGN.md) · [Reproduce the experiments](EXPERIMENTS.md) · [Read my playtest notes](ENGINEERING_LOG.md)

## Try it in two minutes

Use Python 3.11+ with Tk and SQLite JSON support in a writable folder. The simulation runs offline using the standard library. Pillow is optional for regenerating the artwork.

```sh
python main.py
```

On Windows, double-click `Play.cmd` instead if you prefer.

1. Leave seed 42 selected and adaptive prices off. Press +1 day twice, then Inspect trades and First.
2. Follow Ava's R55 bid. Nia charges R45. Theo wants at least R65. [Trace the decision in Python and SQL](STUDY.md#one-sale).
3. Open You vs Theo. Try R55 on the first trading day. Five shoppers can pay it. How many actually buy from you?

The duel awards the win on bakery revenue. The second score counts missed dinners across the village. Both villages face drought on days 10–14. Restart repeats a seed. Closing the duel discards its temporary databases.

## What changed when Theo baked more?

In the command-line experiment, Theo estimated tomorrow's shortfall from earlier shortages and paid for extra bread. Each column totals missed dinners across 100 simulated months.

| Policy | Ordinary weather | Drought from day 10 | Drought from day 20 |
| --- | ---: | ---: | ---: |
| Usual production | 2,648 | 5,055 | 5,136 |
| Bake the 75th-percentile forecast | 2,648 | 4,132 | 3,900 |
| Add two more loaves every day if affordable | 2,648 | 4,127 | 3,923 |

With the late drought, matching the forecast reduced missed dinners by 24.1%. In ordinary weather the daily buffer cost R42,945 across the villages and prevented zero missed dinners. These results depend on the simulation rules, including immediate production at R15 per loaf.

## Inside the simulation

![Market day from resident choices to dinner](diagrams/market-day.svg)

[System sequence](SYSTEM_DESIGN.md#player-interaction) | [Class diagram](SYSTEM_DESIGN.md#class-responsibilities) | [Decisions and tests](SYSTEM_DESIGN.md#traceability) | [Editable diagrams](diagrams)

## Compare matched villages

Run `python lab.py` and open `GenesisLab/experiment/index.html`. Change the drought duration, compare two policies and select a seed to see who missed dinner. The report includes a daily CSV download. [Methods, results and failure cases](LAB.md)

### Replay two bakeries side by side

Run `python schedule_study.py` to rebuild the 100 paired simulations in `GenesisLab/schedule.sqlite`. Then run `python replay.py` and open `GenesisLab/Genesis-Replay.html` locally. The replay starts on day 12 of seed 10014. Compare who missed dinner, then jump to month end to check what each bakery actually spent.

The experiment compares an even baking schedule with a rule that reacts to yesterday's unmet demand. Both have R570 for extra bread. Neither sees tomorrow's weather. [How I compared the rules](READING.md#14-same-oven-same-money)

Run `python price_memory.py` separately to compare three ways Theo remembers earlier prices. [Why empty shelves interrupted learning](READING.md#13-five-days-with-nothing-to-learn)

## Run the research scripts

Run these from the repository root. The desktop game uses hunger-first trading and a separate price learner. The forecasting and production comparisons run in the terminal.

| Question | Command |
| --- | --- |
| Who wins or loses when sellers discount? | `python pricing.py --drought-day 10` |
| Does queue order matter? | `python allocation.py --drought-day 10` |
| Can yesterday predict today? | `python forecast.py --drought-day 10` |
| What did Theo learn from 100 months? | `python theo_memory.py --months 100` |
| What if underestimating costs three times as much? | `python theo_memory.py --loss` |
| Does acting on the forecast help? | `python production.py --drought-day 20` |
| Do the automated checks pass? | `python -m unittest -v` |

The first training run creates a local SQLite cache. Later runs reuse it. [Storage, scoring and limitations](STUDY.md#data) explain how to interpret the outputs.

## How I worked

I playtested the market, identified the tension between urgency and affordability, drafted the option counter and asymmetric penalty with assistance, and proposed the extra two loaves. I reran the queue and forecasting experiments locally. Codex wrote most of the implementation and tests, ran additional comparisons and helped document the results. [The engineering log](ENGINEERING_LOG.md) records the original usability issues and what remains open.
