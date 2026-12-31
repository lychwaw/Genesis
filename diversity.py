"""Matched training comparison. Drought duration is never a predictor input."""
from statistics import mean

from adaptation import Blend, shadow
from lab import fit, month, totals
from village import LOAF_COST

LENGTHS = (3, 4, 5, 6, 7)


def cases():
    for seed in range(5000, 5100):
        yield seed, LENGTHS[seed % len(LENGTHS)]


def run():
    rows = []
    for label, model in (("fixed", fit()), ("mixed", fit(LENGTHS))):
        print(label, model, flush=True)
        for seed, length in cases():
            history = month(seed, length, "R55", model)
            for rule, alpha in (("equal", 0), ("fast", 0.8)):
                result = totals(month(seed, length, "R55", model, forecaster=Blend(alpha)))
                rows.append((label, rule, length, shadow(history, alpha),
                             result["missed"], result["urgent"], result["extra"] * LOAF_COST))
    print("Training rule duration loss/day missed urgent spend/month")
    for rule in ("equal", "fast"):
        for duration in (None, *LENGTHS):
            groups = []
            for label in ("fixed", "mixed"):
                sample = [r[3:] for r in rows if r[:2] == (label, rule)
                          and duration in (None, r[2])]
                groups.append(sample)
                print(label, rule, duration or "all", *(round(mean(x), 4) for x in zip(*sample)))
            if duration is None:
                diff = [b[1] - a[1] for a, b in zip(*groups)]
                print("Mixed fewer/tied/more misses", sum(d < 0 for d in diff),
                      diff.count(0), sum(d > 0 for d in diff))


if __name__ == "__main__":
    run()
