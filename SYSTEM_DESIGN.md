# Genesis system design

[Overview](README.md) | [Model and maths](STUDY.md) | [Experiments](EXPERIMENTS.md) | [Playtest log](ENGINEERING_LOG.md)

**How can I show a player tomorrow's market without charging everyone rent twice?** That question came from my first playtest. I could beat Theo by R25 and still feel like I was guessing. The answer involved three parts of the system. The interface needed a preview, the engine needed a way to rehearse the morning, and the database had to stay untouched until I committed to a price.

These diagrams describe the current implementation. I documented the rationale retrospectively with Codex. The [original notes](ENGINEERING_LOG.md) separate what I observed during play from later design analysis.

[Player interaction](#player-interaction) | [Object interactions](#object-interactions) | [Class responsibilities](#class-responsibilities) | [Decision record](#decision-record) | [Traceability](#traceability)

## Player interaction

**System sequence diagram.** The boundary surrounds the whole desktop duel. A player opens the game, sees the next market, posts a price and can repeat it for the rest of the month. Each dashed response summarises the information visible on screen.

![Player opens the duel, selects R55 and holds that price to day 30](diagrams/duel-system.svg)

[Edit the system sequence in draw.io](diagrams/duel-system.drawio)

| Event | Required state | Observable result |
| --- | --- | --- |
| Open duel | A village seed is selected | Both villages finish setup day 1. The player sees day 2. |
| Choose a price | A day remains and the price is one of R35, R45, R55, R65 or R80 | One day closes in both villages. The view shows both receipts and updates the revenue chart. |
| Next day | The view offers a skip when there is no viable price | The previous price is reused, or R35 on the first turn. Time still advances. |
| Hold price | At least one round has finished and days remain | The last human price repeats. Theo continues choosing a price each day. |
| Restart | A duel is open | Old connections close. Both villages and the learner start again with the same seed. |

One subtle distinction made the screen confusing. **The prices refer to the next morning. The receipt refers to yesterday.** On seed 42, five shoppers can pay R55 on day 2 and the player can still sell zero loaves. Affordability says nothing about competing offers.

## Object interactions

**Design sequence diagram.** Here the boundary moves inside [Duel.play](bakery.py). The view has already submitted a valid price. The two calls to the module-level helper `sell` are shown together with the village steps they invoke. The helper builds each receipt from the new decision records.

![Duel gets a price, advances the two villages in order, then conditionally updates the learner](diagrams/duel-internal.svg)

[Edit the internal sequence in draw.io](diagrams/duel-internal.drawio)

- **Invalid input.** A closed month or invalid price raises `ValueError` before either village steps. Validation at the engine boundary protects callers outside the UI as well.
- **Opportunity with zero revenue.** When the CPU bakery appears in buyer offers but nobody chooses it, the learner observes zero. When no buyer saw it as a stocked seller, the update is skipped.
- **End of month.** After day 30, `market()` returns `None`. The view has a final result and no further decision to offer.
- **Partial failure.** The villages advance sequentially using separate connections. An exception after the first step could leave them out of sync. Input validation covers expected errors. Atomic recovery for unexpected failures remains open.

## Class responsibilities

**UML class diagram.** This view focuses on the domain objects behind a duel. Multiplicities describe a normally initialised game. Read the arrow from `Duel` to `Village` as one duel retaining two distinct villages. Each village creates ten residents. The same ten names occur in both villages, with separate wallets and purchase histories.

![Duel owns a learner, two villages and its receipt history, and returns a market preview. Each village contains ten residents.](diagrams/duel-classes.svg)

[Edit the class diagram in draw.io](diagrams/duel-classes.drawio)

| Class | Responsibility | Why it has its own boundary |
| --- | --- | --- |
| [Duel](bakery.py) | Validate turns, coordinate the two markets and store paired receipts | Both sides follow one clock and one shock schedule. |
| [Village](village.py) | Resolve one economic day and save its evidence | Desktop playback and batch experiments share the same rules. |
| [Resident](village.py) | Hold cash, meals, hunger, energy and seller history | A purchase changes that person's future choices. |
| [PriceLearner](bakery.py) | Choose a posted price and accumulate observations | Its inputs are price and revenue. It has no need to inspect the player's wallet. |
| [Market and Receipt](bakery.py) | Frozen dataclasses for a preview and a completed result | The view can display the two time periods without mutating a live resident. |

The class diagram deliberately leaves out Tkinter widgets and database tables. [The study](STUDY.md#data) explains the storage model and includes a runnable query. [The daily flow](STUDY.md#one-sale) follows a single village after it receives a step.

## Decision record

### 01 / Rehearse the morning on copied residents

I needed to know what people could spend after work and rent. Yesterday's wallet balances would be stale. Repeating the calculation separately in the UI could introduce a second set of economic rules.

`Duel.market` copies each resident with `dataclasses.replace`, recreates the day's seeded random generator and calls `Village.prepare_market`. It passes a payment function that only changes the copied wallets. The real step passes `Village.pay`, which also writes to the ledger.

**Cost and risk.** We run the morning twice. The copies are shallow, so mutable fields such as `trust` and `memory` remain shared. The current morning logic leaves those fields alone. A future morning action that edits them in place could leak a preview into the real run.

### 02 / Give each competitor a separate village

I wanted to compare pricing policies under the same starting conditions. If both bakeries competed for one pool of customers, my price would affect the demand Theo observed. That would answer a different question about direct competition.

The duel constructs two villages using one seed. This doubles simulation work and leaves two databases to close. It also allows the isolation test to vary only the player's choices. Identical seeds establish common starting conditions. Later transactions can change the number of random draws.

### 03 / Keep decisions alongside payments

A ledger can prove that Nia received R45. It cannot explain why Theo lost the customer. The decision record captures eligible and rejected offers before a sale changes trust or stock. The inspector can then explain a loss without attempting to reconstruct past state.

The cost is duplicated data. The simulation retains the decisions in memory and serialises offers to SQLite. More buyers and sellers can drive the number of stored quotes up quadratically. A larger simulation would need a retention policy or selective tracing.

### 04 / Keep forecasting independent of competitive pricing

The player's benchmark rewards revenue. The shortage experiment penalises predicting too little three times as heavily as predicting too much. Combining those objectives immediately would make a change in outcomes difficult to explain.

The command-line experiment reads historical shortages and pays for optional production. The duel still chooses prices using UCB1. The limitation is visible in the product. Playing against Theo does not yet exercise the trained production policy.

![Previous shortage streaks enter SQLite and inform the next production order subject to Theo's cash reserve](diagrams/forecast-order.svg)

[Edit the forecasting flow in draw.io](diagrams/forecast-order.drawio) | [Check the calculation](STUDY.md#production)

## Traceability

The table connects each requirement to a concrete check. Run `python -m unittest -v` from the repository root. The last row is an open usability question.

| Requirement | Implementation | Evidence |
| --- | --- | --- |
| Viewing tomorrow must leave today unchanged | `Duel.market` | [test_preview_matches_the_market_without_trading](test_bakery.py) |
| A bad price must advance neither village | `Duel.play` | [test_invalid_prices_never_start_a_turn](test_bakery.py) |
| Changing my price must leave the other village independent | Separate `Village` objects | [test_player_price_cannot_change_other_village](test_bakery.py) |
| The inspector must agree with payments | `Village.step` and `pay` | [test_inspector_matches_ledger](test_village.py) |
| Learning must use completed days only | `examples` | [test_streak_uses_only_completed_days](test_theo_memory.py) |
| Baking must respect post-rent cash | `production_decision` | [test_charge_after_rent_and_add_to_market](test_production.py) |
| A new player can distinguish yesterday's receipt from today's price | [Duel view](bakery_view.py) | [UX-02](ENGINEERING_LOG.md) remains open. Observe a first-time player without coaching. |

## Editing the diagrams

Open any linked `.drawio` source from the [diagrams folder](diagrams) in draw.io. The shapes, labels and connectors are editable. Each matching SVG is a separate preview for GitHub. After changing the source, export the same filename as SVG with the dark page background and check the corresponding Markdown page.

[Return to Genesis](README.md)
