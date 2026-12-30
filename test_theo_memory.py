import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from forecast import Day
from theo_memory import Score, asymmetric_loss, examples, forecasts, learn, train


class TheoMemoryTests(unittest.TestCase):
    def test_three_to_one_loss(self):
        self.assertEqual(asymmetric_loss(10, 5), 15)
        self.assertEqual(asymmetric_loss(10, 10), 0)
        self.assertEqual(asymmetric_loss(10, 15), 5)
        self.assertEqual(asymmetric_loss(2, 1.5), 1.5)

    def test_frequency_and_severity_are_distinct(self):
        score = Score()
        for prediction in (1, 4, 6):
            score.record(4, prediction)
        self.assertEqual((score.days, score.low_days), (3, 1))
        self.assertEqual((score.short, score.excess, score.penalty), (3, 2, 11))

    def test_nearest_rank_by_streak(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        train(db, 0)
        db.executemany("INSERT INTO shortage_v1 VALUES (1000,?,?,?)",
                       [(2, 0, 10), (3, 0, 2), (4, 0, 0), (5, 0, 4), (6, 1, 7)])
        models = forecasts(db, 1)
        self.assertEqual({k: m[0] for k, m in models.items()},
                         {"Mean": 4, "Median": 3, "P75": 4, "P90": 10})
        self.assertTrue(all(m[1] == 7 for m in models.values()))

    def test_streak_uses_only_completed_days(self):
        days = [Day(i, n, 0, 0, n, 0) for i, n in enumerate([0, 4, 7, 0, 3], 1)]
        self.assertEqual(list(examples(days)),
                         [(1, 0, 0), (2, 0, 4), (3, 1, 7), (4, 2, 0), (5, 0, 3)])

    def test_reopen_without_duplicate_days(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memory.sqlite"
            db = sqlite3.connect(path)
            try:
                self.assertEqual(train(db, 2), 2)
                expected = learn(db, 2)
            finally:
                db.close()
            db = sqlite3.connect(path)
            try:
                self.assertEqual(train(db, 2), 0)
                self.assertEqual(learn(db, 2), expected)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM shortage_v1").fetchone()[0], 60)
            finally:
                db.close()

    def test_exclude_holdout_and_extra_cached_months(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        train(db, 1)
        expected = learn(db, 1)
        db.executemany("INSERT INTO shortage_v1 VALUES (?,2,0,10)", [(42,), (1001,)])
        self.assertEqual(learn(db, 1), expected)
