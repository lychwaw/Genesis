# Genesis development log

[Back to the project](README.md)

## 29 December 2026 | I beat Theo by R25 and still had no idea what half the screen meant

I started off button-mashing. I knew I was supposed to make more money than Theo, but I had no idea why I'd charge R55 for a loaf one day and R35 the next.

Here's how my first win ended on seed 42.

| Day 30 | My bakery | Theo's bakery |
| --- | ---: | ---: |
| Total revenue | R1,510 | R1,485 |
| Meals missed across the village | 39 | 37 |
| Final price per loaf | R35 | R35 |
| Loaves sold on the last day | 3 of 3 | 3 of 3 |

I was happy with the R25 until I noticed my village had missed two more meals. Did my pricing have anything to do with that? I only saved the final screen, so I can't replay the whole month to check. Next time I want to keep a record of each day's price.

### UX-01 | What am I supposed to base my price on?

In the [first version](https://github.com/lychwaw/Genesis/commit/ae5588d), I could see how much I'd sold after picking a price. What I wanted to know *before* picking one was how much people could spend and what the other bakeries were charging.

The [morning market update](https://github.com/lychwaw/Genesis/commit/e846252) added that information. It works out the morning's stock and budgets on copies of the residents so checking the market doesn't charge anyone rent twice or advance the game.

One example made the distinction click for me. On day 2 of seed 42, all five shoppers can afford R55. If I charge R55, I sell zero loaves. Zola and Nia are both asking R45.

### UX-02 | Now there's too much to read (open)

Even after I won, I had to ask what "Bid range" and "Rival ask avg" meant. I was reading yesterday's sales, today's market conditions and an explanation of how Theo learns, all while trying to pick one number.

Here's what I'd try next.

- Put today's price buttons next to the cheapest competing offer.
- Replace "Bid range" with "Customer budgets" and "5 of 5" with "5 shoppers can afford this".
- Give yesterday's results their own space and let me open Theo's stats when I'm curious.

I'd like to watch someone play a round without explaining the screen first. If they can tell which day they're pricing for and why five shoppers might buy nothing, that's a good sign.

### Setup-01 | Desktop launch (fixed)

The first launch failed because the app couldn't create a folder in the home directory. It now stores the database in GenesisLab beside the launcher. That worked in the project folder, though the folder still needs to be writable.

---

I used Codex to implement the market preview, write the tests and help draft these notes. My part in this session was playing through the month, spotting where the pricing screen lost me and working out what information I needed to make a decision.
