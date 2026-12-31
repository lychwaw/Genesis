import unittest

from adaptation import Blend, changes, shadow
from lab import month


class AdaptationTests(unittest.TestCase):
    def test_equal_blend_and_rounding(self):
        agent = Blend(0)
        agent.observe(0, 9, 9)
        self.assertEqual(agent.predict(0, 9), 5)

    def test_one_surprise_moves_fast_agent_more(self):
        slow, fast = Blend(.1), Blend(.8)
        for agent in (slow, fast):
            agent.observe(0, 9, 9)
        self.assertAlmostEqual(slow.history_error, 2.7)
        self.assertGreater(fast.predict(0, 9), slow.predict(0, 9))

    def test_symmetric_update(self):
        a, b = Blend(.3), Blend(.3)
        a.observe(3, 7, 9)
        b.observe(7, 3, 9)
        self.assertEqual(a.predict(3, 7), b.predict(7, 3))

    def test_no_peeking(self):
        rows = [dict(day=1), dict(day=2, predicted=0, yesterday=8, gap=8)]
        self.assertEqual(shadow(rows, .8), 12)
        a, b = [month(4000, n, "R55", {1: 6}, forecaster=Blend(.3)) for n in (3, 7)]
        self.assertEqual(a[:12], b[:12])
        self.assertEqual(a[12]["order"], b[12]["order"])

    def test_stability_metrics(self):
        self.assertEqual(changes([0, 2, 2, 0, 5]), (3, 9))
        self.assertEqual(changes([1] * 30), (0, 0))
        with self.assertRaises(ValueError):
            Blend(1.1)
