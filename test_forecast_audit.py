import unittest

from forecast_audit import trace


def day(actual):
    return dict(day=2, predicted=0, yesterday=8, gap=actual)


class ForecastAuditTests(unittest.TestCase):
    def test_only_next_forecast_sees_outcome(self):
        first, second = trace([{}, day(8), day(0)], 1)
        self.assertEqual(first[4:7], (4, 4, 4))
        self.assertEqual(second[4:7], (4, 8, 4))
        self.assertEqual(second[-1], 4)

    def test_isolation_requires_two_prior_ties(self):
        tie = day(2)  # Both losses are six.
        rows = list(trace([{}, tie, tie, day(8), day(8), day(8)], 0.8))
        self.assertEqual([r[7] for r in rows], [False, False, False, True, False])
