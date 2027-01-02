"""Run python relief.py to compare three queues with the same baking rule."""
from contextlib import closing
from statistics import mean

from demand import order_for
from village import Village, LOAF_COST
from welfare import score


class Relief:
    def __init__(self, discount):
        self.discount = discount
        self.streak = {}

    def close_day(self, missed):
        self.streak = {name: self.streak.get(name, 0) + 1 for name in missed}

    def prioritise(self, buyers):
        # Keep the original queue order inside each group.
        buyers.sort(key=lambda b: self.streak.get(b.name, 0) < 2)

    def floor(self, name, posted):
        if self.streak.get(name, 0) < 2:
            return posted
        return max(LOAF_COST, posted - self.discount)


def trial(seed, discount):
    village = Village(seed, allocation="fewest")
    theo = next(p for p in village.people if p.name == "Theo")
    rule = Relief(discount)
    history, yesterday = [], []
    spent = revenue = repeated = peak = concessions = 0
    with closing(village.db):
        for day in range(1, 31):
            order = min(order_for(yesterday, theo.meals, True), (570 - spent) // LOAF_COST)
            start = len(village.decisions)
            village.step("Drought" if day == 10 else "", forecast=order,
                         bakery_price=55, controlled=True, drought_length=3 + seed % 5,
                         relief=rule if discount is not None else None)
            spent += village.extra_loaves * LOAF_COST
            yesterday = village.decisions[start:]
            missed = {d["buyer"] for d in yesterday if d["winner"] is None}
            repeated += len(missed.intersection(rule.streak))
            history.append(missed)
            rule.close_day(missed)
            # A discount from list price isn't necessarily lost revenue.
            daily = sum(55 - min(55, d["bid"]) for d in yesterday if d["winner"] == "Theo")
            revenue += 55 * theo.sales - daily
            concessions += daily
            peak = max(peak, daily)
    return sum(map(len, history)), repeated, score(history, .5)[1], revenue, spent, concessions, peak


if __name__ == "__main__":
    print("Monthly means except peak. Repeat counts missed dinners following a miss.")
    print("Rule | misses | repeat | burden | revenue | baking cost | discounts | max daily discount")
    for label, discount in [("Fewest", None), ("Priority", 0), ("Priority + R20", 20)]:
        rows = [trial(seed, discount) for seed in range(11000, 11100)]
        print(label, *(round(mean(c), 3) for c in list(zip(*rows))[:-1]), max(r[-1] for r in rows))
