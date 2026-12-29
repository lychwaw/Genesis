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

    def test_preview_matches_the_market_without_trading(self):
        game = self.duel()
        for day in range(2, 31):
            village = game.player
            before = (repr(village.people), village.day, village.db.total_changes,
                      len(village.decisions), village.dry)
            market = game.market()
            self.assertEqual(market, game.market())
            self.assertEqual(before, (repr(village.people), village.day, village.db.total_changes,
                                     len(village.decisions), village.dry))
            self.assertEqual(market.day, day)
            self.assertEqual(market.drought, 10 <= day <= 14)
            receipt = game.play(PRICES[day % 5])[0]
            self.assertEqual(receipt.opening_stock, market.stock)
            self.assertLessEqual(receipt.sold, market.stock)
            self.assertLessEqual(receipt.sold, market.can_pay(receipt.price))
            trades = [d for d in village.decisions if d['day'] == day]
            self.assertEqual(tuple(sorted(d['bid'] for d in trades)), market.budgets)
            if trades:
                rivals = tuple((q['name'], q['ask']) for q in trades[0]['offers']
                               if q['name'] != 'Theo')
                self.assertEqual(rivals, market.rivals)
        self.assertIsNone(game.market())

    def test_budgets_are_not_guaranteed_sales(self):
        game = self.duel()
        market = game.market()
        self.assertEqual(market.can_pay(55), 5)
        self.assertEqual(market.can_pay(65), 0)
        self.assertLess(game.play(55)[0].sold, market.can_pay(55))

    def test_stockout_keeps_dinner(self):
        game = self.duel()
        theo = next(p for p in game.player.people if p.name == 'Theo')
        theo.meals, theo.energy = 1, 0
        self.assertEqual(game.market().stock, 0)
        self.assertEqual(game.play(35)[0].sold, 0)
        self.assertEqual(theo.missed, 0)
