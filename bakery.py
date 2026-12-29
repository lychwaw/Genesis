"""Two independent villages. One player, one online price learner."""
from dataclasses import dataclass
from math import log, sqrt

from village import Village

PRICES = (35, 45, 55, 65, 80)


class PriceLearner:
    """UCB1 over posted prices. Observe only the bakery's own daily revenue."""

    def __init__(self):
        self.counts = dict.fromkeys(PRICES, 0)
        self.totals = dict.fromkeys(PRICES, 0)

    def choose(self):
        for price in PRICES:
            if not self.counts[price]:
                return price, "Trying each price once"
        days = sum(self.counts.values())

        def score(price):
            n = self.counts[price]
            # At most seven meals arrive at market, one reserved for dinner.
            average = self.totals[price] / (n * 6 * max(PRICES))
            return average + sqrt(2 * log(days) / n)

        choice = max(PRICES, key=score)
        average = self.totals[choice] / self.counts[choice]
        return choice, f"R{average:.0f} average daily revenue over {self.counts[choice]} prior trials at R{choice}"

    def observe(self, price, revenue):
        self.counts[price] += 1
        self.totals[price] += revenue


@dataclass(frozen=True)
class Receipt:
    price: int
    sold: int
    revenue: int
    missed: int
    exchange: tuple[str, str]
    had_stock_at_market: bool


def sell(village, price, shock):
    """Report the first sale, or explain why a buyer walked away."""
    start = len(village.decisions)
    village.step(shock, bakery_price=price)
    today = village.decisions[start:]
    sales = [d for d in today if d['winner'] == 'Theo']
    speech = ('Market', 'No buyers today. Everyone already had a meal.')
    for d in sales or today:
        buyer = d['buyer']
        quote = next((q for q in d['offers'] if q['name'] == 'Theo'), None)
        if not quote:
            speech = ('Theo', 'No spare loaves today. I have to keep one for dinner.')
        elif d['winner'] == 'Theo':
            speech = (buyer, f"Deal. Here's R{price} for a loaf.")
        elif quote['price'] is None:
            speech = (buyer, f"R{price}? I can only offer R{d['bid']}.")
        elif d['winner']:
            other = next(q for q in d['offers'] if q['name'] == d['winner'])
            speech = (buyer, f"I went with {other['name']} for R{other['price']}.")
        break
    had_stock = any(q["name"] == "Theo" for d in today for q in d["offers"])
    return Receipt(price, len(sales), price * len(sales),
                   sum(p.missed for p in village.people), speech, had_stock)


class Duel:
    def __init__(self, seed):
        self.seed = seed
        self.player = Village(seed)
        self.cpu = Village(seed)
        # Everyone starts with dinner. Open both shops on the first trading day.
        for market in (self.player, self.cpu):
            market.step()
        self.learner = PriceLearner()
        self.rounds = []

    def play(self, price):
        if self.player.day >= 30:
            raise ValueError("The month is over.")
        if price not in PRICES or type(price) is not int:
            raise ValueError("Pick a listed price.")
        shock = "Drought" if self.player.day == 9 else ""
        ai_price, reason = self.learner.choose()
        human = sell(self.player, price, shock)
        ai = sell(self.cpu, ai_price, shock)
        if ai.had_stock_at_market:
            self.learner.observe(ai.price, ai.revenue)
        else:
            reason = "No opportunity to sell. Skipped the learning update."
        self.rounds.append((human, ai, reason))
        return self.rounds[-1]

    def close(self):
        self.player.db.close()
        self.cpu.db.close()
