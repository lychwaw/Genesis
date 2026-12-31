import sqlite3
import unittest
from schedule_study import even, rebuild


class ScheduleTests(unittest.TestCase):
    def test_even_pacing(self):
        self.assertEqual(even(1), 0)
        total = 0
        for day in range(2, 31):
            total += even(day)
            self.assertEqual(total, (day-1)*38//29)

    def test_repeatable_pairs(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        def rows():
            return db.execute("SELECT * FROM daily ORDER BY seed, policy, day").fetchall()
        rebuild(db, [10014])
        original = rows()
        self.assertEqual(len(original), 60)
        rebuild(db, [10014])
        self.assertEqual(rows(), original)
        with self.assertRaises(sqlite3.IntegrityError):
            rebuild(db, [10001, 10001])
        self.assertEqual(rows(), original)
