import unittest
from unittest.mock import patch

from relief import Relief, Village


class ReliefTests(unittest.TestCase):
    def test_meal_resets_streak(self):
        rule = Relief(20)
        rule.close_day({"Ava"})
        self.assertEqual(rule.floor("Ava", 55), 55)
        rule.close_day({"Ava"})
        self.assertEqual(rule.floor("Ava", 55), 35)
        self.assertEqual(rule.floor("Ava", 25), 15)
        rule.close_day(set())
        self.assertEqual(rule.floor("Ava", 55), 55)

    def test_two_discounts_and_one_bid_below_floor(self):
        v = Village(42, allocation="fewest")
        self.addCleanup(v.db.close)
        rule = Relief(20)
        bids = {"Ava": 35, "Sam": 35, "Lulu": 34}
        for _ in range(2):
            rule.close_day(bids)
        for p in v.people:
            p.meals = 3 if p.name == "Theo" else int(p.name not in bids and p.name != "Max")
            p.cash = bids.get(p.name, 100)
            p.ask = p.floor = 55
        with patch.object(Village, "prepare_market"):
            v.step(bakery_price=55, controlled=True, relief=rule)
        self.assertEqual(dict(v.db.execute("SELECT payer, amount FROM ledger WHERE payee='Theo'")),
                         {"Ava": 35, "Sam": 35})
