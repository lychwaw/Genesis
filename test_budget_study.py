from unittest import TestCase

from lab import month, totals
from village import LOAF_COST


class BudgetTests(TestCase):
    def simulate(self, budget):
        return month(6000, 6, "R55 + P75", dict.fromkeys(range(31), 5), budget=budget)

    def test_budget_counts_whole_loaves_across_days(self):
        days = self.simulate(7 * LOAF_COST + 1)
        self.assertEqual([d["extra"] for d in days], [5, 2] + [0] * 28)

    def test_zero_and_unlimited(self):
        self.assertEqual(totals(self.simulate(0))["extra"], 0)
        self.assertEqual(self.simulate(None), self.simulate(100000))

    def test_invalid_limit(self):
        for value in (-1, True, 1.2):
            with self.assertRaises(ValueError):
                self.simulate(value)
