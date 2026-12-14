#!/usr/bin/env python3
"""Current player lineups from Leaguepedia (Cargo: RosterChanges) into docs/lineups-extra.js.

Riot's contract sheet lags badly for some regions (EMEA went untouched from September), so teams that have already
played with their new lineup still looked half empty. Leaguepedia logs every join and leave as it is announced.
Replaying those events gives each team's current players, and who has left since the deadline.

Same safeguards as coach_sync.py: needs the bot secrets (LEAGUEPEDIA_USER / LEAGUEPEDIA_PASS), and any failure or a
suspiciously small result keeps the existing file and exits 0 so the refresh is never blocked. --dry prints only.
"""
import datetime, json, os, re, sys, time

import importlib.util
_spec = importlib.util.spec_from_file_location("cs", os.path.join(os.path.dirname(__file__), "coach_sync.py"))
cs = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(cs)
call, login, norm, ALIAS = cs.call, cs.login, cs.norm, cs.ALIAS

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "docs", "lineups-extra.js")
DATA = os.path.join(ROOT, "docs", "contract", "data.js")
STAND = os.path.join(ROOT, "docs", "standings.js")
DRY = "--dry" in sys.argv
MIN_TEAMS = 20                                     # fewer teams with a lineup = something is wrong, keep old file
ROLES = {"top": "TOP", "jungle": "JUNGLE", "mid": "MID", "bot": "BOT", "adc": "BOT", "support": "SUPPORT"}
SINCE = "2025-01-01"


def our_teams():
    names = set()
    s = open(DATA, encoding="utf-8").read()
    for t in json.loads(re.search(r"GCD_TEAMS\s*=\s*(\[.*?\]);", s, re.S).group(1)):
        names.add(t[2])
    try:                                           # teams Riot dropped from the sheet are still in the standings
        st = open(STAND, encoding="utf-8").read()
        names.update(re.findall(r'name:\s*"([^"]+)"', st)); names.update(re.findall(r'"name":\s*"([^"]+)"', st))
    except Exception:
        pass
    return {norm(n): n for n in names}


def role_of(r):
    r = (r or "").lower()
    for k, v in ROLES.items():
        if r.startswith(k): return v
    return None


def main():
    u, p = os.environ.get("LEAGUEPEDIA_USER"), os.environ.get("LEAGUEPEDIA_PASS")
    if not (u and p):
        print("lineup_sync: no Leaguepedia secrets, skipping"); return
    ok, r = login(u, p)
    if not ok:
        print("lineup_sync: login failed, keeping existing file:", json.dumps(r)[:300]); return
    mine = our_teams()
    if "--probe-players" in sys.argv:
        for tm in ["Team Vitality", "Fnatic", "GIANTX", "SK Gaming", "Shifters", "Natus Vincere", "Gen.G", "Hanwha Life Esports"]:
            j = call({"action": "cargoquery", "tables": "Players", "fields": "ID,Team,Role,IsRetired,IsSubstitute,IsTrainee,Residency",
                      "where": f"Team='{tm}'", "limit": 30})
            print("PLAYERS", tm, json.dumps([x["title"] for x in j.get("cargoquery", [])], ensure_ascii=False)[:900] if "cargoquery" in j else json.dumps(j)[:300])
            time.sleep(2)
        return
    events, off = [], 0
    while True:
        j = call({"action": "cargoquery", "tables": "RosterChanges", "fields": "Date_Sort,Player,Direction,Team,Role",
                  "where": f"Date_Sort>'{SINCE}' AND Role NOT LIKE '%Coach%'", "order_by": "Date_Sort ASC", "limit": 500, "offset": off})
        if "cargoquery" not in j:
            print("lineup_sync: query failed, keeping existing file:", json.dumps(j)[:300]); return
        rows = [x["title"] for x in j["cargoquery"]]; events += rows
        if len(rows) < 500: break
        off += 500; time.sleep(3)
    if "--probe" in sys.argv:
        from collections import Counter
        print("PROBE roles", Counter((e.get("Role") or "") for e in events).most_common(25))
        print("PROBE last", events[-15:])
    day = lambda e: (e.get("Date Sort") or e.get("Date_Sort") or "")[:10]
    events.sort(key=lambda e: (day(e), 0 if (e.get("Direction") or "").lower().startswith("leave") else 1))
    state, left = {}, {}
    for e in events:
        n = norm(e.get("Team")); team = mine.get(n) or mine.get(norm(ALIAS.get(n, "")))
        role = role_of(e.get("Role"))
        if not team or not role: continue
        pl = re.sub(r"\s*\(.*?\)\s*$", "", e.get("Player") or "").strip()
        if not pl: continue
        key, d = (team, pl), (e.get("Direction") or "").lower()
        if d.startswith("join"): state[key] = (role, day(e)); left.pop(key, None)
        elif d.startswith("leave"):
            state.pop(key, None); left[key] = day(e)
    latest = {}                                    # a player current at two teams: keep the most recent join
    for (t, p), (_, since) in state.items():
        if p not in latest or since > state[(latest[p], p)][1]: latest[p] = t
    state = {k: v for k, v in state.items() if latest[k[1]] == k[0]}
    teams = {t for t, _ in state}
    print(f"lineup_sync: {len(events)} events, {len(state)} current players across {len(teams)} teams, {len(left)} departures")
    for t in sorted(teams):
        print("   ", t, "|", ", ".join(f"{p} {r}" for (tt, p), (r, _) in sorted(state.items(), key=lambda x: x[1][0]) if tt == t))
    if len(teams) < MIN_TEAMS:
        print(f"lineup_sync: only {len(teams)} teams (< {MIN_TEAMS}), keeping existing file"); return
    recent = (datetime.date.today() - datetime.timedelta(days=200)).isoformat()
    body = ("// Written by scripts/lineup_sync.py from Leaguepedia (RosterChanges). Do not edit by hand.\n"
            "window.EXT_LINEUPS = " + json.dumps({
                "updated": datetime.date.today().isoformat(), "source": "Leaguepedia",
                "rows": [[t, p, r, since] for (t, p), (r, since) in sorted(state.items())],
                "left": [[t, p, d] for (t, p), d in sorted(left.items()) if d >= recent]}, ensure_ascii=False) + ";\n")
    if DRY: print("lineup_sync: --dry, not writing"); return
    open(OUT, "w", encoding="utf-8").write(body); print("lineup_sync: wrote", OUT)


try:
    main()
except Exception as e:
    print("lineup_sync: unexpected error, keeping existing file:", repr(e))
