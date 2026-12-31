"""Audit forecasts on identical histories. No order is placed by this diagnostic."""
from collections import Counter
from copy import copy
from random import Random

from adaptation import Blend
from lab import fit, month
from theo_memory import asymmetric_loss as loss


def trace(days, alpha):
    agent = Blend(alpha)
    prior = copy(agent)
    gaps = []
    for row in days[1:]:
        h, y, actual = row["predicted"], row["yesterday"], row["gap"]
        equal = Blend(0).predict(h, y)
        adaptive = agent.predict(h, y)
        frozen = prior.predict(h, y)
        # A single new relative error after two days of equal expert losses.
        isolated = len(gaps) >= 3 and gaps[-3:-1] == [0, 0] and gaps[-1] != 0
        yield (row["day"], h, y, actual, equal, adaptive, frozen, isolated,
               loss(actual, adaptive) - loss(actual, equal),
               loss(actual, adaptive) - loss(actual, frozen))
        prior = copy(agent)
        agent.observe(h, y, actual)
        gaps.append(loss(actual, h) - loss(actual, y))


def audit():
    model = fit()
    sample = []
    for seed in range(4000, 4100):
        length = Random(f"weather/{seed}").randint(3, 7)
        sample.append((seed, length, month(seed, length, "R55", model)))
    for alpha in (0.1, 0.3, 0.8):
        counts, by_day = Counter(), Counter()
        weather, runs = Counter(), Counter()
        for seed, length, days in sample:
            for day, h, y, actual, equal, pred, frozen, isolated, delta, update in trace(days, alpha):
                counts["vs_equal"] += delta
                counts["vs_frozen"] += update
                counts["changed"] += pred != frozen
                counts["hurt"] += update > 0
                counts["helped"] += update < 0
                by_day[day] += delta
                if isolated:
                    counts["isolated"] += 1
                    counts["isolated_changed"] += pred != frozen
                    counts["isolated_vs_frozen"] += update
                    counts["isolated_vs_equal"] += delta
                if day == 15:
                    runs[length] += 1
                    weather[length] += delta
                if seed == 4000 and day in (14, 15):
                    print(f"Seed {seed}, day {day}: history {h}, yesterday {y}, "
                          f"actual {actual}, equal {equal}, adaptive {pred}, skip last {frozen}")
        print(f"Alpha {alpha} | total extra loss vs equal {counts['vs_equal']:+}")
        print("Day 15 by drought length (days, runs, extra loss)")
        for length in sorted(runs):
            print(length, runs[length], weather[length])
        print("Extra loss by day", {d:v for d,v in sorted(by_day.items()) if v})
        print(f"Last update helped {counts['helped']}, hurt {counts['hurt']}, "
              f"net loss change {counts['vs_frozen']:+}")
        print(f"After isolated differences ({counts['isolated']} cases), "
              f"changed {counts['isolated_changed']} forecasts, "
              f"net loss change {counts['isolated_vs_frozen']:+} to skipping last update")
        print()


if __name__ == "__main__":
    audit()
