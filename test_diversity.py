from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from diversity import LENGTHS, cases
from lab import fit


class TrainingTests(TestCase):
    def test_balanced_disjoint_cases(self):
        seeds, lengths = zip(*cases())
        self.assertEqual(len(set(seeds)), 100)
        self.assertTrue(set(seeds).isdisjoint(range(1000, 1100)))
        self.assertEqual(Counter(lengths), dict.fromkeys(LENGTHS, 20))

    @patch("lab.month", return_value=[])
    def test_only_training_duration_changes(self, simulate):
        fit()
        fixed = simulate.call_args_list[:]
        simulate.reset_mock()
        fit(LENGTHS)
        mixed = simulate.call_args_list
        self.assertEqual([c.args[0] for c in fixed], [c.args[0] for c in mixed])
        self.assertEqual([c.args[1] for c in fixed], [5] * 100)
        self.assertEqual(Counter(c.args[1] for c in mixed), dict.fromkeys(LENGTHS, 20))
