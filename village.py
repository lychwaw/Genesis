"""A repeatable agent-based food market. One tick is one day."""
from dataclasses import dataclass, field, asdict
from random import Random
import json, sqlite3

URGENT_HUNGER = 75
LOAF_COST = 15
CASH_RESERVE = 105


def production_decision(cash, forecast, cost_per_loaf, reserve, buffer):
    """Use post-rent cash and an integer forecast of additional meals."""
    if any(type(n) is not int for n in (cash, forecast, cost_per_loaf, reserve, buffer)):
        raise ValueError("Use whole meals and whole rand.")
    if cost_per_loaf <= 0 or min(cash, forecast, reserve) < 0:
        raise ValueError("Use positive cost and nonnegative cash, forecast and reserve.")
    affordable = max(0, cash - reserve) // cost_per_loaf
    return min(affordable, max(0, forecast + buffer))


QUEUES = ("hunger", "fewest", "override")


class DailyDraws:
    """Experiment only. A missing trade cannot shift another buyer's tie draw."""
    def __init__(self, seed, day):
        self.prefix = f"{seed}/{day}/"

    def stream(self, event, *names):
        return Random(self.prefix + "/".join((event, *names)))

ROSTER = [
    ("Zola","Farmer","Generous"), ("Theo","Baker","Ambitious"),
    ("Ava","Medic","Cautious"), ("Kofi","Farmer","Ambitious"),
    ("Lulu","Artist","Generous"), ("Sam","Builder","Cautious"),
    ("Pia","Farmer","Cautious"), ("Leo","Tailor","Ambitious"),
    ("Nia","Baker","Generous"), ("Max","Teacher","Cautious")
]

@dataclass
class Resident:
    name: str
    job: str
    trait: str
    cash: int = 1000
    meals: int = 1
    energy: int = 85
    hunger: int = 0
    missed: int = 0
    discount: int = 0
    sales: int = 0
    ask: int = 0
    floor: int = 0
    action: str = "Exploring"
    reason: str = "One meal in the pantry. Tomorrow the market opens."
    trust: dict = field(default_factory=dict)
    memory: list = field(default_factory=list)

    def remember(self, day, message):
        self.memory = [f"D{day}   {message}"] + self.memory[:19]

    def choose(self, rng):
        threshold = {"Cautious":42, "Ambitious":19, "Generous":32}[self.trait]
        if self.energy <= threshold and (self.meals or self.cash >= 100):
            return "Rest", f"Energy at {self.energy}. My rest threshold is {threshold}."
        if self.job in ("Farmer","Baker"):
            return "Produce", "I can sell extra meals to my neighbours."
        if self.trait == "Generous" and self.cash > 1200 and rng.random()<.35:
            return "Volunteer", "I have savings. I'll cook for the village."
        return "Work", "I need wages for food and rent."

def count_options(buyer, sellers, dry):
    """Count affordable sellers with spare food at market opening."""
    budget = Village.bid(buyer, dry)
    count = 0
    for s in sellers:
        if s.floor <= budget:
            count += 1
    return count


class Village:
    def __init__(self, seed=42, path=":memory:", adaptive=False, *, allocation="hunger"):
        if allocation not in QUEUES:
            raise ValueError(f"Choose an allocation from {QUEUES}")
        self.allocation = allocation
        self.adaptive = adaptive
        self.seed, self.day, self.dry = seed, 0, 0
        self.people = [Resident(*r) for r in ROSTER]
        self.events = ["Ten neighbours arrived with R1,000 each."]
        self.decisions = []
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, seed INT, adaptive INT);
        CREATE TABLE IF NOT EXISTS snapshots(run INT, day INT, name TEXT, cash INT,
        meals INT, hunger INT, energy INT, detail TEXT, PRIMARY KEY(run,day,name));
        CREATE TABLE IF NOT EXISTS ledger(run INT, day INT, payer TEXT, payee TEXT,
        amount INT, reason TEXT);
        CREATE TABLE IF NOT EXISTS decisions(run INT, day INT, buyer TEXT, bid INT,
        winner TEXT, offers TEXT, PRIMARY KEY(run,day,buyer));
        """)
        if "allocation" not in {row[1] for row in self.db.execute("PRAGMA table_info(runs)")}:
            self.db.execute("ALTER TABLE runs ADD COLUMN allocation TEXT NOT NULL DEFAULT 'hunger'")
        self.run = self.db.execute("INSERT INTO runs(seed,adaptive,allocation) VALUES(?,?,?)",
                                   (seed,adaptive,allocation)).lastrowid
        self.save()

    def save(self):
        self.db.executemany("INSERT INTO snapshots VALUES(?,?,?,?,?,?,?,?)",
            [(self.run,self.day,p.name,p.cash,p.meals,p.hunger,p.energy,json.dumps(asdict(p)))
             for p in self.people])
        self.db.commit()

    def pay(self, src, dst, amount, why):
        if src:
            assert src.cash >= amount >= 0
            src.cash -= amount
        if dst:
            dst.cash += amount
        self.db.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?)",
            (self.run,self.day,src.name if src else "Town",dst.name if dst else "Town",amount,why))

    @staticmethod
    def prepare_market(people, rng, dry, pay, bakery_price=None, *, draws=None):
        """Apply work, harvest, rent and posted prices before any buyer acts."""
        for p in people:
            p.action,p.reason = p.choose(draws.stream("action", p.name) if draws else rng)
            if p.action == "Rest":
                p.energy = min(100,p.energy+55)
            else:
                p.energy = max(0,p.energy-18)
                if p.action == "Work":
                    wage_rng = draws.stream("wage", p.name) if draws else rng
                    pay(None,p,wage_rng.randint(80,130),"Wages")
                elif p.action == "Volunteer":
                    p.meals += 2
                else:
                    harvest = draws.stream("harvest", p.name) if draws else rng
                    p.meals += harvest.randint(0,1) if dry else harvest.randint(2,4)
            pay(p,None,min(35,p.cash),"Rent")
        for s in people:
            s.sales = 0
            ask = {"Generous":45,"Cautious":60,"Ambitious":80}[s.trait]
            s.ask = max(35, ask - s.discount) + (35 if dry else 0)
            s.floor = 0 if s.trait=="Generous" else s.ask-15
            if s.name == "Theo" and bakery_price is not None:
                s.ask = s.floor = bakery_price

    @staticmethod
    def bid(buyer, dry):
        return min(buyer.cash, 55 + buyer.hunger + (30 if dry else 0))

    def step(self, shock="", target=0, *, bakery_price=None, forecast=None, buffer=0,
             controlled=False, drought_length=5, relief=None):
        """A posted price, when supplied, replaces both ask and floor for Theo."""
        if bakery_price is not None and (type(bakery_price) is not int or bakery_price < 1):
            raise ValueError("The bakery must post a positive whole-rand price.")
        if self.day >= 30:
            return False
        if shock == "Drought" and (type(drought_length) is not int or drought_length < 1):
            raise ValueError("Drought length must be a positive integer.")
        if forecast is not None:
            production_decision(0, forecast, LOAF_COST, CASH_RESERVE, buffer)
        self.day += 1
        day = self.day
        self.events = []
        rng = Random(self.seed * 100 + day)
        draws = DailyDraws(self.seed, day) if controlled else None
        if shock == "Drought":
            self.dry = drought_length
        elif shock == "Windfall":
            p = self.people[target]
            self.pay(None,p,10000,"Windfall")
            self.events.append(f"{p.name} won R10,000 in the lottery.")
            p.remember(day,"Won R10,000.")
        if self.dry:
            self.events.append(f"Drought! Reduced harvest for {self.dry} more day(s) including today.")
        self.prepare_market(self.people, rng, self.dry, self.pay, bakery_price, draws=draws)
        # Measure the shortage before extra bread hides it.
        self.base_gap = max(0, len(self.people) - sum(p.meals for p in self.people))
        self.extra_loaves = 0
        if forecast is not None:
            baker = next(p for p in self.people if p.name == "Theo")
            self.extra_loaves = production_decision(
                baker.cash, forecast, LOAF_COST, CASH_RESERVE, buffer)
            if self.extra_loaves:
                self.pay(baker, None, self.extra_loaves * LOAF_COST, "Extra production")
                baker.meals += self.extra_loaves
        offered = [s for s in self.people if s.meals>1]
        self.opening_stock = sum(s.meals - 1 for s in offered)
        self.bakery_stock = next((s.meals - 1 for s in offered if s.name == "Theo"), 0)
        # Stable sorting preserves the seeded shuffle for exact ties.
        buyers = [p for p in self.people if not p.meals]
        if draws:
            buyers.sort(key=lambda p: draws.stream("queue", p.name).random())
        else:
            rng.shuffle(buyers)
        if self.allocation == "hunger":
            buyers.sort(key=lambda p: -p.hunger)
        else:
            def priority(p):
                if self.allocation == "override" and p.hunger >= URGENT_HUNGER:
                    return (0, 0, -p.hunger)
                return (1, count_options(p, offered, self.dry), -p.hunger)
            buyers.sort(key=priority)
        if relief and self.bakery_stock:
            relief.prioritise(buyers)
        for b in buyers:
            sellers = [s for s in self.people if s.meals>1]
            offer = self.bid(b, self.dry)
            quotes = []
            offers = []
            for s in sellers:
                bonus = min(12,3*b.trust.get(s.name,0))
                floor = relief.floor(b.name, s.floor) if relief and s.name == "Theo" else s.floor
                price = min(s.ask,offer) if offer >= floor else None
                score = price - bonus if price is not None else None
                offers.append(dict(name=s.name, ask=s.ask, floor=floor,
                                   price=price, bonus=bonus, score=score))
                if score is not None:
                    tie = draws.stream("tie", b.name, s.name) if draws else rng
                    quotes.append((score,tie.random(),price,s))
            # Capture the actual choices before stock and relationships change.
            best = min(quotes, default=None, key=lambda q:q[:2])
            winner = best[3].name if best else None
            self.decisions.append(dict(day=day,buyer=b.name,bid=offer,winner=winner,offers=offers))
            self.db.execute("INSERT INTO decisions VALUES(?,?,?,?,?,?)",
                            (self.run,day,b.name,offer,winner,json.dumps(offers)))
            if not best:
                continue
            _,_,price,s = best
            self.pay(b,s,price,"Meal")
            b.meals += 1
            s.meals -= 1
            s.sales += 1
            b.trust[s.name] = b.trust.get(s.name,0)+1
            b.remember(day,f"{s.name} sold me a meal for R{price}.")
            s.remember(day,f"Sold {b.name} a meal for R{price}.")
            self.events.append(f"{b.name} paid {s.name} R{price} for a meal.")
        for p in self.people:
            if p.meals:
                p.meals -= 1
                p.hunger = max(0,p.hunger-20)
            else:
                p.hunger = min(100,p.hunger+25)
                p.missed += 1
                p.remember(day,"Missed dinner.")
                self.events.insert(1 if self.dry else 0,f"{p.name} went hungry tonight.")
            p.meals = min(p.meals,4)
        if self.adaptive:
            for s in offered:
                s.discount = max(0,min(45,s.discount+(-5 if s.sales else 10)))
        self.dry = max(0,self.dry-1)
        self.events.append(f"Day {day} closed with {sum(p.meals for p in self.people)} stored meals.")
        self.save()
        return True
