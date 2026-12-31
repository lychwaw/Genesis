"""Compare two signals for next-day baking at one posted price."""
from statistics import mean

from lab import month
from village import LOAF_COST
from welfare import score


def order_for(decisions, carried, include_unserved):
    sales = sum(d["winner"] == "Theo" for d in decisions)
    # Someone who bought elsewhere already has dinner.
    unmet = sum(d["winner"] is None and d["buyer"] != "Theo" and d["bid"] >= 55
                for d in decisions)
    target = sales + (unmet if include_unserved else 0)
    return max(0, target - max(0, carried - 1))


def evaluate(seed, length, use_unmet):
    days = month(seed, length, "R55", {}, budget=570,
                 order_rule=lambda decisions, stock: order_for(decisions, stock, use_unmet))
    return metrics(days)


def metrics(days):
    history = [set(d["names"].split()) for d in days]
    return (sum(d["missed"] for d in days), score(history, .5)[1],
            sum(d["extra"] for d in days) * LOAF_COST, sum(d["revenue"] for d in days))


def run():
    pairs = []
    gaps = []
    for seed in range(8000, 8100):
        length = 3 + seed % 5
        gaps.append(metrics(month(seed, length, "R55 + yesterday", {}, budget=570)))
        pairs.append([evaluate(seed, length, flag) for flag in (False, True)])
    print("Mean monthly misses, squared burden, extra spend, revenue")
    for i, label in enumerate(("Sales", "Sales + unmet")):
        print(label, *(round(mean(col), 2) for col in zip(*(p[i] for p in pairs))))
    print("Yesterday gap", *(round(mean(col), 2) for col in zip(*gaps)))
    delta = [b[0] - a[0] for a, b in pairs]
    print("Fewer / equal / more misses", sum(d < 0 for d in delta), delta.count(0),
          sum(d > 0 for d in delta))
    for d in (min(delta), max(delta)):
        i = delta.index(d)
        print(8000+i, pairs[i])


if __name__ == "__main__":
    run()
