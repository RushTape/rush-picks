import csv,json,os,uuid
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
ET=ZoneInfo("America/New_York")
def et_date(commence):
    return datetime.fromisoformat(commence.replace("Z","+00:00")).astimezone(ET).date()
from . import odds
FIELDS=["tier","favorite","pick_id","logged_at_utc","commence_utc","home","away","side","model_p","market_p","final_p","price","book","edge","min_edge"]
RES=["pick_id","graded_at_utc","winner","hit"]
def reasons(elo,home,away,side,date,pm,pmk,pf,price,book,edge):
    x=elo.explain(home,away,date);me,opp=(home,away) if side=="HOME" else (away,home)
    sgn=1 if side=="HOME" else -1;out=[]
    gap=x["gap"]*sgn
    out.append(f"{me} rates {abs(gap):.0f} Elo points {'above' if gap>0 else 'below'} {opp} on power ratings"+(" and gets home court." if side=="HOME" else ", but the market is pricing them too low."))
    f1,f2=(x["hform"],x["aform"]) if side=="HOME" else (x["aform"],x["hform"])
    if f1[1]>=5 and f2[1]>=5:out.append(f"Recent form: {me} {f1[0]}-{f1[1]-f1[0]} in their last {f1[1]} (avg {f1[2]:+.1f}); {opp} {f2[0]}-{f2[1]-f2[0]} (avg {f2[2]:+.1f}).")
    my_rest,opp_rest=((x["hr"],x["ar"]) if side=="HOME" else (x["ar"],x["hr"]))
    if opp_rest is not None and opp_rest<=1 and not (my_rest is not None and my_rest<=1):out.append(f"{opp} is on the second night of a back-to-back.")
    if my_rest is not None and my_rest<=1 and not (opp_rest is not None and opp_rest<=1):out.append(f"Caution: {me} is on a back-to-back.")
    mp=pm if side=="HOME" else 1-pm
    if pmk is not None:
        kp=pmk if side=="HOME" else 1-pmk
        out.append(f"We have {me} at {mp*100:.0f}% to win. The market average is {kp*100:.0f}%.")
    out.append(f"Best price: {price:.2f} at {book}, a {edge*100:+.1f}% edge on our blended number.")
    return out
def injury_notes(inj,home,away,side):
    out=[]
    for t,lab in ((home if side=="HOME" else away,"pick"),(away if side=="HOME" else home,"opp")):
        outs=[x["player"] for x in inj.get(t,[]) if x.get("status","").lower()=="out"]
        qs=[x["player"] for x in inj.get(t,[]) if x.get("status","").lower() in ("day-to-day","questionable","doubtful")]
        if outs:out.append(("Injury watch: " if lab=="pick" else "Opponent injuries: ")+f"{t} listed out: "+", ".join(outs[:4])+(f" (+{len(outs)-4} more)" if len(outs)>4 else "")+(". Our number does not adjust for this yet." if lab=="pick" else "."))
        elif qs and lab=="pick":out.append(f"Status watch: {', '.join(qs[:3])} questionable for {t}. Check before tip-off.")
    return out
def make_picks(elo,mkt,date,w_model=0.3,min_edge=0.03,max_picks=6,min_picks=2,injuries=None,holds=None,max_gap=0.15):
    holds=holds or {};out=[]
    for g in mkt:
        pm=elo.predict(g["home"],g["away"],date)
        pmk=odds.consensus([(h,a) for _,h,a in g["books"]])
        pf=odds.blend(pm,pmk,w_model)
        best_h=max(g["books"],key=lambda b:b[1]);best_a=max(g["books"],key=lambda b:b[2])
        eh=odds.edge(pf,best_h[1]);ea=odds.edge(1-pf,best_a[2])
        side,p,price,book,e=(("HOME",pf,best_h[1],best_h[0],eh) if eh>=ea else ("AWAY",1-pf,best_a[2],best_a[0],ea))
        out.append(dict(commence_utc=g["commence"],home=g["home"],away=g["away"],side=side,
            model_p=round(pm,4),market_p=None if pmk is None else round(pmk,4),final_p=round(pf,4),
            price=price,book=book,edge=round(e,4),min_edge=min_edge,flagged=e>=min_edge,
            reasons=reasons(elo,g["home"],g["away"],side,date,pm,pmk,pf,price,book,e)))
    for r in out:
        if r["market_p"] is not None and abs(r["model_p"]-r["market_p"])>max_gap:
            r["why_not"]=f"Our model and the market are {abs(r['model_p']-r['market_p'])*100:.0f} points apart. That usually means news our model has not seen, so we pass."
    held=[r for r in out if holds.get(r["home"]) or holds.get(r["away"]) or r.get("why_not","").startswith("Our model and the market")]
    out=[r for r in out if r not in held]
    out.sort(key=lambda r:-r["edge"])
    n=min(max_picks,len(out))
    for r in held:
        note=holds.get(r["home"]) or holds.get(r["away"])
        r.update(flagged=False,tier="Hold",favorite=r["price"]<2.0,why_not=("Sitting this one out: "+note) if note else r["why_not"])
    for i,r in enumerate(out):
        r["flagged"]=i<n;r["tier"]="Strong" if r["edge"]>=min_edge else "Lean";r["favorite"]=r["price"]<2.0
        if injuries:r["reasons"]+=injury_notes(injuries,r["home"],r["away"],r["side"])
        if not r["flagged"]:r["why_not"]=f"Not in the top {max_picks} by edge today ({r['edge']*100:+.1f}%)."
        if r["flagged"] and r["tier"]=="Lean":r["reasons"].append("Lean pick: the edge is small, so this is a lower-confidence play than the strong ones.")
    return out+held
def log_picks(rows,path="data/picks_log.csv",now=None):
    """Append-only. Skips games already logged and games that have already started."""
    os.makedirs(os.path.dirname(path),exist_ok=True)
    now=now or datetime.now(timezone.utc);seen=set()
    if os.path.exists(path):
        with open(path) as fh:seen={(r["home"],r["away"],r["commence_utc"]) for r in csv.DictReader(fh)}
    new=not os.path.exists(path);stamp=now.isoformat(timespec="seconds");ids=[]
    with open(path,"a",newline="") as fh:
        w=csv.DictWriter(fh,FIELDS)
        if new:w.writeheader()
        for r in rows:
            if not r["flagged"]:continue
            if (r["home"],r["away"],r["commence_utc"]) in seen:continue
            if datetime.fromisoformat(r["commence_utc"].replace("Z","+00:00"))<=now:continue
            rid=uuid.uuid4().hex[:10];ids.append(rid)
            w.writerow({**{k:r[k] for k in FIELDS if k in r},"pick_id":rid,"logged_at_utc":stamp})
    return ids
def grade(results,path="data/picks_log.csv",res_path="data/results.csv"):
    """results: {(home,away,ET game date iso): (hpts,apts)}; appends only, never edits picks."""
    if not os.path.exists(path):return 0
    done=set()
    if os.path.exists(res_path):
        with open(res_path) as fh:done={r["pick_id"] for r in csv.DictReader(fh)}
    new=not os.path.exists(res_path);n=0;now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(res_path,"a",newline="") as fh:
        w=csv.DictWriter(fh,RES)
        if new:w.writeheader()
        with open(path) as src:logged=list(csv.DictReader(src))
        for r in logged:
            if r["pick_id"] in done:continue
            res=results.get((r["home"],r["away"],et_date(r["commence_utc"]).isoformat()))
            if not res:continue
            win="HOME" if res[0]>res[1] else "AWAY"
            w.writerow(dict(pick_id=r["pick_id"],graded_at_utc=now,winner=win,hit=int(win==r["side"])));n+=1
    return n
def report(path="data/picks_log.csv",res_path="data/results.csv",close_path="data/closing.csv"):
    from . import metrics
    if not os.path.exists(path):return dict(picks=0,graded=0)
    with open(path) as fh:P={r["pick_id"]:r for r in csv.DictReader(fh)}
    R=[]
    if os.path.exists(res_path):
        with open(res_path) as fh:R=list(csv.DictReader(fh))
    ps,ys,profit=[],[],0.0
    for r in R:
        p=P[r["pick_id"]];fp=float(p["final_p"])
        ps.append(fp if p["side"]=="HOME" else 1-fp);ys.append(int(r["hit"]))
        profit+=(float(p["price"])-1) if int(r["hit"]) else -1
    if not ys:return dict(picks=len(P),graded=0)
    by={}
    for r in R:
        t=P[r["pick_id"]].get("tier","Strong");b=by.setdefault(t,[0,0]);b[0]+=int(r["hit"]);b[1]+=1
    return dict(clv=clv_summary(close_path),by_tier={t:f"{w}-{n-w}" for t,(w,n) in by.items()},picks=len(P),graded=len(ys),hit_rate=round(sum(ys)/len(ys),4),avg_predicted=round(sum(ps)/len(ps),4),
        brier=round(metrics.brier(ps,ys),4),logloss=round(metrics.logloss(ps,ys),4),
        flat_1u_profit=round(profit,2),roi=round(profit/len(ys),4))
def _atomic(path,obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w") as fh:json.dump(obj,fh)
    os.replace(tmp,path)
def export_site(rows,path="site/picks.json",notes_path="data/notes.json",for_date=None):
    try:
        with open(notes_path) as fh:notes=json.load(fh)
    except (OSError,ValueError):notes={}
    out=[]
    for r in rows:
        r=dict(r);r["note"]=notes.get(r["away"]+"-"+r["home"],"");out.append(r)
    shown=sorted([r for r in out if r.get("flagged")],key=lambda r:-r["edge"])
    skipped=[dict(home=r["home"],away=r["away"],why_not=r.get("why_not","")) for r in out if not r.get("flagged")]
    _atomic(path,dict(generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),for_date=str(for_date or ""),picks=shown,skipped=skipped))
def export_history(path,log,res,limit=200):
    if not os.path.exists(log):_atomic(path,[]);return 0
    with open(log) as fh:L=list(csv.DictReader(fh))
    R={}
    if os.path.exists(res):
        with open(res) as fh:R={r["pick_id"]:r for r in csv.DictReader(fh)}
    rows=[]
    for r in sorted(L,key=lambda r:r["logged_at_utc"],reverse=True)[:limit]:
        side=r["home"] if r["side"]=="HOME" else r["away"];fp=float(r["final_p"]);g=R.get(r["pick_id"])
        rows.append(dict(date=r["commence_utc"][:10],game=r["away"]+" @ "+r["home"],pick=side,price=float(r["price"]),
            p=round(fp if r["side"]=="HOME" else 1-fp,3),tier=r.get("tier","Strong"),favorite=r.get("favorite","")=="True",
            result="Pending" if not g else ("W" if g["hit"]=="1" else "L")))
    _atomic(path,rows);return len(rows)
def export_record(path="site/record.json",log="data/picks_log.csv",res="data/results.csv"):
    r=report(log,res)
    if not r.get("graded"):return None
    w=round(r["hit_rate"]*r["graded"]);out=dict(wins=w,losses=r["graded"]-w,hit_rate=r["hit_rate"],graded=r["graded"],units=r["flat_1u_profit"])
    _atomic(path,out);return out

CLOSE=["pick_id","closed_at_utc","close_p","clv","beat_close"]
def record_close(mkt,path="data/picks_log.csv",close_path="data/closing.csv"):
    """Run ~5-10 min before tip. Appends the de-vigged consensus for each logged pick's side. One row per pick, never edited."""
    done=set()
    if os.path.exists(close_path):
        with open(close_path) as fh:done={r["pick_id"] for r in csv.DictReader(fh)}
    idx={(g["home"],g["away"],g["commence"]):g for g in mkt}
    with open(path) as fh:logged=list(csv.DictReader(fh))
    new=not os.path.exists(close_path);n=0;now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(close_path,"a",newline="") as fh:
        w=csv.DictWriter(fh,CLOSE)
        if new:w.writeheader()
        for r in logged:
            if r["pick_id"] in done:continue
            g=idx.get((r["home"],r["away"],r["commence_utc"]))
            if not g:continue
            ph=odds.consensus([(h,a) for _,h,a in g["books"]])
            if ph is None:continue
            cp=ph if r["side"]=="HOME" else 1-ph
            c=cp*float(r["price"])-1
            w.writerow(dict(pick_id=r["pick_id"],closed_at_utc=now,close_p=round(cp,4),clv=round(c,4),beat_close=int(c>0)));n+=1
    return n
def clv_summary(close_path="data/closing.csv"):
    if not os.path.exists(close_path):return None
    with open(close_path) as fh:R=list(csv.DictReader(fh))
    if not R:return None
    v=[float(r["clv"]) for r in R]
    return dict(n=len(v),avg_clv=round(sum(v)/len(v),4),pct_beat_close=round(sum(x>0 for x in v)/len(v),3))
