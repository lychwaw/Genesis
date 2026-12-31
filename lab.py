"""Matched market experiments. Run python lab.py from the repository root."""
import argparse
import csv
import json
from collections import Counter
from contextlib import closing
from pathlib import Path
from statistics import mean
from time import perf_counter

from bakery import PRICES
from theo_memory import asymmetric_loss
from village import Village, URGENT_HUNGER, LOAF_COST

POLICIES = {
    "R55": (False, "none"),
    "R55 + yesterday": (False, "yesterday"),
    "R55 + P75": (False, "P75"),
    "Replay + P75": (True, "P75"),
    "Replay": (True, "none"),
}
LENGTHS = (0, 5, 7)


def replay(decisions):
    """Expected wins if yesterday's quoted alternatives stayed available."""
    wins = dict.fromkeys(PRICES, 0.0)
    for d in decisions:
        rivals = [o["score"] for o in d["offers"]
                  if o["name"] != "Theo" and o["score"] is not None]
        loyalty = next((o["bonus"] for o in d["offers"] if o["name"] == "Theo"), 0)
        best = min(rivals, default=float("inf"))
        for price in PRICES:
            if price > d["bid"]:
                continue
            score = price - loyalty
            if score < best:
                wins[price] += 1
            elif score == best:
                wins[price] += 1 / (1 + rivals.count(best))
    if not any(wins.values()):
        return 55
    return max(PRICES, key=lambda p: (p * wins[p], -p))


def month(seed, length, policy, model, *, forecaster=None, budget=None, order_rule=None, drought_day=10):
    if order_rule is not None and (policy != "R55" or forecaster is not None):
        raise ValueError("Use one order rule at fixed R55.")
    remaining = budget
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError("Budget must be nonnegative whole rand.")
    use_replay, production = POLICIES[policy]
    v = Village(seed, allocation="fewest")
    with closing(v.db):
        theo = next(p for p in v.people if p.name == "Theo")
        days, yesterday = [], []
        streak = last_gap = 0
        for day in range(1, 31):
            price = replay(yesterday) if use_replay else 55
            prediction = model.get(streak, last_gap)
            order = {"P75": prediction, "yesterday": last_gap, "none": None}[production]
            if forecaster is not None:
                order = forecaster.predict(prediction, last_gap)
            if order_rule is not None:
                order = order_rule(yesterday, theo.meals)
            if remaining is not None and order is not None:
                order = min(order, remaining // LOAF_COST)
            before = {p.name: (p.hunger, p.missed) for p in v.people}
            start = len(v.decisions)
            shock = "Drought" if length and day == drought_day else ""
            v.step(shock, bakery_price=price, forecast=order, controlled=True,
                   drought_length=length or 5)
            if remaining is not None:
                remaining -= v.extra_loaves * LOAF_COST
            if forecaster is not None and day > 1:
                forecaster.observe(prediction, last_gap, v.base_gap)
            yesterday = v.decisions[start:]
            missed = [p.name for p in v.people if p.missed > before[p.name][1]]
            days.append(dict(day=day, order=order, price=price, sold=theo.sales, cash=theo.cash,
                             revenue=theo.sales * price, extra=v.extra_loaves,
                             gap=v.base_gap, predicted=prediction, yesterday=last_gap,
                             missed=len(missed), names=" ".join(missed),
                             urgent=sum(before[name][0] >= URGENT_HUNGER for name in missed)))
            last_gap = v.base_gap
            streak = streak + 1 if last_gap else 0
        return days


def fit(lengths=(5,)):
    # Train only on fixed-price markets. The policy never sees the shock schedule.
    groups = {}
    for seed in range(1000, 1100):
        streak = 0
        length = lengths[(seed - 1000) % len(lengths)]
        for d in month(seed, length, "R55", {}):
            if d["day"] > 1:
                groups.setdefault(streak, []).append(d["gap"])
            streak = streak + 1 if d["gap"] else 0
    return {k: sorted(v)[(3 * len(v) - 1) // 4] for k, v in groups.items()}


def totals(days):
    return {k: sum(d[k] for d in days) for k in ("missed", "urgent", "revenue", "extra")}


def residents(days):
    return Counter(name for d in days for name in d["names"].split())


def run(runs, out):
    clock = perf_counter()
    model = fit()
    print("Training P75 by streak", model)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with (out / "daily.csv").open("w", newline="", encoding="utf8") as stream:
        writer = None
        for length in LENGTHS:
            errors = []
            for seed in range(2000, 2000 + runs):
                for policy in POLICIES:
                    days = month(seed, length, policy, model)
                    if policy == "R55":
                        baseline = residents(days)
                        errors.extend((d["gap"], 0, d["yesterday"], d["predicted"]) for d in days[1:])
                    people = residents(days)
                    worse = sum(people[n] > baseline[n] for n in people)
                    row = dict(length=length, seed=seed, policy=policy, **totals(days),
                               worse=worse, cash=days[-1]["cash"], people=dict(people))
                    rows.append(row)
                    if writer is None:
                        writer = csv.DictWriter(stream, fieldnames=["length", "seed", "policy", *days[0]])
                        writer.writeheader()
                    writer.writerows(dict(length=length, seed=seed, policy=policy, **d) for d in days)
            print("Drought days", length, "loss/day zero, yesterday, P75",
                  [round(mean(asymmetric_loss(row[0], row[i]) for row in errors), 3)
                   for i in (1, 2, 3)])
            for policy in POLICIES:
                sample = [r for r in rows if r["length"] == length and r["policy"] == policy]
                base = [r for r in rows if r["length"] == length and r["policy"] == "R55"]
                print(policy, totals(sample), "improved with losers",
                      sum(r["missed"] < b["missed"] and r["worse"] > 0 for r,b in zip(sample,base)))
    print(len(rows), "evaluation months, seconds including fit and CSV", round(perf_counter()-clock, 2))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    args = parser.parse_args()
    if not 1 <= args.runs <= 1000:
        parser.error("Use 1 to 1000 evaluation seeds")
    out = Path(__file__).resolve().parent / "GenesisLab" / "experiment"
    rows = run(args.runs, out)
    template = Path(__file__).with_name("lab.html")
    (out / "index.html").write_text(template.read_text(encoding="utf8").replace(
        "/*DATA*/", json.dumps(rows)), encoding="utf8")
    print(out / "index.html")
