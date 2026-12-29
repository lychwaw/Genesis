"""Desktop challenge. The underlying sandbox remains paused and untouched."""
import tkinter as tk
from bakery import Duel, PRICES

BG, CARD, TEXT, MUTED = '#101c20', '#1b2c30', '#eff5e8', '#b3c9c2'
LIME, GOLD = '#bbee82', '#ffcc75'


def caption(parent, value, size=11, color=TEXT, bold=False, **opts):
    return tk.Label(parent, text=value, bg=parent['bg'], fg=color,
                    font=('Segoe UI', size, 'bold' if bold else 'normal'), **opts)


def action(parent, title, callback, color=CARD, width=10):
    return tk.Button(parent, text=title, command=callback, cursor='hand2',
                     bg=color, fg=TEXT if color == CARD else BG,
                     activebackground=GOLD, relief='flat', width=width, pady=6,
                     font=('Segoe UI', 11, 'bold'))


class BakeryWindow:
    def __init__(self, parent, seed):
        self.seed = seed
        self.game = Duel(seed)
        self.win = tk.Toplevel(parent, bg=BG)
        w = self.win
        w.title('Genesis   /   Bakery challenge')
        w.transient(parent)
        w.resizable(False, False)
        w.geometry(f'+{parent.winfo_rootx()+80}+{parent.winfo_rooty()+18}')
        body = tk.Frame(w, bg=BG)
        body.pack(padx=24, pady=17)
        head = tk.Frame(body, bg=BG)
        head.pack(fill='x')
        caption(head, 'YOU vs THEO', 19, LIME, True).pack(side='left')
        action(head, 'Exit', self.close, width=6).pack(side='right')
        action(head, 'Restart', self.reset).pack(side='right', padx=8)
        self.day = caption(head, '', 11, GOLD, True)
        self.day.pack(side='right', padx=10)
        caption(body, 'Same seed, separate villages. Beat Theo on bakery revenue. Watch who misses dinner.',
                11, MUTED).pack(anchor='w', pady=(4, 12))
        row = tk.Frame(body, bg=BG)
        row.pack()
        self.cards = []
        for i, (title, color) in enumerate([('YOUR BAKERY', LIME), ('THEO   /   LEARNING AGENT', GOLD)]):
            box = tk.Frame(row, bg=CARD, width=380, height=185)
            box.grid(row=0, column=i, padx=(0, 12) if i == 0 else 0)
            box.pack_propagate(False)
            caption(box, title, 10, color, True).pack(anchor='w', padx=15, pady=(10,0))
            total = caption(box, '', 20, color, True)
            detail = caption(box, '', 11, TEXT, True)
            missed = caption(box, '', 10, MUTED)
            speech = caption(box, '', 11, TEXT, wraplength=344, justify='left')
            for item in (total, detail, missed, speech):
                item.pack(anchor='w', padx=15, pady=2)
            self.cards.append((total, detail, missed, speech))
        self.plot = tk.Canvas(body, bg=BG, width=772, height=144, highlightthickness=0)
        self.plot.pack(pady=6)
        self.reason = caption(body, '', 10, MUTED)
        self.reason.pack(anchor='w')
        self.prompt = caption(body, '', 12, TEXT, True)
        self.prompt.pack(anchor='w', pady=(12,6))
        buttons = tk.Frame(body, bg=BG)
        buttons.pack(fill='x')
        self.buttons = []
        for p in PRICES:
            btn = action(buttons, f'R{p}', lambda price=p:self.play(price), LIME, 9)
            btn.pack(side='left', padx=(0,8))
            self.buttons.append(btn)
        self.auto = action(buttons, 'Hold price to end', self.finish, GOLD, 20)
        self.auto.pack(side='right')
        caption(body, 'Day 1 is setup. Drought hits both villages on days 10–14. Dialogue summarises recorded offers.',
                10, MUTED).pack(anchor='w', pady=(10,0))
        w.protocol('WM_DELETE_WINDOW', self.close)
        w.bind('<Escape>', lambda e:self.close())
        w.grab_set()
        self.render()

    def play(self, price):
        self.game.play(price)
        self.render()

    def finish(self):
        price = self.game.rounds[-1][0].price
        while self.game.player.day < 30:
            self.game.play(price)
        self.render()

    def close(self):
        self.game.close()
        self.win.destroy()

    def reset(self):
        self.game.close()
        self.game = Duel(self.seed)
        self.render()

    def render(self):
        rounds = self.game.rounds
        day = self.game.player.day
        done = day == 30
        self.day.config(text=f'SEED {self.seed}   /   DAY {day} OF 30')
        curves = [[0], [0]]
        for pair in rounds:
            for i in (0, 1):
                curves[i].append(curves[i][-1] + pair[i].revenue)
        for i,(total,detail,missed,speech) in enumerate(self.cards):
            r = rounds[-1][i] if rounds else None
            total.config(text=f'R{curves[i][-1]:,}')
            detail.config(text=f'R{r.price} per loaf    /    Sold {r.sold}    /    +R{r.revenue}' if r else 'Opening tomorrow')
            missed.config(text=f'Village meals missed so far   {r.missed if r else 0}')
            speech.config(text=f'{r.exchange[0]}   “{r.exchange[1]}”' if r else
                          ['You set the price before buyers arrive.', 'Theo only learns from his own sales.'][i])
        c = self.plot
        c.delete('all')
        high = max(100, curves[0][-1], curves[1][-1])
        def x(index):
            return 62 + 24*index
        c.create_rectangle(x(9)-12, 18, x(13)+12, 122, fill='#43392e', outline='')
        for level in (0, 0.5, 1):
            y = 122 - level*96
            c.create_line(62,y,758,y,fill='#354647')
            c.create_text(54,y,text=f'R{high*level:.0f}',fill=MUTED,anchor='e')
        c.create_text(x(11),9,text='DROUGHT',fill=GOLD)
        for tick in [1,5,10,15,20,25,30]:
            c.create_text(x(tick-1),134,text=str(tick),fill=MUTED)
        for curve,color,width in zip(curves,[LIME,GOLD],[4,2]):
            points = [(x(i),122-96*v/high) for i,v in enumerate(curve)]
            if len(points)>1:
                c.create_line(*points,fill=color,width=width)
            a,b = points[-1]
            c.create_oval(a-3,b-3,a+3,b+3,fill=color,outline='')
        self.reason.config(text='Theo   /   '+(rounds[-1][2] if rounds else 'Explores five prices, then balances revenue against uncertainty.'))
        if done:
            diff = curves[0][-1]-curves[1][-1]
            result = 'Revenue tied' if not diff else ('You won' if diff>0 else 'Theo won') + f' by R{abs(diff):,}'
            self.prompt.config(text=result+'    /    Restart to try a different strategy.')
        else:
            warn = '   •   Drought' if 10<=day+1<=14 else ''
            self.prompt.config(text=f'Day {day+1}{warn}    /    What will you charge for one loaf?')
        for b in self.buttons:
            b.config(state='disabled' if done else 'normal')
        self.auto.config(state='normal' if rounds and not done else 'disabled')
