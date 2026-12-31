"""Test a fixed seasonal schedule when the expected drought shifts or never comes."""
from statistics import mean

from demand import metrics, order_for
from lab import month
from schedule_study import BUDGET
from village import LOAF_COST


def seasonal(day):
    # Expect days 10-16 regardless of realised weather.
    if not 10 <= day <= 16:
        return 0
    loaves = BUDGET // LOAF_COST
    return (day-9)*loaves//7 - (day-10)*loaves//7


def compare(seed, start):
    length = 3 + seed % 5 if start else 0
    days = iter(range(1, 31))
    def scheduled(visits, carried):
        return seasonal(next(days))

    def reactive(visits, carried):
        return order_for(visits, carried, True)

    return [month(seed, length, "R55", {}, budget=BUDGET, order_rule=rule,
                  drought_day=start) for rule in (scheduled, reactive)]


def run():
    for start in (10, 5, 15, None):
        pairs = [compare(seed, start) for seed in range(11000, 11100)]
        print("Drought start", start, "mean misses, burden, cost, revenue")
        for name, runs in zip(("seasonal", "reactive"), zip(*pairs)):
            print(name, *(round(mean(col), 2) for col in zip(*map(metrics, runs))))
        delta = [sum(x["missed"]-y["missed"] for x,y in zip(a,b)) for a,b in pairs]
        print("Seasonal wins / ties / losses", sum(d<0 for d in delta),
              delta.count(0), sum(d>0 for d in delta))


if __name__ == "__main__":
    run()
