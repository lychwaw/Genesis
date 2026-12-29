import unittest
from village import Village
from compare import experiment

class Checks(unittest.TestCase):
    def model(self, **opts):
        v=Village(**opts)
        self.addCleanup(v.db.close)
        return v

    def test_repeatable(self):
        self.assertEqual(experiment(42,True),experiment(42,True))

    def test_rent_stops_at_zero(self):
        v=self.model()
        v.people[0].cash=10
        v.step()
        self.assertEqual(v.people[0].cash,0)

    def test_five_days(self):
        v=self.model()
        v.step("Drought")
        self.assertEqual(v.dry,4)
        for _ in range(4): v.step()
        self.assertEqual(v.dry,0)

    def test_discount_after_no_sale(self):
        v=self.model(adaptive=True)
        v.step()
        self.assertEqual(v.people[1].discount,10)
        v.step()
        self.assertEqual(v.people[1].floor,55)

    def test_accounting(self):
        for adaptive in (False,True):
            for seed in range(8):
                v=self.model(seed=seed, adaptive=adaptive)
                for d in range(30):
                    v.step({4:'Windfall',10:'Drought'}.get(d,''),3)
                    for p in v.people:
                        self.assertTrue(0<=p.meals<=4 and p.cash>=0)
                        self.assertTrue(0<=p.energy<=100 and 0<=p.hunger<=100)
                self.assertFalse(v.step())
                self.assertEqual(v.db.execute('select count(*) from snapshots').fetchone()[0],310)
                for p in v.people:
                    diff=v.db.execute("""select sum(case when payee=? then amount else -amount end)
                        from ledger where payer=? or payee=?""",(p.name,p.name,p.name)).fetchone()[0]
                    self.assertEqual(p.cash,1000+diff)

    def test_inspector_matches_ledger(self):
        v=self.model(adaptive=True)
        for i in range(30):
            v.step('Drought' if i==5 else '')
        expected=[]
        for d in v.decisions:
            eligible=[o for o in d['offers'] if o['floor']<=d['bid']]
            if not eligible:
                self.assertIsNone(d['winner'])
                continue
            w=next(o for o in eligible if o['name']==d['winner'])
            self.assertEqual(w['score'],min(o['score'] for o in eligible))
            expected.append((d['day'],d['buyer'],w['name'],w['price']))
        actual=v.db.execute("SELECT day,payer,payee,amount FROM ledger WHERE reason='Meal' ORDER BY rowid").fetchall()
        self.assertEqual(expected,actual)
        self.assertEqual(len(v.decisions),v.db.execute('SELECT COUNT(*) FROM decisions').fetchone()[0])

    def test_empty_market(self):
        v=self.model()
        for p in v.people:
            p.job='Teacher'
            p.meals=0
        v.step()
        self.assertEqual(len(v.decisions),10)
        self.assertTrue(all(not d['offers'] and not d['winner'] for d in v.decisions))
