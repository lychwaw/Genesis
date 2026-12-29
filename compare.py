"""Compare matched runs with a SQL summary of sales, cash and missed dinners."""
from village import Village

def experiment(seed, adaptive):
    v = Village(seed=seed, adaptive=adaptive)
    try:
        for _ in range(30):
            v.step()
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
    print('Seed 42, day 30      FIXED                 ADAPTIVE')
    print('Resident       cash  sold missed      cash  sold missed')
    for a,b in zip(experiment(42,False),experiment(42,True)):
        print(f'{a[0]:10} {a[1]:8} {a[2]:5} {a[3]:6}  {b[1]:8} {b[2]:5} {b[3]:6}')
