"""Forecast village shortages from completed months, independently of bakery pricing."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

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


def learn(db, months):
    # Restrict reads too, so a smaller rerun cannot use extra cached months.
    return dict(db.execute("""
        SELECT streak, AVG(shortage) FROM shortage_v1
        WHERE seed >= 1000 AND seed < ? AND day > 1 GROUP BY streak
    """, (1000 + months,)))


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
    parser.add_argument("--drought-day", type=int, choices=range(1, 27), default=10)
    args = parser.parse_args()
    if args.months < 1:
        parser.error("Use at least one training month")
    path = Path(__file__).with_name("GenesisLab") / "theo.sqlite"
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        added = train(db, args.months)
        means = learn(db, args.months)
    print(f"Training months: {args.months} ({added} new, {args.months-added} reused)")
    for streak, mean in sorted(means.items()):
        print(f"After {streak} shortage days: {mean:.2f} meals predicted short")
    print(f"Mean absolute error on seeds 0-99, drought starts day {args.drought_day}")
    for name, error in zip(("Yesterday", "Three-day mean", "Theo"), evaluate(means, args.drought_day)):
        print(f"{name}: {error:.3f}")
