import sqlite3
import unittest

from replay import collect
from schedule_study import rebuild


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        rebuild(self.db, [10014])

    def test_trace(self):
        p = collect(self.db)["runs"][10014]
        self.assertEqual(p["demand"][11]["people"], ["Ava", "Pia"])
        for rule, expected in [("even", 48), ("demand", 23)]:
            self.assertEqual(sum(len(d["people"]) for d in p[rule]), expected)
            self.assertEqual(sum(d["spent"] for d in p[rule]), 570)

    def test_incomplete(self):
        self.db.execute("DELETE FROM daily WHERE day=30")
        with self.assertRaises(ValueError):
            collect(self.db)

    def test_corrupt_names(self):
        self.db.execute("UPDATE daily SET names='Unknown' WHERE day=12")
        with self.assertRaises(ValueError):
            collect(self.db)
