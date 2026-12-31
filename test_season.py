import unittest

from season import seasonal, compare


class SeasonalTests(unittest.TestCase):
    def test_fixed_window(self):
        orders = [seasonal(d) for d in range(1, 31)]
        self.assertEqual(sum(orders), 38)
        self.assertEqual(orders[:9] + orders[16:], [0]*23)

    def test_rules_cannot_see_weather_in_advance(self):
        normal = compare(11002, None)
        for start in (5, 10, 15):
            for a, b in zip(normal, compare(11002, start)):
                self.assertEqual(a[:start-1], b[:start-1])
                self.assertEqual(a[start-1]["order"], b[start-1]["order"])
                self.assertLessEqual(sum(d["extra"] for d in b), 38)
