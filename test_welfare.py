from unittest import TestCase
from welfare import reason, score, trial


class WelfareTests(TestCase):
    def test_partial_recovery(self):
        days = [{"A"}, {"A"}, set(), {"A"}, set()]
        self.assertEqual(score(days, .5), (7, 11, 7))
        self.assertEqual(score(days, 0)[1], 6)
        self.assertEqual(score(days, 1)[1], 27)

    def test_concentration(self):
        self.assertGreater(score([{"A"}, {"A"}], .5)[1],
                           score([{"A"}, {"B"}], .5)[1])

    def test_reasons(self):
        d = dict(winner=None, offers=[], bid=55)
        self.assertEqual(reason(d, 100), "no_stock")
        d["offers"] = [dict(floor=85), dict(floor=60)]
        self.assertEqual(reason(d, 59), "cash_short")
        self.assertEqual(reason(d, 60), "bid_limit")
        d["winner"] = "Theo"
        self.assertEqual(reason(d, 0), "bought")

    def test_replay(self):
        counts, days = trial(7000, "fewest")
        self.assertEqual((counts, days), trial(7000, "fewest"))
        self.assertEqual(counts["misses"], sum(counts[k] for k in
                         ("no_stock", "cash_short", "bid_limit")))
