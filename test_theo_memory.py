import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from forecast import Day
from theo_memory import examples, learn, train


class TheoMemoryTests(unittest.TestCase):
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
