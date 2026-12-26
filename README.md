# Rush's Picks of the Day (NBA) v0.4

Elo model + sportsbook consensus. Up to 6 picks a day (minimum 2 when there are 2+ games), each with reasons. Picks are logged before tip-off, graded after, and published with wins and losses.

## 1. Install (your computer)
```
pip install -r requirements.txt
python -m unittest tests.test_core        # should say OK
```

## 2. Preview the look (no keys needed)
```
python -m hoopsedge demo                  # writes SAMPLE data into site/
cd site && python -m http.server 8000     # open http://localhost:8000/picks.html
```
Pages: picks.html, history.html (past picks), injuries.html. Add `?embed=1` to any of them for the version that goes inside your site. Double-clicking the file will not work; use the local server.

## 3. Test with real data (still private)
```
export ODDS_API_KEY=your_free_key         # the-odds-api.com   (Windows: set ODDS_API_KEY=...)
python -m hoopsedge train                 # downloads 4 seasons, prints walk-forward accuracy/Brier
python -m hoopsedge today --dry           # shows picks, logs nothing
python -m hoopsedge today                 # logs picks + writes site/*.json
python -m hoopsedge close                 # run a few min before tip: saves closing line (CLV)
python -m hoopsedge grade                 # next morning: grades picks, updates record + history
python -m hoopsedge report
```
Delete the demo `picks.json`, `record.json`, `history.json` before the first real `today`.

## 4. Dev site (GitHub Pages) with automatic runs
1. New GitHub repo, push this folder. Settings > Secrets > Actions: `ODDS_API_KEY`. Settings > Pages > Source: GitHub Actions.
2. Run `train` locally once, commit and push `data/elo.json`.
3. Actions > "Rush picks daily" > Run workflow > `picks`.
4. The site shows a "DEV SITE" tag until you set the repo variable `SITE_ENV=prod` (Settings > Variables).
It then runs itself:
- **Picks:** the job wakes every 30 minutes (7 AM-7 PM ET), asks ESPN for today's first tip-off, and publishes once, in the 4-hour window before it. If the check is late, it still publishes before the first game starts. No games today means an empty page, not stale picks.
- **Closing lines:** only calls the odds API when a logged pick tips off within about 75 minutes.
- **Grading:** every morning around 4-5 AM ET.
The odds API's free plan allows 500 requests a month. This setup uses roughly 5-10 a game day.
Test the first run any time with Actions > Run workflow > `auto`. Locally: `python -m hoopsedge auto` (add `--force` to publish now).
If picks are older than 30 hours the page shows "Today's picks haven't posted yet" instead of old picks.

## 5. Put it on RushTape
```
<iframe id="rushpicks" src="https://YOURNAME.github.io/REPO/picks.html?embed=1" style="width:100%;border:0;min-height:700px" title="Rush's Picks of the Day"></iframe>
<script>addEventListener("message",e=>{if(e.data&&e.data.rushPicksHeight)document.getElementById("rushpicks").style.height=e.data.rushPicksHeight+"px"})</script>
```

## Your controls
- `data/notes.json`: `{"NYK-BOS":"your take"}` (AWAY-HOME) shows as "Rush says".
- `data/holds.json`: `{"BOS":"Tatum status unclear"}` skips games involving that team and lists why.
- Env vars: MIN_EDGE (0.03), W_MODEL (0.3), MAX_PICKS (6), MIN_PICKS (2), STALE_HOURS (30), SITE_ENV (dev/prod).

## Before you go live
Fill the [BRACKET] blanks in the legal pages, have an attorney review, see docs/LEGAL_CHECKLIST.md, and watch 2-3 weeks of logged picks first. Fetchers were not run against live services when this was built; if `train` errors, send me the message.
