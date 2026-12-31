"""Export the paired study as one offline replay."""
import base64
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from schedule_study import DB, BUDGET
from village import ROSTER, LOAF_COST

ROOT = Path(__file__).resolve().parent


def collect(db):
    names = [name for name, *_ in ROSTER]
    runs = {}
    for seed, length, policy, day, baked, spend, revenue, misses, raw in db.execute(
        """SELECT seed,duration,policy,day,baked,spend,revenue,missed,names
           FROM daily ORDER BY seed,policy,day"""
    ):
        pair = runs.setdefault(seed, dict(length=length, even=[], demand=[]))
        people = raw.split()
        if (length != pair["length"] or day != len(pair[policy])+1
                or len(set(people)) != misses or len(people) != misses
                or not set(people).issubset(names) or spend != baked * LOAF_COST):
            raise ValueError(f"Inconsistent record at {seed}/{policy}/{day}")
        pair[policy].append(dict(baked=baked, spent=spend, earned=revenue, people=people))
    for pair in runs.values():
        for policy in ("even", "demand"):
            rows = pair[policy]
            if len(rows) != 30 or sum(r["spent"] for r in rows) > BUDGET:
                raise ValueError("Incomplete or over-budget month")
    if not runs:
        raise ValueError("Empty study")
    return dict(runs=runs, names=names, budget=BUDGET)


def export():
    if not DB.exists():
        raise SystemExit("Run python schedule_study.py first.")
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)) as db:
        data = collect(db)
    template = (ROOT/"replay.html").read_text(encoding="utf8")
    art = base64.b64encode((ROOT/"village.png").read_bytes()).decode()
    target = DB.with_name("Genesis-Replay.html")
    target.write_text(template.replace("/*DATA*/", json.dumps(data)).replace("ART64", art),
                      encoding="utf8")
    return target


if __name__ == "__main__":
    print(export())
