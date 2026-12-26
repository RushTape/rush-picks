import json,os,requests
URL="https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
ORDER={"out":0,"doubtful":1,"questionable":2,"day-to-day":3,"probable":4}
def parse(data,name_to_abbr):
    """ESPN injuries JSON -> {ABBR:[{player,pos,status,note,date}]}. Defensive: skips anything unexpected."""
    out={}
    for team in (data or {}).get("injuries",[]) or []:
        name=team.get("displayName") or ""
        ab=name_to_abbr.get(name) or team.get("abbreviation")
        if not ab:continue
        rows=[]
        for i in team.get("injuries",[]) or []:
            a=i.get("athlete") or {}
            pl=a.get("displayName")
            if not pl:continue
            rows.append(dict(player=pl,pos=((a.get("position") or {}).get("abbreviation")) or "",
                status=str(i.get("status") or "Unknown"),note=str(i.get("shortComment") or "")[:240],date=str(i.get("date") or "")[:10]))
        rows.sort(key=lambda r:(ORDER.get(r["status"].lower(),9),r["player"]))
        if rows:out[ab]=rows
    return out
def fetch(name_to_abbr):
    r=requests.get(URL,timeout=30,headers={"User-Agent":"RushTape/1.0"});r.raise_for_status()
    return parse(r.json(),name_to_abbr)
def export(inj,path="site/injuries.json"):
    from datetime import datetime,timezone
    os.makedirs(os.path.dirname(path),exist_ok=True)
    with open(path,"w") as fh:json.dump(dict(updated_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),teams=inj),fh)
