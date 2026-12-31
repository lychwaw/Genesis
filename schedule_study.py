"""Run python schedule_study.py to rebuild the paired daily evidence."""
import sqlite3
from contextlib import closing
from pathlib import Path

from demand import metrics, order_for
from lab import month
from village import LOAF_COST

BUDGET = 570
DB = Path(__file__).parent / "GenesisLab" / "schedule.sqlite"


def even(day):
    # Day one is setup. Difference successive cumulative whole-loaf targets.
    if day == 1:
        return 0
    n = BUDGET // LOAF_COST
    return (day - 1) * n // 29 - (day - 2) * n // 29


def simulate(seed, policy):
    calendar = iter(range(1, 31))
    def choose(visits, carried):
        if policy == "even":
            return even(next(calendar))
        return order_for(visits, carried, True)
    return month(seed, 3 + seed % 5, "R55", {}, budget=BUDGET, order_rule=choose)


def rebuild(db, seeds):
    with db:
        db.execute("BEGIN")
        db.execute("DROP VIEW IF EXISTS monthly")
        db.execute("DROP TABLE IF EXISTS daily")
        db.execute("""CREATE TABLE daily(
            seed INTEGER, duration INTEGER, policy TEXT CHECK(policy IN ('even','demand')),
            day INTEGER CHECK(day BETWEEN 1 AND 30), ordered INTEGER,
            baked INTEGER CHECK(baked BETWEEN 0 AND ordered), spend INTEGER,
            sold INTEGER, revenue INTEGER CHECK(revenue=sold*55),
            missed INTEGER, names TEXT, PRIMARY KEY(seed, policy, day))""")
        db.execute("""CREATE VIEW monthly AS SELECT seed, duration, policy,
            SUM(missed) misses, SUM(spend) spend, SUM(revenue) revenue
            FROM daily GROUP BY seed, duration, policy""")
        for seed in seeds:
            for policy in ("even", "demand"):
                days = simulate(seed, policy)
                db.executemany("INSERT INTO daily VALUES (?,?,?,?,?,?,?,?,?,?,?)", [
                    (seed, 3 + seed % 5, policy, d["day"], d["order"], d["extra"],
                     d["extra"] * LOAF_COST, d["sold"], d["revenue"], d["missed"], d["names"])
                    for d in days])
                total = db.execute("""SELECT misses, spend, revenue FROM monthly
                    WHERE seed=? AND policy=?""", (seed, policy)).fetchone()
                missed, _, cost, revenue = metrics(days)
                if len(days) != 30 or cost > BUDGET or total != (missed, cost, revenue):
                    raise ValueError((seed, policy, total))


def report(db):
    for row in db.execute("""SELECT policy, AVG(misses), AVG(spend), AVG(revenue)
                              FROM monthly GROUP BY policy"""):
        print("Rule, mean misses, spend, revenue", *row)
    pairs = db.execute("""SELECT e.seed, e.misses-d.misses, e.spend=d.spend
        FROM monthly e JOIN monthly d USING(seed, duration)
        WHERE e.policy='even' AND d.policy='demand' ORDER BY e.seed""").fetchall()
    for label, values in (("All", pairs), ("Equal spend", [p for p in pairs if p[2]])):
        delta = [p[1] for p in values]
        print(label, "demand wins/ties/losses, net misses avoided",
              sum(x>0 for x in delta), delta.count(0), sum(x<0 for x in delta), sum(delta))
    for pick in (min, max):
        seed = pick(pairs, key=lambda p:p[1])[0]
        print(seed, db.execute("SELECT * FROM monthly WHERE seed=?", (seed,)).fetchall())


if __name__ == "__main__":
    DB.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as db:
        rebuild(db, range(10000, 10100))
        report(db)
