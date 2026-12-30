"""Backtest next-day village stock shortages without changing production."""
import argparse
from typing import NamedTuple

from village import Village


class Day(NamedTuple):
    day: int
    buyers: int
    stock: int
    sold: int
    shortage: int
    forecast: int


def history(seed, drought_day=None):
    village = Village(seed, allocation="fewest")
    try:
        db = village.db
        db.execute("CREATE TEMP TABLE opening(day INTEGER PRIMARY KEY, stock INTEGER)")
        for day in range(1, 31):
            village.step("Drought" if day == drought_day else "")
            db.execute("INSERT INTO opening VALUES (?,?)", (day, village.opening_stock))

        # Keep days with no buyers. Each decision represents one requested meal.
        rows = db.execute("""
            WITH daily AS (
                SELECT o.day, o.stock, COUNT(d.buyer) AS buyers, COUNT(d.winner) AS sold
                FROM opening o LEFT JOIN decisions d ON d.day=o.day AND d.run=?
                GROUP BY o.day, o.stock
            ), gaps AS (
                SELECT *, MAX(0, buyers - stock) AS shortage FROM daily
            )
            SELECT day, buyers, stock, sold, shortage,
                   LAG(shortage, 1, 0) OVER (ORDER BY day)
            FROM gaps ORDER BY day
        """, (village.run,))
        return [Day(*row) for row in rows]
    finally:
        village.db.close()


def report(runs, drought_day):
    days = [day for seed in range(runs) for day in history(seed, drought_day)[1:]]
    gap = sum(d.shortage for d in days)
    misses = sum(d.buyers - d.sold for d in days)
    under = sum(max(0, d.shortage - d.forecast) for d in days)
    over = sum(max(0, d.forecast - d.shortage) for d in days)
    print(f"Fewest options, seeds 0 to {runs-1}, drought start {drought_day}, days 2-30")
    print(f"Missed meals {misses}, physical shortage {gap}, remaining misses {misses-gap}")
    print(f"Mean absolute error in meals per day: always zero {gap/len(days):.3f}, "
          f"yesterday's shortage {(under+over)/len(days):.3f}")
    print(f"Yesterday's forecast fell short by {under} meals and overshot by {over} in total.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--drought-day", type=int, choices=range(1, 27))
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    report(args.runs, args.drought_day)
