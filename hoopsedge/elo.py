import math,json
from collections import defaultdict
BASE=1500.0
class Elo:
    def __init__(self,k=20.0,home=100.0,b2b=40.0,regress=0.25):
        self.k=k;self.home=home;self.b2b=b2b;self.regress=regress
        self.r=defaultdict(lambda:BASE);self.last={};self.n=0;self.form=defaultdict(list);self.through=None
    def _diff(self,h,a,h_rest,a_rest):
        d=self.r[h]-self.r[a]+self.home
        if h_rest is not None and h_rest<=1:d-=self.b2b
        if a_rest is not None and a_rest<=1:d+=self.b2b
        return d
    def rest_days(self,team,date):
        p=self.last.get(team)
        return None if p is None else (date-p).days
    def predict(self,h,a,date=None):
        hr=self.rest_days(h,date) if date else None
        ar=self.rest_days(a,date) if date else None
        return 1/(1+10**(-self._diff(h,a,hr,ar)/400))
    def update(self,h,a,hpts,apts,date):
        p=self.predict(h,a,date)
        mov=hpts-apts;win=1.0 if mov>0 else 0.0
        d=self._diff(h,a,self.rest_days(h,date),self.rest_days(a,date))
        w=mov>0
        mult=((abs(mov)+3)**0.8)/(7.5+0.006*(d if w else -d))
        delta=self.k*mult*(win-p)
        self.r[h]+=delta;self.r[a]-=delta
        self.last[h]=date;self.last[a]=date;self.n+=1
        self.form[h]=(self.form[h]+[mov])[-10:];self.form[a]=(self.form[a]+[-mov])[-10:]
        return p
    def recent(self,t):
        f=self.form.get(t,[])
        return (sum(1 for m in f if m>0),len(f),(sum(f)/len(f) if f else 0.0))
    def explain(self,h,a,date=None):
        return dict(gap=self.r[h]-self.r[a],hr=self.rest_days(h,date) if date else None,ar=self.rest_days(a,date) if date else None,
            hform=self.recent(h),aform=self.recent(a))
    def latest(self):
        return max(self.last.values()) if self.last else None
    def apply_games(self,games):
        """Apply only games newer than anything already seen. Safe to run daily."""
        cut=self.latest();n=0;cur=None
        for g in sorted(games,key=lambda r:(r["date"],r["id"])):
            if cut and g["date"]<=cut:continue
            if cur and g["season"]!=cur:self.new_season()
            cur=g["season"];self.update(g["home"],g["away"],g["hpts"],g["apts"],g["date"]);n+=1
        return n
    def new_season(self):
        for t in list(self.r):self.r[t]=BASE+(self.r[t]-BASE)*(1-self.regress)
    def save(self,path):
        with open(path,"w") as fh:json.dump({"r":dict(self.r),"last":{t:d.isoformat() for t,d in self.last.items()},"n":self.n,"form":{t:v for t,v in self.form.items()},"through":self.through.isoformat() if self.through else None},fh)
    @classmethod
    def load(cls,path,**kw):
        from datetime import date
        o=cls(**kw)
        with open(path) as fh:d=json.load(fh)
        o.r.update(d["r"]);o.last={t:date.fromisoformat(s) for t,s in d["last"].items()};o.n=d["n"];o.form.update(d.get("form",{}))
        if d.get("through"):o.through=date.fromisoformat(d["through"])
        return o
