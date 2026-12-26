import unittest
from unittest import mock
from datetime import date
from hoopsedge import fetch
def ev(i,h,a,hs,as_,done=True,t=2,name="STATUS_FINAL"):
    c=[{"homeAway":"home","score":str(hs),"team":{"abbreviation":h}},{"homeAway":"away","score":str(as_),"team":{"abbreviation":a}}]
    return {"id":i,"season":{"type":t},"status":{"type":{"completed":done,"name":name}},"competitions":[{"competitors":c}]}
def run(evs):
    r=mock.Mock();r.json.return_value={"events":evs};r.raise_for_status.return_value=None
    with mock.patch("hoopsedge.fetch.requests.get",return_value=r):
        return fetch.espn_games(days=0,today=date(2026,12,25))
class EspnTests(unittest.TestCase):
    def test_maps_codes(self):
        g=run([ev("1","NY","SA",91,93),ev("2","GS","UTAH",100,90)])
        self.assertEqual((g[0]["home"],g[0]["away"],g[0]["apts"]),("NYK","SAS",93))
        self.assertEqual((g[1]["home"],g[1]["away"]),("GSW","UTA"))
    def test_partial_day_skipped(self):
        self.assertEqual(run([ev("1","BOS","MIA",131,85),ev("2","GS","DEN",66,74,done=False,name="STATUS_IN_PROGRESS")]),[])
    def test_postponed_does_not_block(self):
        self.assertEqual(len(run([ev("1","BOS","MIA",131,85),ev("2","GS","DEN",0,0,done=False,name="STATUS_POSTPONED")])),1)
    def test_preseason_skipped(self):
        self.assertEqual(run([ev("1","BOS","MIA",131,85,t=1)]),[])
if __name__=="__main__":unittest.main()
