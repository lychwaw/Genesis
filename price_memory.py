"""Compare memory on observed pricing opportunities. Run python price_memory.py."""
from collections import deque
from contextlib import closing
from statistics import mean, stdev, median
from time import perf_counter_ns

from bakery import PriceLearner, PRICES
from village import Village


class Window(PriceLearner):
    def __init__(self, size=10):
        super().__init__()
        self.recent = deque(maxlen=size)

    def observe(self, price, revenue):
        if len(self.recent) == self.recent.maxlen:
            old, amount = self.recent.popleft()
            self.counts[old] -= 1
            self.totals[old] -= amount
        self.recent.append((price, revenue))
        super().observe(price, revenue)


class Discount(PriceLearner):
    def observe(self, price, revenue):
        # After ten subsequent offers an observation has weight 0.9**10.
        for p in PRICES:
            self.counts[p] *= .9
            self.totals[p] *= .9
        super().observe(price, revenue)


def trial(seed, learner, drought):
    village = Village(seed)
    prices, receipts, opportunities = [], [], []
    elapsed = spare = 0
    with closing(village.db):
        for day in range(1, 31):
            start = perf_counter_ns()
            price, _ = learner.choose()
            elapsed += perf_counter_ns() - start
            offset = len(village.decisions)
            village.step("Drought" if drought and day == 10 else "",
                         bakery_price=price, controlled=True, drought_length=5)
            if 10 <= day <= 14:
                spare += village.bakery_stock
            today = village.decisions[offset:]
            revenue = price * sum(d["winner"] == "Theo" for d in today)
            offered = any(o["name"] == "Theo" for d in today for o in d["offers"])
            if offered:
                start = perf_counter_ns()
                learner.observe(price, revenue)
                elapsed += perf_counter_ns() - start
            opportunities.append(offered)
            prices.append(price)
            receipts.append(revenue)
        return dict(prices=prices, spare=spare, revenue=sum(receipts), dry=sum(receipts[9:14]),
                    recovery=sum(receipts[14:19]), offers=sum(opportunities[9:14]),
                    misses=sum(p.missed for p in village.people), us=elapsed / 30000)


def paired(rows, base, key):
    differences = [r[key] - b[key] for r, b in zip(rows, base)]
    center = mean(differences)
    radius = 1.96 * stdev(differences) / len(rows)**.5
    print(key, "paired change, approximate 95% interval",
          *(round(x, 2) for x in (center, center-radius, center+radius)))


def run():
    rules = [PriceLearner, Window, Discount]
    groups = {r: [] for r in rules}
    for seed in range(9000, 9100):
        shift = seed % len(rules)
        for rule in rules[shift:] + rules[:shift]:
            normal = trial(seed, rule(), False)
            row = trial(seed, rule(), True)
            assert row["prices"][:10] == normal["prices"][:10]
            row["normal"] = normal["revenue"]
            row["lag"] = next((i-9 for i in range(10, 30)
                               if row["prices"][i] != normal["prices"][i]), None)
            groups[rule].append(row)
    for rule, rows in groups.items():
        lags = [r["lag"] for r in rows if r["lag"] is not None]
        print(rule.__name__, {k: round(mean(r[k] for r in rows), 3) for k in
             ("normal", "revenue", "dry", "recovery", "offers", "spare", "misses", "us")})
        print("Diverged by day 14, by day 30, median lag among divergent pairs",
              sum(x <= 4 for x in lags), len(lags), median(lags) if lags else None)
        if rule != PriceLearner:
            for metric in ("revenue", "recovery", "misses"):
                paired(rows, groups[PriceLearner], metric)


if __name__ == "__main__":
    run()
