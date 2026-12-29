"""Project Genesis desktop viewer. Run with python main.py."""
import tkinter as tk
from pathlib import Path
from random import Random
import time, sys, zipfile, base64, os
from village import Village

BG, PANEL, LINE, FG, MUTED, GREEN, GOLD = '#101c20','#1b2c30','#304448','#eff5e8','#a7bdb8','#bbee82','#ffcc75'
COLORS=['#f4ad44','#f16c58','#9d87ef','#41af99','#e789bb','#65afe8','#fbdc66','#d4704f','#87d462','#ae85cc']
SKINS=['#914e35','#f1ad70','#cf8055','#79402d','#ad6341','#ebad80','#f0be8e','#89462e','#aa633a','#ec9f60']
def label(parent,text='',size=11,color=FG,bold=False,**kw):
    return tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=('Segoe UI',size,'bold' if bold else 'normal'),**kw)
def button(parent,text,cmd,bright=False):
    return tk.Button(parent,text=text,command=cmd,relief='flat',bd=0,cursor='hand2',
                     font=('Segoe UI',10,'bold'),padx=12,pady=6,
                     bg=GREEN if bright else LINE,fg=BG if bright else FG,
                     activebackground=GOLD,activeforeground=BG)
def frame(parent,bg=BG):
    return tk.Frame(parent,bg=bg)
def load_art():
    if zipfile.is_zipfile(sys.argv[0]):
        with zipfile.ZipFile(sys.argv[0]) as z:
            return tk.PhotoImage(data=base64.b64encode(z.read('village.png')))
    return tk.PhotoImage(file=str(Path(__file__).with_name('village.png')))

class App:
    def __init__(self,root,path):
        self.root,self.path=root,path
        root.tk.call('tk','scaling',1.25)
        root.title('Project Genesis   /   Village lab')
        root.configure(bg=BG)
        root.resizable(False,False)
        self.live=False
        self.speed=1
        self.selected=0
        self.adapt=tk.BooleanVar()
        self.seed=tk.IntVar(value=42)
        wrap=frame(root)
        wrap.pack(padx=20,pady=14)
        head=frame(wrap)
        head.pack(fill='x',pady=(0,12))
        label(head,'GENESIS',20,GREEN,True).pack(side='left')
        label(head,'   /   Village lab   /   Rule-based agents',11,MUTED).pack(side='left')
        for txt,cmd in [('New seed',self.new),('Restart',self.reset)]:
            button(head,txt,cmd).pack(side='right',padx=4)
        self.duel=button(head,'You vs Theo',self.open_bakery,True)
        self.duel.pack(side='right',padx=6)
        self.seedtext=label(head,'',10,MUTED)
        self.seedtext.pack(side='right',padx=10)
        self.mode=tk.Checkbutton(head,text='Adaptive prices',variable=self.adapt,bg=BG,fg=FG,
            selectcolor=LINE,activebackground=BG,activeforeground=GREEN,font=('Segoe UI',10))
        self.mode.pack(side='right',padx=8)
        mid=frame(wrap); mid.pack()
        left=frame(mid);left.pack(side='left')
        self.map=tk.Canvas(left,width=800,height=480,highlightthickness=0)
        self.map.pack()
        self.art=load_art().zoom(2)
        self.map.create_image(0,0,image=self.art,anchor='nw')
        self.map.bind('<Button-1>',self.pick)
        controls=frame(left,PANEL);controls.pack(fill='x')
        self.day=label(controls,'',12,FG,True);self.day.pack(side='left',padx=12)
        self.play=button(controls,'Play',self.toggle,True);self.play.pack(side='left',pady=8,padx=4)
        self.next=button(controls,'+1 day',self.advance); self.next.pack(side='left',padx=3)
        self.fast=button(controls,'1x',self.accelerate);self.fast.pack(side='left',padx=3)
        self.inspect=button(controls,'Inspect trades',self.inspect_trades)
        self.inspect.pack(side='left',padx=6)
        self.shocks=[]
        for title,key in [('Lottery +R10k','Windfall'),('5-day drought','Drought')]:
            b=button(controls,title,lambda k=key:self.advance(k));b.pack(side='right',padx=5)
            self.shocks.append(b)
        side=frame(mid,PANEL);side.pack(side='left',padx=(14,0),fill='both')
        side.configure(width=298,height=530);side.pack_propagate(False)
        pad=frame(side,PANEL);pad.pack(fill='both',expand=True,padx=16,pady=10)
        self.person=tk.StringVar()
        self.menu=tk.OptionMenu(pad,self.person,*['Resident'],command=self.select)
        self.menu.config(bg=LINE,fg=FG,highlightthickness=0,bd=0,anchor='w',font=('Segoe UI',13,'bold'),activebackground=GREEN)
        self.menu.pack(fill='x')
        self.job=label(pad,'',11,GOLD,True);self.job.pack(anchor='w',pady=(4,8))
        self.money=label(pad,'',16,FG,True);self.money.pack(anchor='w')
        self.trade=label(pad,'',10,MUTED);self.trade.pack(anchor='w')
        self.bars=[]
        for key,color in [('Energy',GREEN),('Hunger',GOLD)]:
            t=label(pad,key,10,FG,True);t.pack(anchor='w',pady=(6,2))
            bar=tk.Canvas(pad,bg=LINE,height=6,width=256,highlightthickness=0);bar.pack(anchor='w')
            self.bars.append((t,bar,key,color))
        self.choice=label(pad,'',11,GREEN,True);self.choice.pack(anchor='w',pady=(10,2))
        self.why=label(pad,'',10,FG,wraplength=253,justify='left');self.why.pack(anchor='w')
        label(pad,'MEMORIES',9,MUTED,True).pack(anchor='w',pady=(10,3))
        self.mem=tk.Listbox(pad,bg=PANEL,fg=FG,bd=0,highlightthickness=0,font=('Segoe UI',10),height=6)
        self.mem.pack(fill='both',expand=True)
        bottom=frame(wrap);bottom.pack(fill='x',pady=(10,0))
        self.stats=label(bottom,'',11,GREEN,True);self.stats.pack(anchor='w')
        self.log=tk.Listbox(bottom,height=3,font=('Consolas',10),bg=BG,fg=FG,highlightthickness=0,bd=0)
        self.log.pack(fill='x',pady=(4,0))
        self.reset()
        self.tick()

    def open_bakery(self):
        from bakery_view import BakeryWindow
        if self.live:
            self.toggle()
        self.bakery = BakeryWindow(self.root, self.seed.get())

    def new(self):
        self.seed.set(self.seed.get()+1)
        self.reset()

    def reset(self):
        self.live=False
        if hasattr(self,'v'): self.v.db.close()
        self.v=Village(self.seed.get(),self.path,self.adapt.get())
        self.seedtext.config(text=f'Seed {self.v.seed}')
        self.mode.config(state='normal')
        self.play.config(text='Play')
        menu=self.menu['menu'];menu.delete(0,'end')
        for p in self.v.people:
            menu.add_command(label=p.name,command=lambda n=p.name:self.select(n))
        self.log.delete(0,'end')
        self.pos=[[100,192],[222,282],[355,177],[486,181],[678,187],[117,310],[336,308],[489,297],[692,305],[421,264]]
        self.targets=[p[:] for p in self.pos]
        self.route=[[] for _ in self.pos]
        self.refresh()

    def select(self,name):
        self.selected=next(i for i,p in enumerate(self.v.people) if p.name==name)
        self.detail()

    def pick(self,e):
        dist,i=min(((x-e.x)**2+(y-22-e.y)**2,i) for i,(x,y) in enumerate(self.pos))
        if dist<1600:
            self.select(self.v.people[i].name)

    def detail(self):
        p=self.v.people[self.selected]
        self.person.set(p.name)
        self.job.config(text=p.job+'   /   '+p.trait)
        self.money.config(text=f'R{p.cash:,}   ·   {p.meals} meal'+('s' if p.meals!=1 else ''))
        self.trade.config(text=f'Missed {p.missed}   /   Sold {p.sales}   /   Floor R{p.floor}')
        for t,bar,key,color in self.bars:
            val=getattr(p,key.lower());t.config(text=f'{key}    {val}%')
            bar.delete('all');bar.create_rectangle(0,0,2.56*val,6,fill=color,outline='')
        self.choice.config(text=p.action)
        note = f'  Next discount R{p.discount}.' if self.v.adaptive else ''
        self.why.config(text=p.reason+note)
        self.mem.delete(0,'end')
        for m in p.memory or ['No trades yet.']: self.mem.insert('end',m)

    def refresh(self):
        v=self.v
        self.inspect.config(state='normal' if v.decisions else 'disabled')
        self.day.config(text=f'Day {v.day:02} / 30')
        self.detail()
        for msg in reversed(v.events): self.log.insert(0,f'D{v.day:02}   {msg}')
        self.log.yview_moveto(0)
        self.stats.config(text=f'{"FINAL" if v.day==30 else "VILLAGE"}    /    R{sum(p.cash for p in v.people):,} in wallets     ·     {sum(p.meals for p in v.people)} meals stored     ·     {sum(p.missed for p in v.people)} meals missed     ·     {v.dry} drought days left')
        for b in [self.next,*self.shocks]: b.config(state='disabled' if v.day==30 else 'normal')
        if v.day==30:
            self.live=False;self.play.config(text='Run again')

    def inspect_trades(self):
        if not self.v.decisions:
            return
        if self.live:
            self.toggle()
        self.viewer = TradeViewer(self.root,self.v.decisions)

    def advance(self,shock=''):
        if self.v.day==0:
            self.v.adaptive=self.adapt.get()
            self.v.db.execute('UPDATE runs SET adaptive=? WHERE id=?',(self.v.adaptive,self.v.run))
        self.mode.config(state='disabled')
        if not self.v.step(shock,self.selected): return
        self.last=time.monotonic()
        rng=Random(self.v.seed+self.v.day)
        rng.shuffle(self.targets)
        # Cross the river at the bridge, even when the simulation is sped up.
        for i,((x,y),(a,b)) in enumerate(zip(self.pos,self.targets)):
            self.route[i]=[(x,248),(a,248),(a,b)]
        self.refresh()

    def accelerate(self):
        self.speed={1:2,2:5,5:1}[self.speed];self.fast.config(text=f'{self.speed}x')

    def toggle(self):
        if self.v.day==30:self.reset()
        self.live=not self.live
        self.play.config(text='Pause' if self.live else 'Play')
        if self.live:self.advance()

    def tick(self):
        now=time.monotonic()
        if self.live and now-self.last>2.4/self.speed:self.advance()
        c=self.map;c.delete('sprite')
        for i,(x,y) in enumerate(self.pos):
            route=self.route[i]
            if route and route[0]==(x,y):
                route.pop(0)
            a,b=route[0] if route else self.targets[i]
            pace=8*self.speed
            x+=max(-pace,min(pace,a-x));y+=max(-pace,min(pace,b-y))
            self.pos[i]=[x,y]
            def rect(dx,dy,w,h,col):
                c.create_rectangle(x+dx,y+dy,x+dx+w,y+dy+h,fill=col,outline='',tags='sprite')
            ink='#283132'
            c.create_oval(x-14,y-5,x+14,y+4,fill='#608650',outline=GOLD if i==self.selected else '',width=2,tags='sprite')
            stride=3 if (a!=x or b!=y) and int(now*6)%2 else 0
            rect(-8,-9,6,10-stride,ink);rect(2,-9,6,7+stride,ink)
            rect(-10,-21,20,14,ink);rect(-8,-20,16,11,COLORS[i])
            rect(-12,-16,4,6,SKINS[i]);rect(8,-16,4,6,SKINS[i])
            rect(-11,-35,22,17,ink);rect(-9,-31,18,11,SKINS[i])
            for dx in [-5,4]:rect(dx,-28,2,4,ink)
            rect(-9,-37,18,6,ink)
            if i%3==0:rect(-13,-34,26,4,COLORS[i]);rect(-8,-40,16,6,COLORS[i])
            if i%3==1:rect(-11,-37,6,12,ink);rect(-7,-40,12,5,ink)
            if i%3==2:rect(-6,-42,12,7,ink)
            p=self.v.people[i]
            rect(-24,-62,48,18,GOLD if i==self.selected else ink)
            c.create_text(x,y-53,text=p.name,fill=ink if i==self.selected else FG,font=('Segoe UI',9,'bold'),tags='sprite')
        self.root.after(40,self.tick)

class TradeViewer:
    """Review the market as each buyer saw it, including failed purchases."""
    def __init__(self,root,decisions):
        self.decisions=decisions
        self.index=len(decisions)-1
        win=self.window=tk.Toplevel(root,bg=BG)
        win.title('Genesis   /   Trade inspector')
        win.transient(root)
        win.resizable(False,False)
        win.geometry(f'+{root.winfo_rootx()+90}+{root.winfo_rooty()+90}')
        nav=frame(win)
        nav.pack(fill='x',padx=20,pady=14)
        self.count=label(nav,'',11,MUTED,True)
        self.count.pack(side='left')
        button(nav,'Close',win.destroy).pack(side='right')
        self.next=button(nav,'Next',lambda:self.show(self.index+1))
        self.prev=button(nav,'Previous',lambda:self.show(self.index-1))
        for btn in (self.next,self.prev):
            btn.pack(side='right',padx=4)
        button(nav,'First',lambda:self.show(0)).pack(side='right',padx=4)
        self.title=label(win,'',17,GREEN,True)
        self.title.pack(anchor='w',padx=20)
        self.grid=frame(win,PANEL)
        self.grid.pack(padx=20,pady=12,fill='x')
        self.note=label(win,'',11,FG,wraplength=670,justify='left')
        self.note.pack(anchor='w',padx=20,pady=(0,8))
        label(win,'Lowest score wins. Trust lowers the score, but the buyer pays the agreed price.',
              10,MUTED).pack(anchor='w',padx=20,pady=(0,16))
        win.bind('<Left>',lambda e:self.show(self.index-1))
        win.bind('<Right>',lambda e:self.show(self.index+1))
        win.bind('<Escape>',lambda e:win.destroy())
        self.show(self.index)
        win.grab_set()
        win.focus_set()

    def show(self,index):
        if not 0<=index<len(self.decisions):
            return
        self.index=index
        trade=self.decisions[index]
        self.prev.config(state='normal' if index else 'disabled')
        self.next.config(state='normal' if index+1<len(self.decisions) else 'disabled')
        self.count.config(text=f"DAY {trade['day']:02}     /     BUYER {index+1} OF {len(self.decisions)}")
        self.title.config(text=f"{trade['buyer']} offered up to R{trade['bid']}")
        for widget in self.grid.winfo_children():
            widget.destroy()

        def row(n,values,color):
            for col,(value,width) in enumerate(zip(values,[10,7,8,8,8,8,15])):
                cell=label(self.grid,str(value),10,color,True,width=width,anchor='w')
                cell.grid(row=n,column=col,padx=5,pady=6)

        row(0,['Seller','Ask','Floor','Price','Trust','Score','Result'],MUTED)
        offers=trade['offers']
        winner=next((o for o in offers if o['name']==trade['winner']),None)
        message='No one had a spare meal.' if not offers else 'Every seller required more than the bid.'
        if winner:
            ties=sum(o['score']==winner['score'] for o in offers)
            message=f"{winner['name']} sold a meal for R{winner['price']}. "
            message+=f'{ties} sellers tied for best score. A seeded random draw picked the winner.' if ties>1 else 'This seller had the lowest score.'
        for n,o in enumerate(offers,1):
            if o is winner:
                result,color='Sold',GREEN
            elif o['score'] is None:
                result,color='Bid too low',GOLD
            elif o['score']==winner['score']:
                result,color='Lost tie',FG
            else:
                result,color='Higher score',FG
            row(n,[o['name'],f"R{o['ask']}",f"R{o['floor']}",
                   '-' if o['price'] is None else f"R{o['price']}",o['bonus'],
                   '-' if o['score'] is None else o['score'],result],color)
        self.note.config(text=message)

if __name__=='__main__':
    root=tk.Tk()
    folder=Path(sys.argv[0]).resolve().parent/'GenesisLab'
    folder.mkdir(exist_ok=True)
    app=App(root,str(folder/'village.sqlite'))
    if '--bakery' in sys.argv:
        root.after(150, app.open_bakery)
    root.mainloop()
