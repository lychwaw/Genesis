from unittest import TestCase

from demand import order_for
from lab import month
from village import LOAF_COST


class DemandTests(TestCase):
    def test_eligible_only(self):
        visits = [dict(winner=w, buyer=b, bid=p) for w,b,p in [
            ("Theo","Sam",55), (None,"Ava",55), ("Sam","Jo",80),
            (None,"Theo",80), (None,"Max",54)]]
        self.assertEqual(order_for(visits, 0, False), 1)
        self.assertEqual(order_for(visits, 0, True), 2)
        self.assertEqual(order_for(visits, 2, True), 1)
        self.assertEqual(order_for(visits, 4, True), 0)

    def test_clock_and_budget(self):
        calls = []
        def rule(visits, carried):
            calls.append([v["day"] for v in visits])
            return 5
        days = month(8000, 5, "R55", {}, budget=75, order_rule=rule)
        self.assertEqual(calls[0], [])
        self.assertTrue(any(calls))
        for previous, visits in enumerate(calls):
            self.assertTrue(all(day == previous for day in visits))
        self.assertEqual(sum(d["extra"] for d in days) * LOAF_COST, 75)
