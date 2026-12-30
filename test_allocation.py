import unittest
from unittest.mock import patch

from allocation import trial
from village import Resident, Village, count_options


class AllocationTests(unittest.TestCase):
    def test_budget_includes_exact_price_and_drought(self):
        buyer = Resident("Sam", "Builder", "Cautious")
        sellers = [Resident(str(f), "Baker", "Ambitious", floor=f, meals=2)
                   for f in (35, 55, 80)]
        self.assertEqual(count_options(buyer, sellers, False), 2)
        self.assertEqual(count_options(buyer, sellers, True), 3)
        self.assertEqual(count_options(buyer, [], False), 0)

    def market(self, allocation, second_floor=65, ava=25, sam=0):
        v = Village(allocation=allocation)
        self.addCleanup(v.db.close)
        v.people = [
            Resident("Ava", "Medic", "Cautious", meals=0, hunger=ava),
            Resident("Sam", "Builder", "Cautious", meals=0, hunger=sam, cash=55),
            Resident("Theo", "Baker", "Ambitious", meals=2, ask=45, floor=45),
            Resident("Nia", "Baker", "Ambitious", meals=2, ask=second_floor, floor=second_floor),
        ]
        # Isolate trading from work, rent and harvest.
        with patch.object(v, "prepare_market"):
            v.step()
        return [(d["buyer"], d["winner"]) for d in v.decisions]

    def test_only_sam_needs_the_cheaper_loaf(self):
        self.assertEqual(self.market("hunger"), [("Ava", "Theo"), ("Sam", None)])
        self.assertEqual(self.market("fewest"), [("Sam", "Theo"), ("Ava", "Nia")])

    def test_equal_options_prioritize_hunger(self):
        self.assertEqual(self.market("fewest", 55)[0], ("Ava", "Theo"))

    def test_override_starts_at_75(self):
        self.assertEqual(self.market("override", ava=74)[0], ("Sam", "Theo"))
        self.assertEqual(self.market("override", ava=75)[0], ("Ava", "Theo"))

    def test_urgent_buyers_go_hungriest_first(self):
        self.assertEqual(self.market("override", ava=90, sam=75)[0], ("Ava", "Theo"))
        self.assertEqual(self.market("override", ava=75, sam=90)[0], ("Sam", "Theo"))

    def test_invalid_queue(self):
        with self.assertRaises(ValueError):
            Village(allocation="unknown")

    def test_trial_matches_daily_snapshots(self):
        for strategy in ("hunger", "fewest", "override"):
            v = Village(42, allocation=strategy)
            self.addCleanup(v.db.close)
            for day in range(1, 31):
                v.step("Drought" if day == 10 else "")
            row = v.db.execute("""
                SELECT SUM(missed), SUM(CASE WHEN hunger >= 75 THEN missed ELSE 0 END),
                       SUM(hunger >= 75)
                FROM (
                    SELECT a.hunger, json_extract(b.detail,'$.missed') -
                        json_extract(a.detail,'$.missed') AS missed
                    FROM snapshots a JOIN snapshots b
                    ON b.run=a.run AND b.name=a.name AND b.day=a.day+1
                )
            """).fetchone()
            self.assertEqual(trial(42, strategy, 10)[:3], row)
