"""Compare slow and fast updates without changing the desktop duel."""
import csv
from math import floor
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter

from lab import fit, month
from theo_memory import asymmetric_loss


class Blend:
    def __init__(self, alpha):
        if not 0 <= alpha <= 1:
            raise ValueError("alpha must be between zero and one")
        self.alpha = alpha
        self.history_error = self.reactive_error = 0.0

    def predict(self, history, yesterday):
        # Equivalent to normalising each model's 1 / (1 + error) score.
        weight = (1 + self.reactive_error) / (2 + self.history_error + self.reactive_error)
        return floor(weight * history + (1 - weight) * yesterday + 0.5)

    def observe(self, history, yesterday, actual):
        def update(old, estimate):
            return old + self.alpha * (asymmetric_loss(actual, estimate) - old)
        self.history_error = update(self.history_error, history)
        self.reactive_error = update(self.reactive_error, yesterday)


def shadow(days, alpha):
    """Score all forecasts against one village without acting on them."""
    agent = Blend(alpha)
    losses = []
    for row in days[1:]:
        h, y, actual = row["predicted"], row["yesterday"], row["gap"]
        estimate = agent.predict(h, y)
        losses.append(asymmetric_loss(actual, estimate))
        agent.observe(h, y, actual)
    return mean(losses)


def changes(values):
    jumps = [abs(b-a) for a, b in zip(values, values[1:])]
    return sum(j > 0 for j in jumps), sum(jumps)


def compare(seed, length, model):
    baseline = month(seed, length, "R55", model)
    for policy, alpha in (("Yesterday", None), ("P75", None), ("Equal", 0),
                          ("Slow", 0.1), ("Medium", 0.3), ("Fast", 0.8)):
        if alpha is None:
            key = "predicted" if policy == "P75" else "yesterday"
            loss = mean(asymmetric_loss(r["gap"], r[key]) for r in baseline[1:])
            days = month(seed, length, "R55 + " + ("P75" if key == "predicted" else key), model)
        else:
            loss = shadow(baseline, alpha)
            days = month(seed, length, "R55", model, forecaster=Blend(alpha))
        count, movement = changes([d["order"] for d in days])
        yield dict(seed=seed, drought=length, policy=policy, loss=loss,
                   missed=sum(d["missed"] for d in days), urgent=sum(d["urgent"] for d in days),
                   changes=count, movement=movement, baked=sum(d["extra"] for d in days),
                   actual_movement=changes([d["extra"] for d in days])[1])


def run():
    start = perf_counter()
    model = fit()
    rows = []
    for seed in range(4000, 4100):
        length = Random(f"weather/{seed}").randint(3, 7)
        rows.extend(compare(seed, length, model))
    path = Path(__file__).resolve().parent / "GenesisLab" / "adaptation.csv"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for lengths in (range(3, 8), [5], [7]):
        sample = [r for r in rows if r["drought"] in lengths]
        print("Drought lengths", list(lengths), "villages per policy", len(sample)//6)
        print("Mean per policy:", *list(rows[0])[3:])
        for name in dict.fromkeys(r["policy"] for r in sample):
            group = [r for r in sample if r["policy"] == name]
            if group:
                print(name, *(round(mean(r[k] for r in group), 3) for k in list(rows[0])[3:]))
    print(path, round(perf_counter()-start, 2), "seconds")


if __name__ == "__main__":
    run()
