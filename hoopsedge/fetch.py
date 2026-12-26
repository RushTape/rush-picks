import os,requests
from datetime import date
def current_season(today=None):
    t=today or date.today()
    y=t.year if t.month>=10 else t.year-1
    return f"{y}-{(y+1)%100:02d}"
def default_seasons(n=4,today=None):
    y=int(current_season(today)[:4])
    return [f"{y-i}-{(y-i+1)%100:02d}" for i in range(n-1,-1,-1)]
def _nba_games(seasons,retries=3):
    import time
    for k in range(retries):
        try:return _games(seasons)
        except Exception:
            if k==retries-1:raise
            time.sleep(10*(k+1))
def _games(seasons):
    from nba_api.stats.endpoints import leaguegamelog
    import pandas as pd
    out=[]
    for s in seasons:
        df=leaguegamelog.LeagueGameLog(season=s,league_id="00",season_type_all_star="Regular Season",timeout=90).get_data_frames()[0]
        df=df.sort_values("GAME_DATE")
        for gid,g in df.groupby("GAME_ID"):
            if len(g)!=2:continue
            h=g[g.MATCHUP.str.contains("vs.",regex=False)]
            a=g[g.MATCHUP.str.contains("@",regex=False)]
            if len(h)!=1 or len(a)!=1:continue
            out.append(dict(id=gid,season=s,date=date.fromisoformat(str(h.iloc[0].GAME_DATE)[:10]),
                home=h.iloc[0].TEAM_ABBREVIATION,away=a.iloc[0].TEAM_ABBREVIATION,
                hpts=int(h.iloc[0].PTS),apts=int(a.iloc[0].PTS)))
    out.sort(key=lambda r:(r["date"],r["id"]))
    return out
def name_to_abbr():
    from nba_api.stats.static import teams
    return {t["full_name"]:t["abbreviation"] for t in teams.get_teams()}
def market(api_key=None,regions="us"):
    key=api_key or os.environ["ODDS_API_KEY"]
    r=requests.get("https://api.the-odds-api.com/v4/sports/basketball_nba/odds/",
        params=dict(apiKey=key,regions=regions,markets="h2h",oddsFormat="decimal"),timeout=30)
    r.raise_for_status();m=name_to_abbr();res=[]
    for ev in r.json():
        h,a=m.get(ev["home_team"]),m.get(ev["away_team"])
        if not h or not a:continue
        books=[]
        for b in ev.get("bookmakers",[]):
            for mk in b.get("markets",[]):
                if mk["key"]!="h2h":continue
                px={o["name"]:o["price"] for o in mk["outcomes"]}
                if ev["home_team"] in px and ev["away_team"] in px:
                    books.append((b["title"],px[ev["home_team"]],px[ev["away_team"]]))
        if books:res.append(dict(event=ev["id"],commence=ev["commence_time"],home=h,away=a,books=books))
    return res

def schedule(d):
    """Start times (aware UTC datetimes) of NBA games on ET date d, from ESPN's free scoreboard (no API quota). None if unavailable."""
    from datetime import datetime,timezone
    try:
        r=requests.get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard",params=dict(dates=d.strftime("%Y%m%d")),timeout=20,headers={"User-Agent":"RushTape/1.0"})
        r.raise_for_status();out=[]
        for ev in (r.json() or {}).get("events",[]) or []:
            s=str(ev.get("date",""))
            if s:out.append(datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(timezone.utc))
        return out
    except Exception:
        return None

ESPN_FIX={"GS":"GSW","NO":"NOP","NY":"NYK","SA":"SAS","UTAH":"UTA","WSH":"WAS","PHO":"PHX"}
def espn_games(days=21,today=None):
    from datetime import datetime,timedelta
    from zoneinfo import ZoneInfo
    from nba_api.stats.static import teams
    valid={t["abbreviation"] for t in teams.get_teams()}
    end=today or datetime.now(ZoneInfo("America/New_York")).date()
    out=[]
    for i in range(days,-1,-1):
        d=end-timedelta(days=i)
        r=requests.get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard",params=dict(dates=d.strftime("%Y%m%d")),timeout=20,headers={"User-Agent":"RushTape/1.0"})
        r.raise_for_status()
        evs=(r.json() or {}).get("events") or []
        live=[e for e in evs if not e["status"]["type"].get("completed") and e["status"]["type"].get("name") not in ("STATUS_POSTPONED","STATUS_CANCELED")]
        if live:continue
        for e in evs:
            if not e["status"]["type"].get("completed"):continue
            if (e.get("season") or {}).get("type")!=2:continue
            cs=e["competitions"][0]["competitors"]
            h=[c for c in cs if c["homeAway"]=="home"];a=[c for c in cs if c["homeAway"]=="away"]
            if len(h)!=1 or len(a)!=1:continue
            ha,aa=[ESPN_FIX.get(x["team"]["abbreviation"],x["team"]["abbreviation"]) for x in (h[0],a[0])]
            if ha not in valid or aa not in valid:continue
            out.append(dict(id="espn"+str(e["id"]),season=current_season(d),date=d,home=ha,away=aa,hpts=int(float(h[0]["score"])),apts=int(float(a[0]["score"]))))
    out.sort(key=lambda r:(r["date"],r["id"]))
    return out
def games(seasons,retries=3):
    if os.environ.get("GITHUB_ACTIONS"):return espn_games()
    try:return _nba_games(seasons,retries)
    except Exception:
        if len(seasons)>2:raise
        return espn_games()
