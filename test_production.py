import unittest

from production import trial
from village import Village, production_decision


class ProductionTests(unittest.TestCase):
    def test_eight_loaf_example_after_rent(self):
        self.assertEqual(production_decision(465, 6, 15, 105, 2), 8)

    def test_reserve_and_whole_loaves(self):
        for cash, expected in [(0, 0), (105, 0), (119, 0), (120, 1), (149, 2)]:
            self.assertEqual(production_decision(cash, 6, 15, 105, 2), expected)
        self.assertEqual(production_decision(500, 1, 15, 105, -3), 0)

    def test_reject_invalid_inputs(self):
        with self.assertRaises(ValueError):
            production_decision(500, 6, 0, 105, 2)
        with self.assertRaises(ValueError):
            production_decision(500, 1.5, 15, 105, 2)

    def test_charge_after_rent_and_add_to_market(self):
        v = Village()
        self.addCleanup(v.db.close)
        theo = next(p for p in v.people if p.name == "Theo")
        theo.cash = 155
        v.step(forecast=6, buffer=2)
        self.assertEqual((v.extra_loaves, theo.cash), (1, 105))
        self.assertEqual(v.db.execute("SELECT amount FROM ledger WHERE reason='Extra production'").fetchall(), [(15,)])
        baseline = Village()
        self.addCleanup(baseline.db.close)
        baseline.step()
        self.assertEqual(v.bakery_stock, baseline.bakery_stock + 1)
        self.assertEqual(theo.meals, min(4, v.bakery_stock))

    def test_base_gap_excludes_current_batch(self):
        v = Village()
        self.addCleanup(v.db.close)
        for p in v.people:
            p.meals = 0
            p.energy = 0
        v.step(forecast=6, buffer=2)
        self.assertEqual(v.base_gap, 10)
        self.assertEqual(v.opening_stock, 7)
        self.assertEqual(v.extra_loaves, 8)

    def test_zero_forecast_conditional_policy_matches_original(self):
        model = dict.fromkeys(range(31), 0)
        self.assertEqual(trial(42, 10, model, None), trial(42, 10, model, 2, True))
