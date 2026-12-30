import unittest

from forecast import history
from village import Village


class ForecastTests(unittest.TestCase):
    def test_previous_day_only(self):
        days = history(42, 10)
        self.assertEqual([d.day for d in days], list(range(1, 31)))
        self.assertEqual(days[0].buyers, 0)
        self.assertEqual(days[0].forecast, 0)
        for previous, today in zip(days, days[1:]):
            self.assertEqual(today.forecast, previous.shortage)
        self.assertEqual(days[9].forecast, history(42)[9].forecast)

    def test_unsold_stock_is_not_a_shortage(self):
        day = history(42, 10)[9]
        self.assertEqual((day.buyers, day.stock, day.sold, day.shortage), (7, 6, 0, 1))

    def test_demand_reconciles_with_dinners_and_payments(self):
        v = Village(42, allocation="fewest")
        self.addCleanup(v.db.close)
        for d in history(42, 10):
            before = sum(p.missed for p in v.people)
            v.step("Drought" if d.day == 10 else "")
            missed = sum(p.missed for p in v.people) - before
            sold = v.db.execute("SELECT COUNT(*) FROM ledger WHERE day=? AND reason='Meal'",
                                (d.day,)).fetchone()[0]
            self.assertEqual(d.sold, sold)
            self.assertEqual(d.buyers, missed + sold)
            self.assertLessEqual(sold, d.stock)
            self.assertLessEqual(d.shortage, missed)
