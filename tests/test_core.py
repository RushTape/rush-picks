import csv,os,tempfile,unittest,sys
from datetime import date,timedelta,datetime,timezone
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
from hoopsedge.elo import Elo
from hoopsedge import odds,metrics,picks
NOW=datetime(2024,12,1,tzinfo=timezone.utc)
class T(unittest.TestCase):
    def test_devig_sums_to_one(self):
        h,a=odds.devig_two_way(1.80,2.10);self.assertAlmostEqual(h+a,1.0);self.assertGreater(h,a)
        self.assertGreater(odds.overround(1.80,2.10),0)
    def test_consensus_blend_edge(self):
        c=odds.consensus([(1.80,2.10),(1.83,2.05)]);self.assertTrue(.5<c<.6)
        self.assertAlmostEqual(odds.blend(.7,.5,.3),.56);self.assertAlmostEqual(odds.blend(.7,None),.7)
        self.assertAlmostEqual(odds.edge(.55,2.0),.10)
    def test_parlay_multiplies_margin(self):
        p,d,ev=odds.parlay([(.55,1.80),(.55,1.80)])
        self.assertAlmostEqual(p,.3025);self.assertAlmostEqual(d,3.24);self.assertLess(ev,0)
    def test_elo_learns_and_home_edge(self):
        e=Elo();d=date(2025,1,1)
        self.assertGreater(e.predict("A","B",d),.5)
        for i in range(30):e.update("A","B",110,100,d+timedelta(days=2*i))
        self.assertGreater(e.r["A"],e.r["B"]);self.assertAlmostEqual(e.r["A"]+e.r["B"],3000,places=6)
        self.assertGreater(e.predict("A","B",d+timedelta(days=100)),.7)
    def test_back_to_back_penalty(self):
        e=Elo();e.last={"A":date(2025,1,1),"B":date(2024,12,25)}
        fresh=Elo();fresh.last={"A":date(2024,12,25),"B":date(2024,12,25)}
        self.assertLess(e.predict("A","B",date(2025,1,2)),fresh.predict("A","B",date(2025,1,2)))
    def test_save_load(self):
        e=Elo();e.update("A","B",100,90,date(2025,1,1));f=tempfile.mktemp()
        e.save(f);g=Elo.load(f);self.assertAlmostEqual(g.r["A"],e.r["A"]);self.assertEqual(g.last["A"],date(2025,1,1))
    def test_metrics(self):
        self.assertAlmostEqual(metrics.brier([1,0],[1,0]),0);self.assertAlmostEqual(metrics.accuracy([.6,.4],[1,0]),1)
        self.assertGreater(metrics.logloss([.5,.5],[1,0]),.69)
        self.assertGreater(metrics.clv(2.0,.55),0)
    def test_log_grade_report_append_only(self):
        d=tempfile.mkdtemp();pl=os.path.join(d,"p.csv");rs=os.path.join(d,"r.csv")
        e=Elo();mkt=[dict(event="1",commence="2025-01-02T00:30:00Z",home="A",away="B",books=[("X",1.6,2.4),("Y",1.65,2.3)])]
        rows=picks.make_picks(e,mkt,date(2025,1,1),0.3,-1.0)
        NOW=datetime(2025,1,1,12,tzinfo=timezone.utc);ids=picks.log_picks(rows,pl,NOW);self.assertEqual(len(ids),1);self.assertEqual(picks.log_picks(rows,pl,NOW),[])
        n1=picks.grade({("A","B","2025-01-01"):(100,90)},pl,rs);n2=picks.grade({("A","B","2025-01-01"):(100,90)},pl,rs)
        self.assertEqual((n1,n2),(1,0))
        r=picks.report(pl,rs);self.assertEqual(r["graded"],1);self.assertIn("brier",r)
        self.assertEqual(len(list(csv.DictReader(open(pl)))),1)
    def test_reasons_present(self):
        e=Elo()
        for i in range(8):e.update("A","B",110,100,date(2025,1,1)+timedelta(days=2*i))
        mkt=[dict(event="1",commence="2025-02-02T00:00:00Z",home="A",away="B",books=[("X",1.5,2.7),("Y",1.55,2.6)])]
        r=picks.make_picks(e,mkt,date(2025,2,1),0.3,-1.0)[0]
        self.assertGreaterEqual(len(r["reasons"]),3);self.assertTrue(any("Recent form" in s for s in r["reasons"]))
    def test_unflagged_not_logged(self):
        e=Elo();mkt=[dict(event="1",commence="2025-01-02T00:00:00Z",home="A",away="B",books=[("X",1.9,1.9)])]
        rows=picks.make_picks(e,mkt,date(2025,1,1),0.3,0.5);self.assertEqual(rows[0]["tier"],"Lean")
        self.assertEqual(len(picks.log_picks(rows,os.path.join(tempfile.mkdtemp(),"p.csv"),datetime(2025,1,1,tzinfo=timezone.utc))),1)
    def test_daily_selection_caps_and_minimum(self):
        e=Elo();books=[("X",1.9,1.95),("Y",1.92,1.93)]
        mk=lambda n:[dict(event=str(i),commence="2025-01-02T00:00:00Z",home=f"H{i}",away=f"A{i}",books=books) for i in range(n)]
        for n,exp in [(0,0),(1,1),(2,2),(5,5),(6,6),(11,6)]:
            rows=picks.make_picks(e,mk(n),date(2025,1,1));self.assertEqual(sum(r["flagged"] for r in rows),exp,n)
        rows=picks.make_picks(e,mk(8),date(2025,1,1));self.assertEqual([r["edge"] for r in rows],sorted([r["edge"] for r in rows],reverse=True))
    def test_et_date_midnight_utc_is_previous_day(self):
        self.assertEqual(picks.et_date("2025-01-03T00:30:00Z"),date(2025,1,2));self.assertEqual(picks.et_date("2025-01-02T17:00:00Z"),date(2025,1,2))
    def test_started_games_not_logged(self):
        e=Elo();r=picks.make_picks(e,[dict(event="1",commence="2025-01-02T00:30:00Z",home="A",away="B",books=[("X",1.9,1.9)])],date(2025,1,1))
        self.assertEqual(picks.log_picks(r,os.path.join(tempfile.mkdtemp(),"p.csv"),datetime(2025,1,2,1,tzinfo=timezone.utc)),[])
    def test_incremental_update_idempotent(self):
        g=[dict(id=str(i),season="2026-27",date=date(2026,12,1)+timedelta(days=i),home="A",away="B",hpts=110,apts=100) for i in range(5)]
        e=Elo();self.assertEqual(e.apply_games(g[:3]),3);self.assertEqual(e.apply_games(g),2);self.assertEqual(e.apply_games(g),0)
        f=Elo();f.apply_games(g);self.assertAlmostEqual(e.r["A"],f.r["A"])
    def test_season_helpers(self):
        from hoopsedge import fetch
        self.assertEqual(fetch.current_season(date(2026,12,25)),"2026-27");self.assertEqual(fetch.current_season(date(2027,3,1)),"2026-27")
        self.assertEqual(fetch.default_seasons(4,date(2026,12,25)),["2023-24","2024-25","2025-26","2026-27"])
    def test_closing_line_value(self):
        d=tempfile.mkdtemp();pl=os.path.join(d,"p.csv");cl=os.path.join(d,"c.csv")
        e=Elo();mk=lambda a,b:[dict(event="1",commence="2025-01-02T00:00:00Z",home="A",away="B",books=[("X",a,b),("Y",a,b)])]
        rows=picks.make_picks(e,mk(1.6,2.4),date(2025,1,1),0.3,-1.0);picks.log_picks(rows,pl,NOW)
        side=rows[0]["side"];price=rows[0]["price"]
        better=mk(1.45,3.0) if side=="HOME" else mk(3.0,1.45)
        self.assertEqual(picks.record_close(better,pl,cl),1);self.assertEqual(picks.record_close(better,pl,cl),0)
        s=picks.clv_summary(cl);self.assertEqual(s["n"],1);self.assertGreater(s["avg_clv"],0)
    def test_injury_parse_and_notes(self):
        from hoopsedge import injuries
        data={"injuries":[{"displayName":"Boston Celtics","injuries":[{"athlete":{"displayName":"P1","position":{"abbreviation":"G"}},"status":"Out","shortComment":"knee"},{"athlete":{"displayName":"P2"},"status":"Day-To-Day"},{"athlete":{}}]},{"displayName":"Nowhere"},{"displayName":"X"}]}
        r=injuries.parse(data,{"Boston Celtics":"BOS"});self.assertEqual(list(r),["BOS"]);self.assertEqual(r["BOS"][0]["status"],"Out");self.assertEqual(len(r["BOS"]),2)
        self.assertEqual(injuries.parse(None,{}),{});self.assertEqual(injuries.parse({"injuries":None},{}),{})
        n=picks.injury_notes(r,"BOS","NYK","HOME");self.assertTrue(any("P1" in s for s in n))
        n2=picks.injury_notes(r,"BOS","NYK","AWAY");self.assertTrue(any("Opponent" in s for s in n2))
    def test_holds_and_export_shape(self):
        import json
        e=Elo();mk=[dict(event=str(i),commence="2025-01-02T00:00:00Z",home=f"H{i}",away=f"A{i}",books=[("X",1.9,1.95)]) for i in range(4)]
        rows=picks.make_picks(e,mk,date(2025,1,1),holds={"H2":"Star out, status unclear"})
        h=[r for r in rows if r["home"]=="H2"][0];self.assertFalse(h["flagged"]);self.assertIn("unclear",h["why_not"]);self.assertEqual(sum(r["flagged"] for r in rows),3)
        d=tempfile.mkdtemp();pj=os.path.join(d,"s","picks.json");picks.export_site(rows,pj,os.path.join(d,"none.json"),date(2025,1,1))
        o=json.load(open(pj));self.assertEqual(len(o["picks"]),3);self.assertEqual(len(o["skipped"]),1);self.assertIn("generated_at",o);self.assertFalse(os.path.exists(pj+".tmp"))
    def test_history_export(self):
        import json
        d=tempfile.mkdtemp();pl=os.path.join(d,"p.csv");rs=os.path.join(d,"r.csv");hj=os.path.join(d,"h.json")
        self.assertEqual(picks.export_history(hj,pl,rs),0)
        e=Elo();mk=[dict(event="1",commence="2025-01-02T03:00:00Z",home="A",away="B",books=[("X",1.6,2.4)])]
        picks.log_picks(picks.make_picks(e,mk,date(2025,1,1),0.3,-1),pl,NOW)
        self.assertEqual(picks.export_history(hj,pl,rs),1);self.assertEqual(json.load(open(hj))[0]["result"],"Pending")
        picks.grade({("A","B","2025-01-01"):(100,90)},pl,rs);picks.export_history(hj,pl,rs);self.assertIn(json.load(open(hj))[0]["result"],("W","L"))
    def test_end_to_end_cli_with_fake_services(self):
        import json,types
        from hoopsedge import cli
        d=tempfile.mkdtemp();old=os.getcwd();os.chdir(d);os.makedirs("site")
        try:
            gm=[dict(id=str(i),season="2026-27",date=date(2026,12,1)+timedelta(days=i),home="A",away="B",hpts=110,apts=100) for i in range(6)]
            soon=(datetime.now(timezone.utc)+timedelta(minutes=40)).strftime("%Y-%m-%dT%H:%M:%SZ")
            mk=[dict(event="1",commence=soon,home="A",away="B",books=[("X",1.6,2.4),("Y",1.62,2.35)]),dict(event="2",commence=soon,home="C",away="D",books=[("X",1.9,1.95)])]
            fake=types.SimpleNamespace(default_seasons=lambda n=4,t=None:["2026-27"],games=lambda s,retries=3:gm,market=lambda *a,**k:mk,name_to_abbr=lambda:{})
            cli.fetch=fake
            def boom(m):raise RuntimeError("espn down")
            cli.injuries.fetch=boom
            cli.train(types.SimpleNamespace(seasons=""));cli.update(types.SimpleNamespace())
            cli.today(types.SimpleNamespace(dry=False));cli.today(types.SimpleNamespace(dry=False))
            o=json.load(open("site/picks.json"));self.assertEqual(len(o["picks"]),2)
            self.assertEqual(len(open("data/picks_log.csv").read().strip().splitlines()),3)
            cli.close(types.SimpleNamespace());cli.grade(types.SimpleNamespace());cli.report(types.SimpleNamespace())
            for f in ["site/meta.json","site/config.json","site/history.json","data/closing.csv"]:self.assertTrue(os.path.exists(f),f)
        finally:os.chdir(old)
    def test_big_model_market_gap_is_skipped(self):
        e=Elo()
        for i in range(20):e.update("A","B",120,90,date(2024,12,1)+timedelta(days=2*i))
        mk=[dict(event="1",commence="2025-01-02T00:00:00Z",home="A",away="B",books=[("X",3.0,1.4),("Y",3.1,1.38)]),
            dict(event="2",commence="2025-01-02T00:00:00Z",home="C",away="D",books=[("X",1.9,1.95)])]
        rows=picks.make_picks(e,mk,date(2025,1,1))
        g=[r for r in rows if r["home"]=="A"][0];self.assertFalse(g["flagged"]);self.assertIn("points apart",g["why_not"])
        self.assertTrue([r for r in rows if r["home"]=="C"][0]["flagged"])
    def test_auto_window_and_close_gating(self):
        import json,types
        from hoopsedge import cli
        d=tempfile.mkdtemp();old=os.getcwd();os.chdir(d);os.makedirs("site")
        calls=[];UTC=timezone.utc;orig=(cli.fetch,cli.update,cli.today)
        first=datetime(2026,12,26,0,0,tzinfo=UTC)
        try:
            cli.fetch=types.SimpleNamespace(schedule=lambda dd:[first,first+timedelta(hours=2)],market=lambda:[])
            cli.update=lambda a:calls.append("update");cli.today=lambda a:(calls.append("today"),picks._atomic("site/picks.json",dict(for_date="2026-12-25",picks=[],skipped=[])))
            A=lambda now,**k:types.SimpleNamespace(now=now,force=False,**k)
            cli.auto(A(first-timedelta(hours=4,minutes=1)));self.assertEqual(calls,[])
            cli.auto(A(first-timedelta(hours=3,minutes=45)));self.assertEqual(calls,["update","today"])
            cli.auto(A(first-timedelta(hours=3)));self.assertEqual(calls,["update","today"])
            os.remove("site/picks.json");cli.auto(A(first+timedelta(hours=3)));self.assertEqual(calls,["update","today"])
            cli.fetch=types.SimpleNamespace(schedule=lambda dd:[]);cli.auto(A(first-timedelta(hours=5)))
            self.assertEqual(json.load(open("site/picks.json"))["picks"],[])
            os.remove("site/picks.json");calls.clear()
            cli.fetch=types.SimpleNamespace(schedule=lambda dd:None)
            cli.auto(A(datetime(2026,12,25,15,0,tzinfo=UTC)));self.assertEqual(calls,[])
            cli.auto(A(datetime(2026,12,25,19,0,tzinfo=UTC)));self.assertEqual(calls,["update","today"])
            self.assertEqual(cli.close_due(first),0)
            os.makedirs("data");now=datetime.now(UTC)
            picks.log_picks(picks.make_picks(Elo(),[dict(event="1",commence=(now+timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),home="A",away="B",books=[("X",1.6,2.4)])],date(2026,12,25),0.3,-1),"data/picks_log.csv",now-timedelta(hours=3))
            self.assertEqual(cli.close_due(now),1);self.assertEqual(cli.close_due(now-timedelta(hours=3)),0)
        finally:
            os.chdir(old);cli.fetch,cli.update,cli.today=orig
    def test_tags(self):
        e=Elo();r=picks.make_picks(e,[dict(event="1",commence="2025-01-02T00:00:00Z",home="A",away="B",books=[("X",1.5,2.8)])],date(2025,1,1))[0]
        self.assertIn(r["tier"],("Strong","Lean"));self.assertEqual(r["favorite"],r["price"]<2.0)
if __name__=="__main__":unittest.main()
