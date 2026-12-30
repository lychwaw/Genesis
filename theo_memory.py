"""Forecast village shortages from completed months, independently of bakery pricing."""
import argparse
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from math import ceil
from pathlib import Path
import sqlite3
from statistics import mean, median

from forecast import history


def examples(days):
    """Pair yesterday's shortage streak with the next observed shortage."""
    streak = 0
    for day in days:
        yield day.day, streak, day.shortage
        streak = streak + 1 if day.shortage else 0


def train(db, months):
    db.execute("""CREATE TABLE IF NOT EXISTS shortage_v1(
        seed INTEGER, day INTEGER, streak INTEGER, shortage INTEGER,
        PRIMARY KEY(seed, day))""")
    complete = {row[0] for row in db.execute(
        "SELECT seed FROM shortage_v1 GROUP BY seed HAVING COUNT(*)=30")}
    added = 0
    for seed in range(1000, 1000 + months):
        if seed in complete:
            continue
        rows = history(seed, drought_day=10)
        with db:
            db.executemany("INSERT OR REPLACE INTO shortage_v1 VALUES (?,?,?,?)",
                           ((seed, *row) for row in examples(rows)))
        added += 1
    return added


def asymmetric_loss(actual, predicted):
    if predicted < actual:
        return 3 * (actual - predicted)
    return predicted - actual


def forecasts(db, months):
    # Restrict reads too, so a smaller rerun cannot use extra cached months.
    groups = defaultdict(list)
    for streak, shortage in db.execute("""
        SELECT streak, shortage FROM shortage_v1
        WHERE seed >= 1000 AND seed < ? AND day > 1 ORDER BY streak, shortage
    """, (1000 + months,)):
        groups[streak].append(shortage)

    models = {name: {} for name in ("Mean", "Median", "P75", "P90")}
    for streak, values in groups.items():
        models["Mean"][streak] = mean(values)
        models["Median"][streak] = median(values)
        # Nearest rank selects an observed shortage, even for a single sample.
        for name, q in (("P75", 0.75), ("P90", 0.90)):
            models[name][streak] = values[ceil(q * len(values)) - 1]
    return models


def learn(db, months):
    return forecasts(db, months)["Mean"]


@dataclass
class Score:
    days: int = 0
    low_days: int = 0
    short: float = 0
    excess: float = 0
    penalty: float = 0

    def record(self, actual, predicted):
        self.days += 1
        self.low_days += predicted < actual
        self.short += max(actual - predicted, 0)
        self.excess += max(predicted - actual, 0)
        self.penalty += asymmetric_loss(actual, predicted)


def compare_loss(models, drought_day):
    scores = {name: Score() for name in models}
    for seed in range(100):
        days = history(seed, drought_day)
        for day, streak, actual in examples(days):
            if day > 1:
                for name, model in models.items():
                    scores[name].record(actual, model.get(streak, days[day-2].shortage))
    print(f"Seeds 0-99, days 2-30, drought starts day {drought_day}. Loss weights 3 under / 1 over.")
    print("Model    Low days   Low %    Short    Excess     MAE   Loss/day")
    for name, s in scores.items():
        print(f"{name:7} {s.low_days:8} {s.low_days/s.days:7.1%} {s.short:8.1f} {s.excess:9.1f}"
              f" {(s.short+s.excess)/s.days:7.3f} {s.penalty/s.days:10.3f}")


def evaluate(means, drought_day):
    errors = [0, 0, 0]
    count = 0
    for seed in range(100):
        days = history(seed, drought_day)
        for day, streak, actual in examples(days):
            if day == 1:
                continue
            recent = days[max(0, day-4):day-1]
            yesterday = recent[-1].shortage
            moving = sum(d.shortage for d in recent) / len(recent)
            for i, estimate in enumerate((yesterday, moving, means.get(streak, yesterday))):
                errors[i] += abs(actual - estimate)
            count += 1
    return [error / count for error in errors]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", type=int, default=100)
    parser.add_argument("--loss", action="store_true", help="Compare four forecasts with a 3:1 penalty")
    parser.add_argument("--drought-day", type=int, choices=range(1, 27), default=10)
    args = parser.parse_args()
    if args.months < 1:
        parser.error("Use at least one training month")
    path = Path(__file__).with_name("GenesisLab") / "theo.sqlite"
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        added = train(db, args.months)
        models = forecasts(db, args.months)
    print(f"Training months: {args.months} ({added} new, {args.months-added} reused)")
    if args.loss:
        compare_loss(models, args.drought_day)
        raise SystemExit
    means = models["Mean"]
    for streak, mean in sorted(means.items()):
        print(f"After {streak} shortage days: {mean:.2f} meals predicted short")
    print(f"Mean absolute error on seeds 0-99, drought starts day {args.drought_day}")
    for name, error in zip(("Yesterday", "Three-day mean", "Theo"), evaluate(means, args.drought_day)):
        print(f"{name}: {error:.3f}")
