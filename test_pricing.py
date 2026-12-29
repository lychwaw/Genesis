import unittest
from unittest.mock import patch

from compare import experiment
from pricing import compare_seed, Pair


class PricingTests(unittest.TestCase):
    def test_seed_42_matches_original_demo(self):
        result = compare_seed(42)
        self.assertEqual(result, Pair(42, None, 30, 0, 2, 0, 0))

    def test_residents_are_matched_by_name(self):
        fixed = [('A', 0, 0, 0), ('B', 300, 0, 4)]
        adaptive = [('B', 25, 0, 0), ('A', 100, 0, 2)]
        with patch('pricing.experiment', side_effect=[fixed, adaptive]):
            self.assertEqual(compare_seed(0), Pair(0, None, 4, 2, 1, 0, 1))

    def test_partial_drought_is_rejected(self):
        for day in (0, 27):
            with self.assertRaises(ValueError):
                experiment(0, False, drought_day=day)

    def test_drought_can_hide_individual_losses(self):
        result = compare_seed(0, drought_day=10)
        self.assertLess(result.adaptive_missed, result.fixed_missed)
        self.assertEqual(result.residents_worse_fed, 1)
