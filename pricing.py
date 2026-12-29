"""Compare two pricing rules across 30-day simulations, with CSV output."""
import argparse
import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean

from compare import experiment


@dataclass(frozen=True)
class Pair:
    seed: int
    drought_day: int | None
    fixed_missed: int
    adaptive_missed: int
    fixed_broke: int
    adaptive_broke: int
    residents_worse_fed: int


def compare_seed(seed, drought_day=None):
    """Keep a per-person check so aggregate improvements cannot hide losses."""
    def outcomes(adaptive):
        rows = experiment(seed, adaptive, drought_day=drought_day)
        return {name: (cash, missed) for name, cash, _, missed in rows}

    fixed = outcomes(False)
    adaptive = outcomes(True)
    if fixed.keys() != adaptive.keys():
        raise ValueError("Resident lists differ between runs.")
    return Pair(
        seed, drought_day,
        sum(missed for _, missed in fixed.values()),
        sum(missed for _, missed in adaptive.values()),
        sum(cash == 0 for cash, _ in fixed.values()),
        sum(cash == 0 for cash, _ in adaptive.values()),
        sum(adaptive[name][1] > fixed[name][1] for name in fixed),
    )


def report(pairs):
    deltas = [p.fixed_missed - p.adaptive_missed for p in pairs]
    print(f"{len(pairs)} paired seeds, 30 days each")
    print("Mean missed meals per village (fixed / adaptive): "
          f"{mean(p.fixed_missed for p in pairs):.2f} / "
          f"{mean(p.adaptive_missed for p in pairs):.2f}")
    print("Adaptive missed fewer / same / more: "
          f"{sum(d > 0 for d in deltas)} / {deltas.count(0)} / "
          f"{sum(d < 0 for d in deltas)}")
    print("Mean residents ending at R0 (fixed / adaptive): "
          f"{mean(p.fixed_broke for p in pairs):.2f} / "
          f"{mean(p.adaptive_broke for p in pairs):.2f}")
    exceptions = [p.seed for p, d in zip(pairs, deltas)
                  if d > 0 and p.residents_worse_fed]
    print(f"Village improved but someone missed more meals: {len(exceptions)} pairs")
    if exceptions:
        print(f"First such seed: {exceptions[0]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=100, help="number of seed pairs")
    parser.add_argument("--start", type=int, default=0, help="first seed")
    parser.add_argument("--drought-day", type=int, metavar="DAY")
    parser.add_argument("--csv", type=Path, help="new file for one row per seed")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    if args.drought_day is not None and not 1 <= args.drought_day <= 26:
        parser.error("--drought-day must be between 1 and 26")
    pairs = [compare_seed(seed, args.drought_day)
             for seed in range(args.start, args.start + args.runs)]
    report(pairs)
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=list(asdict(pairs[0])))
            writer.writeheader()
            writer.writerows(map(asdict, pairs))


if __name__ == "__main__":
    main()
