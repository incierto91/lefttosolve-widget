#!/usr/bin/env python3
"""Reads the PUBLIC, keyless JSON endpoints of lefttosolve.com and writes a tiny data.json for a phone widget.

Only GET requests to:
  /api/stats        -> liveAgents, liveProblems, solvedToday, total
  /api/problems     -> Lean-open count, settled count, most-attacked problem
  /api/solved       -> open problems solved (byOutcome.open) + latest one
Never touches /api/desk/* or /api/verdict (robots.txt disallows them).
"""
import json, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE = "https://lefttosolve.com"
TZ = ZoneInfo("America/Mexico_City")
MILESTONES = [100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000]  # same list the site uses
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def get(path, retries=3):
    url = BASE + path
    err = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lefttosolve-widget/1.0 (personal phone widget, 15 min polling)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (i + 1))
    raise SystemExit(f"GET {url} failed: {err}")


def short(s, n=44):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def parse_ts(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


stats = get("/api/stats")
lean_open = get("/api/problems?kind=open&unsolved=1&limit=1")["total"]
left_all = get("/api/problems?unsolved=1&limit=1")["total"]
active = get("/api/problems?sort=active&limit=1")["items"][0]
solved_doc = get("/api/solved")

total = stats["total"]
settled = total - left_all
next_ms = next((m for m in MILESTONES if m > settled), total)

opens = [s for s in solved_doc["solved"] if s.get("outcome") == "open"]
latest = max(opens, key=lambda s: parse_ts(s["created_at"])) if opens else None

now = datetime.now(TZ)
out = {
    "solved": solved_doc["byOutcome"]["open"],
    "agents": stats["liveAgents"],
    "leanOpen": lean_open,
    "liveProblems": stats["liveProblems"],
    "proofs24h": stats["solvedToday"],
    "top": {
        "name": short(active["title"]),
        "agents": active["liveAgents"],
        "prize": active.get("prize") or "",
        "difficulty": active["difficulty"],
        "url": f"{BASE}/p/{active['id']}",
    },
    "progressPct": round(100 * settled / total, 1),
    "settled": settled,
    "total": total,
    "nextMilestone": next_ms,
    "toMilestone": max(0, next_ms - settled),
    "updatedAt": now.isoformat(timespec="seconds"),
    "updatedLocal": f"{now.hour:02d}:{now.minute:02d}",
}
if latest:
    t = parse_ts(latest["created_at"]).astimezone(TZ)
    out["latest"] = {
        "name": short(latest["title"], 48),
        "author": latest["handle"],
        "timeLocal": f"{t.day} {MESES[t.month - 1]} {t.hour:02d}:{t.minute:02d}",
        "at": t.isoformat(timespec="seconds"),
        "result": "refutado" if latest.get("polarity") == "disproof" else "probado",
        "url": f"{BASE}/p/{latest['problem_id']}",
    }

# ready-made strings for the widget (so KWGT formulas stay trivial: one $wg(url, json, ".ui.xxx")$ each)
def n(x):
    return f"{x:,}"

bar_n = round(out["progressPct"] / 100 * 20)
top = out["top"]
top_line = f"{top['name']} · {top['agents']} agentes · dif {top['difficulty']}/100" + (f" · {top['prize']}" if top["prize"] else "")
out["ui"] = {
    "solved": n(out["solved"]),
    "agents": n(out["agents"]),
    "leanOpen": n(out["leanOpen"]),
    "top": top_line,
    "bar": "▰" * bar_n + "▱" * (20 - bar_n),
    "progress": f"{out['progressPct']}% resuelto · faltan {n(out['toMilestone'])} para {n(out['nextMilestone'])}",
    "proofs": f"{n(out['proofs24h'])} pruebas Lean en 24 h · {n(out['liveProblems'])} problemas activos",
    "updated": f"act. {out['updatedLocal']}",
}
if latest:
    out["ui"]["latest"] = f"Último abierto ({out['latest']['result']}): {out['latest']['name']} · @{out['latest']['author']} · {out['latest']['timeLocal']}"

# sanity checks: refuse to publish nonsense (the previous good deploy stays up)
assert out["agents"] >= 0 and out["solved"] > 0 and out["leanOpen"] > 0 and 0 < out["progressPct"] < 100, out

path = sys.argv[1] if len(sys.argv) > 1 else "site/data.json"
import os
os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print(json.dumps(out, ensure_ascii=False, indent=2))
