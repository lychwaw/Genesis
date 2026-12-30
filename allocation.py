"""Compare buyer queues over matched 30-day runs with fixed pricing rules."""
import argparse
from time import perf_counter
from village import QUEUES, URGENT_HUNGER, Village


def trial(seed, allocation, drought_day):
    village = Village(seed, allocation=allocation)
    try:
        urgent_misses = 0
        urgent_days = 0
        start = perf_counter()
        for day in range(1, 31):
            urgent = [p for p in village.people if p.hunger >= URGENT_HUNGER]
            urgent_days += len(urgent)
            before = sum(p.missed for p in urgent)
            village.step("Drought" if day == drought_day else "")
            urgent_misses += sum(p.missed for p in urgent) - before
        seconds = perf_counter() - start
        revenue = village.db.execute(
            "SELECT COALESCE(SUM(amount),0) FROM ledger WHERE run=? AND payee='Theo' AND reason='Meal'",
            (village.run,)
        ).fetchone()[0]
        return sum(p.missed for p in village.people), urgent_misses, urgent_days, revenue, seconds
    finally:
        village.db.close()


def compare(runs, drought_day):
    results = {strategy: [] for strategy in QUEUES}
    for seed in range(runs):
        offset = seed % len(QUEUES)
        for strategy in QUEUES[offset:] + QUEUES[:offset]:
            results[strategy].append(trial(seed, strategy, drought_day))
    print(f"Seeds 0 to {runs-1}, drought starts {drought_day}, totals across all runs")
    print(f"Urgent = starting hunger >= {URGENT_HUNGER}. Days count each resident separately.")
    print("Queue    Misses   Urgent misses / days    Rate   Theo revenue   Step seconds")
    for strategy, rows in results.items():
        missed, urgent, days, revenue, seconds = map(sum, zip(*rows))
        rate = f"{urgent / days:.1%}" if days else "n/a"
        print(f"{strategy:8} {missed:6} {urgent:15} / {days:4} {rate:7} {revenue:14} {seconds:14.3f}")
    for strategy in QUEUES[1:]:
        delta = [b[0] - a[0] for a, b in zip(results["hunger"], results[strategy])]
        print(strategy, "vs hunger, fewer / equal / more misses:",
              sum(d < 0 for d in delta), delta.count(0), sum(d > 0 for d in delta))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--drought-day", type=int, choices=range(1, 27))
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    compare(args.runs, args.drought_day)
