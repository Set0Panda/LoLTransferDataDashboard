# LoL Transfer Radar

A League of Legends transfer tracker: provisional rosters for every major region, rumours and roster news from the press, and a contract-expiry radar built on Riot's contract database. Unofficial fan project, not affiliated with Riot Games.

**Live site:** https://set0panda.github.io/LoLTransferDataDashboard/

## What's on the site

| Tab | What it shows |
|---|---|
| **Home** | What the tool is, headline numbers, links in |
| **Moves** (home) | The offseason as a live board: one row per player and destination, newest report first, with from → to, Signed / Re-signed / Rumour, and the outlet that reported it first. Built from the same headline parsing as the roster cards (`Rosters.moves()`), so the two never disagree. Headlines that don't name one player and one team are listed beside it |
| **Provisional rosters** | One card (or a matrix row) per team: starters, coach, who is out of contract, projected slots for next season, rumours and news mentions |
| **Feed & analytics** | Every collected item (LoL only), with filters, quality scores and trends |
| **Contract Radar** | Expiry radar, market board, what changed, data health (full issue list) |

## How it stays up to date

| Part | How |
|---|---|
| News (Google News, outlets, Sheep Esports, YouTube, GitHub) | `fast.yml` every 15 min, `refresh.yml` (full) every 3 h |
| External timer | cron-job.org triggers both workflows on time, because GitHub's own scheduler runs hours late. Uses a fine-grained token (Actions: read and write, this repo only). **The token expires after a year: renew it, or the timer stops** (the built-in schedules keep running as a slow backup) |
| Contract data + history | Pulled from Riot's sheet by `scripts/contract_refresh.js` on every full refresh |
| Rostermania rumours (LEC) | `radar/collectors/rostermania.py`, 3-hourly with the full run. Reads only entries Rostermania labels "Rumor" (player, role, from, to, date), as news items credited to and linking back to Rostermania. robots.txt allows it; one request per run, User-Agent names this repo. Remove by setting `"rostermania": {"enabled": false}` in `config.json` |
| LCK / LPL coaches | `scripts/coach_sync.py` from Leaguepedia roster changes (secrets `LEAGUEPEDIA_USER`, `LEAGUEPEDIA_PASS`); shown with `*`. Riot's sheet has none for those two regions |
| Leaguepedia rumours | Same script, same run: recent `RosterRumors` rows to `docs/rumors-extra.js`. Open rumours show on the cards with a link to the source; status, date and source are in the side panel |
| Publishing and tests | GitHub Pages and `ci.yml` on every push |
| Headline confirmations | `docs/rosters.js`. A headline in an official style ("X re-sign / signs / joins / secure Y", not "set to", "sources" or "in talks") confirms a move: the player appears as CONFIRMED on the new team, rumours naming other teams are dropped, and a confirmed slot hides its expiring list and rival rumours |
| Current lineups | Riot's sheet can lag for months (EMEA was untouched from September). `scripts/lineup_sync.py` replays Leaguepedia's join/leave log into `docs/lineups-extra.js` on every full run: joins since 1 Nov become confirmed moves, departures since the deadline mark players as leaving. `docs/lineups-manual.js` holds full announced lineups by hand: a team listed there shows exactly those starters, and anyone else under contract drops to an "also under contract" note |
| Last-known roles | `scripts/player_roles.py` writes `docs/player-roles.js` (region, handle, role, team) on every full run, merged from every contract snapshot and Contract Radar's KR roles. Riot deletes rows once a contract ends, so this keeps those players in their slot and keeps the relevance filter recognising them |
| Teams Riot dropped | A team with no contracts left on the sheet (GiantX, Shifters after the deadline) is rebuilt from `docs/standings.js`, so its signings and rumours still show |
| **Manual by design** | `docs/standings.js` (card order, copied from Leaguepedia; the site warns after 21 days), `docs/roster-overrides.js` (confirmed signings and departures; `scripts/verify_rosters.py` cross-checks the sheet against Leaguepedia, read-only, needs the bot secrets), `docs/coaches-manual.js` (coach fixes) |

The header shows when the update job last ran and when new items last landed; its dot turns amber, then red, if runs stop arriving.

## Safeguards: bad data never replaces good data

- **Contract sync** (`scripts/guard_contract.py`): up to 15% change per region passes; more needs the sheet's own "last updated" stamp to have moved. A drop over 50%, growth over 100%, a backwards stamp, a missing region or an email address always blocks.
- **Feed export** (`radar/export.py`): if a source type loses more than half its items in one run, `docs/data.js` is not rewritten.
- **Coach sync**: any failure or a suspiciously small result keeps the previous file.
- Override on purpose: run *Refresh radar (full)* manually and tick **force**.

## LoL-only filter

An item passes if it names League explicitly, or a known LoL player handle (after org names are stripped), or a known LoL team together with a League-only role word. A team name alone is not enough, because several orgs also field Valorant or CS. Items below 0.3 relevance are dropped. Betting, other games, pension-sector "LCP" stories, product/celebrity stories and match, interview or schedule pieces are filtered out. Player and team mentions match headlines only.

## Known limits

- Riot's sheets lag: CN and EMEA are often weeks old. The Data health tab shows each region's age.
- Matching is keyword-based. Rumours are read from headlines and are unconfirmed; expect misses on slang and non-English titles. Confirmations from headlines need the player's handle to be parsed cleanly; unusual phrasing can miss, and `docs/roster-overrides.js` is the manual fix.
- Leaguepedia is volunteer-edited, so coaches and rumours can lag the real world.
- Riot's sheet can be wrong, not just late (CN still had players who left in July). Overrides fix what has been checked; other leagues may still be stale.
- GitHub Pages lags about a minute behind each push.

## Run it locally

Python 3.10+, standard library only (pytest for tests).

    python radar.py run --demo        # offline, synthetic data -> open docs/index.html
    python radar.py run               # live run (needs YOUTUBE_API_KEY)
    python radar.py search "jungle contract" --category "Transfers & Rumors"
    python -m pytest tests
    python scripts/bump_assets.py     # re-stamp script URLs after editing a script

| Env var | Used for |
|---|---|
| `YOUTUBE_API_KEY` | YouTube (free quota 10k units/day) |
| `GITHUB_TOKEN` | GitHub search rate limit (automatic in Actions) |
| `LEAGUEPEDIA_USER`, `LEAGUEPEDIA_PASS` | Coach sync (Actions secrets) |

Config lives in `config.json`; categories and scoring in `radar/classify.py` and `radar/scoring.py` (quality = engagement 35% + relevance 25% + authority 20% + freshness 20%).

Visit counts use GoatCounter (no cookies, no personal data); set `docs/site-config.js` to `""` to turn it off. Contract data and logos come from [Contract Radar](https://set0panda.github.io/contract-radar/). Team logos are trademarks of their owners.

Some data (league standings, LCK and LPL coaches, KR roles, roster-change records) comes from [Leaguepedia](https://lol.fandom.com), © Fandom, Inc., used under [CC BY-SA 3.0](https://www.fandom.com/licensing).


## Design

Palette after the League client: gold for signed, teal for rumours, parchment text on deep navy in dark mode and a cool light version for daytime. Type is Barlow and Barlow Condensed, self-hosted in `docs/fonts` (SIL OFL, see `OFL.txt`).
