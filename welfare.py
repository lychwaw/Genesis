"""Observe existing queues without changing trades. Run python welfare.py."""
from collections import Counter
from contextlib import closing
from village import QUEUES, Village


def reason(decision, cash):
    """A failed buyer makes no payment, so closing cash equals cash at bidding."""
    if decision["winner"] is not None:
        return "bought"
    if not decision["offers"]:
        return "no_stock"
    minimum = min(o["floor"] for o in decision["offers"])
    return "cash_short" if cash < minimum else "bid_limit"


def score(history, retention):
    """Sum daily burdens, squared burdens and daily worst individual burdens."""
    if not 0 <= retention <= 1:
        raise ValueError("Retention must be between zero and one")
    burden = Counter()
    linear = quadratic = worst = 0
    for missed in history:
        for name in set(burden).union(missed):
            burden[name] = burden[name] + 1 if name in missed else retention * burden[name]
        linear += sum(burden.values())
        quadratic += sum(x*x for x in burden.values())
        worst += max(burden.values(), default=0)
    return linear, quadratic, worst


def trial(seed, queue):
    v = Village(seed, allocation=queue)
    counts, history = Counter(), []
    with closing(v.db):
        for day in range(1, 31):
            start = len(v.decisions)
            before = {p.name: p.missed for p in v.people}
            v.step("Drought" if day == 10 else "", bakery_price=55, controlled=True)
            cash = {p.name: p.cash for p in v.people}
            missed = set()
            for d in v.decisions[start:]:
                cause = reason(d, cash[d["buyer"]])
                counts[cause] += 1
                if cause != "bought":
                    missed.add(d["buyer"])
                    if d["buyer"] != "Theo" and d["bid"] >= 55:
                        counts["unserved_at_55"] += 1
                elif d["winner"] == "Theo":
                    counts["theo_sales"] += 1
            if missed != {p.name for p in v.people if p.missed > before[p.name]}:
                raise AssertionError((seed, queue, day))
            history.append(missed)
    counts["misses"] = sum(map(len, history))
    return counts, history


def run():
    for queue in QUEUES:
        totals = Counter()
        for seed in range(7000, 7100):
            counts, history = trial(seed, queue)
            totals.update(counts)
            for r in (0, 0.5, 1):
                for metric, value in zip(("linear", "quadratic", "worst"), score(history, r)):
                    totals[f"{metric}_{r}"] += value
        print(queue, {k: round(v, 2) for k, v in totals.items()})


if __name__ == "__main__":
    run()
