"""Compare matched runs with a SQL summary of sales, cash and missed dinners."""
import argparse
from village import Village

def experiment(seed, adaptive, *, drought_day=None):
    if drought_day is not None and drought_day not in range(1, 27):
        raise ValueError("Start the five-day drought between days 1 and 26.")
    v = Village(seed=seed, adaptive=adaptive)
    try:
        for day in range(1, 31):
            v.step("Drought" if day == drought_day else "")
        return v.db.execute("""
            SELECT s.name, s.cash, COUNT(l.payee) AS sold,
                   json_extract(s.detail,'$.missed') AS missed
            FROM snapshots s
            LEFT JOIN ledger l ON l.run=s.run AND l.payee=s.name AND l.reason='Meal'
            WHERE s.day=30 AND s.run=?
            GROUP BY s.run, s.name
            ORDER BY s.name
        """, (v.run,)).fetchall()
    finally:
        v.db.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--drought-day', type=int)
    args = parser.parse_args()
    if args.drought_day is not None and not 1 <= args.drought_day <= 26:
        parser.error('--drought-day must be between 1 and 26')
    fixed = experiment(args.seed, False, drought_day=args.drought_day)
    adaptive = experiment(args.seed, True, drought_day=args.drought_day)
    print(f'Seed {args.seed}, day 30      FIXED                 ADAPTIVE')
    print('Resident       cash  sold missed      cash  sold missed')
    for a,b in zip(fixed, adaptive):
        print(f'{a[0]:10} {a[1]:8} {a[2]:5} {a[3]:6}  {b[1]:8} {b[2]:5} {b[3]:6}')
