import unittest

from bakery import Duel, PRICES, PriceLearner


class BakeryTests(unittest.TestCase):
    def duel(self):
        game = Duel(42)
        self.addCleanup(game.close)
        return game

    def test_explores_then_uses_revenue(self):
        learner = PriceLearner()
        for price in PRICES:
            self.assertEqual(learner.choose()[0], price)
            learner.observe(price, 90 if price == 45 else 0)
        self.assertEqual(learner.choose()[0], 45)

    def test_player_price_cannot_change_other_village(self):
        cheap, expensive = self.duel(), self.duel()
        for _ in range(29):
            self.assertEqual(cheap.play(35)[1:], expensive.play(80)[1:])
        self.assertNotEqual(cheap.rounds[0][0], expensive.rounds[0][0])

    def test_sales_match_payments_and_drought(self):
        game = self.duel()
        for day in range(2, 31):
            game.play(PRICES[day % 5])
            for village in (game.player, game.cpu):
                self.assertEqual(any("Drought!" in e for e in village.events), 10 <= day <= 14)
        for i, village in enumerate((game.player, game.cpu)):
            payments = village.db.execute(
                "SELECT day, amount FROM ledger WHERE payee='Theo' AND reason='Meal' ORDER BY day"
            ).fetchall()
            self.assertEqual(payments, [(day, pair[i].price)
                for day, pair in enumerate(game.rounds, 2) for _ in range(pair[i].sold)])
            self.assertEqual(sum(amount for _, amount in payments),
                             sum(pair[i].revenue for pair in game.rounds))
        with self.assertRaises(ValueError):
            game.play(35)

    def test_no_learning_without_inventory(self):
        game = self.duel()
        theo = next(p for p in game.cpu.people if p.name == "Theo")
        theo.meals, theo.energy = 1, 0
        game.play(55)
        self.assertEqual(sum(game.learner.counts.values()), 0)

    def test_invalid_prices_never_start_a_turn(self):
        game = self.duel()
        for price in (0, -1, 35.0, 99, None):
            with self.assertRaises(ValueError):
                game.play(price)
        self.assertEqual((game.player.day, game.cpu.day), (1, 1))
