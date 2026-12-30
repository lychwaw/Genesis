"""Run matched 30-day markets with optional forecast-driven extra baking."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
from typing import NamedTuple

from theo_memory import forecasts, train
from village import Village, LOAF_COST, URGENT_HUNGER


class Outcome(NamedTuple):
    missed: int
    urgent: int
    extra: int
    cash: int


def trial(seed, drought_day, model, buffer, conditional=False):
    village = Village(seed, allocation="fewest")
    try:
        theo = next(p for p in village.people if p.name == "Theo")
        streak = previous = extra = urgent = 0
        for day in range(1, 31):
            # Commit to a target before today's weather or harvest is observed.
            forecast = None if buffer is None else model.get(streak, previous)
            margin = 0 if conditional and not forecast else buffer
            at_risk = [p for p in village.people if p.hunger >= URGENT_HUNGER]
            before = sum(p.missed for p in at_risk)
            village.step("Drought" if day == drought_day else "",
                         forecast=forecast, buffer=margin)
            urgent += sum(p.missed for p in at_risk) - before
            extra += village.extra_loaves
            previous = village.base_gap
            streak = streak + 1 if previous else 0
        return Outcome(sum(p.missed for p in village.people), urgent, extra, theo.cash)
    finally:
        village.db.close()


def compare(model, drought_day, runs):
    print(f"Seeds 0-{runs-1}, drought starts {drought_day}, totals except mean closing cash")
    print("Policy        Misses  At 75+   Extra   Spend (R)   Theo cash (R)")
    for label, buffer, conditional in [
        ("Original", None, False), ("P75 -3", -3, False), ("P75", 0, False),
        ("P75 +2", 2, False), ("P75 +3", 3, False), ("+2 if gap", 2, True)
    ]:
        rows = [trial(seed, drought_day, model, buffer, conditional)
                for seed in range(runs)]
        missed, urgent, extra, cash = map(sum, zip(*rows))
        print(f"{label:12} {missed:7} {urgent:7} {extra:7} {extra*LOAF_COST:11} {cash/runs:15.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drought-day", type=int, choices=range(1, 27))
    parser.add_argument("--runs", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.runs <= 1000:
        parser.error("Use 1 to 1000 test seeds to keep training seeds separate.")
    path = Path(__file__).with_name("GenesisLab") / "theo.sqlite"
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        train(db, 100)
        model = forecasts(db, 100)["P75"]
    compare(model, args.drought_day, args.runs)
