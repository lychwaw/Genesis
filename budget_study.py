"""Pair fast learners on the same weather, price and monthly extra-baking limit."""
from adaptation import Blend
from diversity import LENGTHS
from lab import fit, month, totals
from village import LOAF_COST


def outcome(seed, length, model, limit):
    days = month(seed, length, "R55", model, forecaster=Blend(0.8), budget=limit)
    result = totals(days)
    return result["extra"] * LOAF_COST, result["missed"]


def run():
    fixed, mixed = fit(), fit(LENGTHS)
    for cap in (300, 570, 750):
        pairs = []
        for seed in range(6000, 6100):
            length = LENGTHS[seed % len(LENGTHS)]
            a, b = [outcome(seed, length, model, cap) for model in (fixed, mixed)]
            pairs.append((length, *a, *b))
        print("Cap", cap, "duration, pairs, fixed spend/misses, mixed spend/misses, equal spend pairs, misses saved there")
        for duration in (None, *LENGTHS):
            group = [r for r in pairs if duration in (None, r[0])]
            matched = [r for r in group if r[1] == r[3]]
            print(duration or "all", len(group), *(sum(col) for col in list(zip(*group))[1:]),
                  len(matched), sum(a-b for _, _, a, _, b in matched), flush=True)


if __name__ == "__main__":
    run()
