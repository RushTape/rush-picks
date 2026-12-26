import json,os
from datetime import date,timedelta
from .elo import Elo
from . import picks
TEAMS=[("BOS","NYK"),("DEN","LAL"),("MIL","PHI"),("OKC","DAL"),("MIA","CHI"),("GSW","PHX"),("MIN","HOU"),("CLE","ATL")]
def run(site="site"):
    e=Elo();d0=date(2026,12,1)
    for i,(h,a) in enumerate(TEAMS):
        for k in range(10):
            s=(i*7+k*3)%11-3
            e.update(h,a,110+s,108-(i%3),d0+timedelta(days=3*k+i%2))
    today=date(2026,12,26);mk=[]
    for i,(h,a) in enumerate(TEAMS):
        ph=e.predict(h,a,today)
        if i%3==2:ph=min(.9,ph+.06)
        dh=round(1/(ph*0.93+0.035),2);da=round(1/((1-ph)*0.93+0.035),2)
        mk.append(dict(event=str(i),commence=f"2026-12-27T{(0+i)%24:02d}:30:00Z",home=h,away=a,books=[("DraftKings",dh,da),("FanDuel",round(dh*1.02,2),round(da*0.99,2))]))
    rows=picks.make_picks(e,mk,today,0.4,0.02,holds={"CLE":"Donovan Mitchell status unclear"},max_gap=0.5)
    for r in rows:r["demo"]=True
    picks.export_site(rows,os.path.join(site,"picks.json"),os.path.join(site,"..","data","notes.json"),"demo")
    with open(os.path.join(site,"picks.json")) as fh:o=json.load(fh)
    o["demo"]=True;picks._atomic(os.path.join(site,"picks.json"),o)
    picks._atomic(os.path.join(site,"record.json"),dict(wins=14,losses=8,hit_rate=14/22,graded=22,units=4.3,demo=True))
    hist=[dict(date=f"2026-12-{25-i:02d}",game=f"{TEAMS[i][1]} @ {TEAMS[i][0]}",pick=TEAMS[i][0],price=round(1.7+i*.05,2),p=.62,tier="Strong" if i%3 else "Lean",favorite=True,result=["W","L","W","W","L","W","W","Pending"][i]) for i in range(8)]
    picks._atomic(os.path.join(site,"history.json"),dict(demo=True,rows=hist))
    picks._atomic(os.path.join(site,"config.json"),dict(env="dev",stale_hours=1e9))
    return rows
