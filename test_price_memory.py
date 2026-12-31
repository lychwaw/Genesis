import unittest

from price_memory import Discount, Window, PriceLearner, trial


class MemoryTests(unittest.TestCase):
    def test_zero_revenue_still_evicts_oldest_offer(self):
        model = Window(2)
        model.observe(35, 70)
        model.observe(45, 45)
        model.observe(45, 0)
        self.assertEqual(model.totals[35], 0)
        self.assertEqual(model.counts[45], 2)
        self.assertEqual(model.choose()[0], 35)

    def test_discount_prices_and_counts_together(self):
        model = Discount()
        model.observe(35, 70)
        model.observe(45, 0)
        self.assertAlmostEqual(model.totals[35], 63)
        self.assertAlmostEqual(model.counts[35], .9)
        self.assertEqual(model.counts[45], 1)

    def test_no_peeking_and_repeatability(self):
        for rule in (PriceLearner, Window, Discount):
            a, b, c = [trial(9001, rule(), dry) for dry in (False, True, True)]
            self.assertEqual(a["prices"][:10], b["prices"][:10])
            b.pop("us")
            c.pop("us")
            self.assertEqual(b, c)


if __name__ == "__main__":
    unittest.main()
