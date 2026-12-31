import unittest
from lab import month, replay, residents
from village import DailyDraws, Village


class MatchedMarketTests(unittest.TestCase):
    def test_unrelated_events_do_not_shift_draws(self):
        a = DailyDraws(27, 3)
        b = DailyDraws(27, 3)
        a.stream("tie", "Ava", "Theo").random()
        for event in ("queue", "wage", "harvest", "action"):
            self.assertEqual(a.stream(event, "Sam").random(), b.stream(event, "Sam").random())

    def test_drought_length_and_invalid_input(self):
        v = Village()
        self.addCleanup(v.db.close)
        with self.assertRaises(ValueError):
            v.step("Drought", drought_length=0)
        self.assertEqual(v.day, 0)
        v.step("Drought", drought_length=7, controlled=True)
        self.assertEqual(v.dry, 6)
        for _ in range(6):
            v.step(controlled=True)
        self.assertEqual(v.dry, 0)

    def test_replay_respects_rivals_and_budget(self):
        self.assertEqual(replay([]), 55)
        self.assertEqual(replay([dict(bid=54, offers=[])]), 45)
        rival = dict(name="Nia", score=55)
        self.assertEqual(replay([dict(bid=80, offers=[rival])]), 45)
        self.assertEqual(replay([dict(bid=80, offers=[rival,dict(name="Theo",bonus=12)])]), 65)

    def test_no_future_weather_leaks_into_actions(self):
        model = {0: 0, 1: 6}
        a, b = [month(2001, n, "Replay + P75", model) for n in (5,7)]
        self.assertEqual(a[:14], b[:14])
        self.assertEqual(a[14]["price"], b[14]["price"])
        self.assertEqual(a[14]["predicted"], b[14]["predicted"])

    def test_reproducible_and_conserved(self):
        rows = month(2000, 7, "Replay", {})
        self.assertEqual(rows, month(2000, 7, "Replay", {}))
        self.assertEqual(sum(residents(rows).values()), sum(r["missed"] for r in rows))
        self.assertTrue(all(r["extra"] == 0 for r in rows))
