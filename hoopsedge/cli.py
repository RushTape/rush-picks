import argparse,json,os
from datetime import datetime,timezone,timedelta
from . import fetch,picks,metrics,config,injuries
from .elo import Elo
def load_json(path):
    try:
        with open(path) as fh:return json.load(fh)
    except (OSError,ValueError):return {}
def et_today():return datetime.now(picks.ET).date()
def train(a):
    seasons=a.seasons.split(",") if a.seasons else fetch.default_seasons(4);g=fetch.games(seasons);e=Elo();ps,ys=[],[];cur=None
    for r in g:
        if cur and r["season"]!=cur:e.new_season()
        cur=r["season"]
        p=e.update(r["home"],r["away"],r["hpts"],r["apts"],r["date"])
        if r["season"]==seasons[-1]:ps.append(p);ys.append(1 if r["hpts"]>r["apts"] else 0)
    os.makedirs("data",exist_ok=True);e.save("data/elo.json")
    print(f"trained on {e.n} games through {e.latest()}")
    if ys:print(f"last season (walk-forward) acc={metrics.accuracy(ps,ys):.3f} brier={metrics.brier(ps,ys):.4f} logloss={metrics.logloss(ps,ys):.4f}")
def update(a):
    e=Elo.load("data/elo.json");n=e.apply_games(fetch.games(fetch.default_seasons(2)));e.save("data/elo.json");print(f"applied {n} new games, ratings through {e.latest()}")
def publish_record():
    picks.export_record();picks.export_history("site/history.json","data/picks_log.csv","data/results.csv")
def today(a):
    cfg=config.load();e=Elo.load("data/elo.json");m=fetch.market();d=et_today()
    inj={}
    try:
        inj=injuries.fetch(fetch.name_to_abbr());injuries.export(inj)
    except Exception as ex:print("warning: injuries unavailable:",ex)
    rows=picks.make_picks(e,m,d,cfg["w_model"],cfg["min_edge"],cfg["max_picks"],cfg["min_picks"],inj,load_json("data/holds.json"),cfg["max_gap"])
    ids=[] if a.dry else picks.log_picks(rows)
    picks.export_site(rows,"site/picks.json","data/notes.json",d)
    picks._atomic("site/meta.json",dict(updated_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))
    picks._atomic("site/config.json",dict(env=cfg["site_env"],stale_hours=cfg["stale_hours"]))
    publish_record()
    for r in rows:print(("PICK " if r["flagged"] else "     ")+f"[{r.get('tier','')}] {r['away']} @ {r['home']} {r['side']} model={r['model_p']} mkt={r['market_p']} price={r['price']} edge={r['edge']:+.1%}")
    print(f"logged {len(ids)} new picks")
def grade(a):
    g=fetch.games(fetch.default_seasons(1));res={(r["home"],r["away"],r["date"].isoformat()):(r["hpts"],r["apts"]) for r in g}
    print("graded",picks.grade(res));publish_record()
def close_due(now=None,before_min=75,after_min=10):
    """Picks without a closing line whose game starts soon. Checked from the local log, so no odds-API request is spent when nothing is due."""
    import csv
    now=now or datetime.now(timezone.utc)
    if not os.path.exists("data/picks_log.csv"):return 0
    done=set()
    if os.path.exists("data/closing.csv"):
        with open("data/closing.csv") as fh:done={r["pick_id"] for r in csv.DictReader(fh)}
    with open("data/picks_log.csv") as fh:rows=list(csv.DictReader(fh))
    n=0
    for r in rows:
        if r["pick_id"] in done:continue
        m=(datetime.fromisoformat(r["commence_utc"].replace("Z","+00:00"))-now).total_seconds()/60
        if -after_min<=m<=before_min:n+=1
    return n
def close(a):
    if not close_due():print("no closing lines due");return
    print("closing lines recorded:",picks.record_close(fetch.market()))
def auto(a):
    """Run every ~30 min. Publishes once per ET day, starting 4 hours before the first game."""
    now=(getattr(a,"now",None) or datetime.now(timezone.utc)).astimezone(timezone.utc);d=picks.et_date(now.isoformat().replace("+00:00","Z"));force=getattr(a,"force",False)
    o=load_json("site/picks.json")
    if o.get("for_date")==str(d) and not force:print("already published for",d);return
    times=fetch.schedule(d)
    if times is None:
        if now.astimezone(picks.ET).hour<13:print("schedule unavailable, waiting until 1 PM ET");return
        print("schedule unavailable, publishing now")
    elif not times:
        picks._atomic("site/picks.json",dict(generated_at=now.isoformat(timespec="seconds"),for_date=str(d),picks=[],skipped=[]));print("no games today, published empty page");return
    else:
        first=min(times)
        if now<first-timedelta(hours=4):print("waiting: first game",first.isoformat(),"- window opens 4h before");return
        if now>=max(times):print("all games started, nothing to publish");return
    try:update(a)
    except Exception as ex:print("warning: ratings update failed, using saved ratings:",ex)
    today(argparse.Namespace(dry=False))
def report(a):print(json.dumps(picks.report(),indent=1));publish_record()
def demo(a):
    from . import demo as d
    rows=d.run();print("demo data written to site/. Delete picks.json, record.json, history.json before going live.");print(sum(r["flagged"] for r in rows),"picks")
def main():
    p=argparse.ArgumentParser("hoopsedge");sub=p.add_subparsers(dest="cmd",required=True)
    t=sub.add_parser("train");t.add_argument("--seasons",default="");t.set_defaults(f=train)
    d=sub.add_parser("today");d.add_argument("--dry",action="store_true");d.set_defaults(f=today)
    sub.add_parser("auto").add_argument("--force",action="store_true")
    sub.choices["auto"].set_defaults(f=auto)
    for n,f in [("update",update),("grade",grade),("close",close),("report",report),("demo",demo)]:sub.add_parser(n).set_defaults(f=f)
    a=p.parse_args();a.f(a)
if __name__=="__main__":main()
