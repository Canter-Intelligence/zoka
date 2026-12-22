#!/usr/bin/env python3
"""score.py: how close a reading of a benchmark night comes to the checked answers.

  python3 score.py chico_2026-12-17                         scores every *_answers.json in that folder
  python3 score.py chico_2026-12-17 my_answers.json         scores your own file
  python3 score.py --selftest

An answers file is a list, one entry for each 10 minute window video:
  {"start": "YYYY-MM-DD HH:MM:SS", "answer": {...}}       the answer in the form asked for in ../video-model/prompt.txt,
                                                          or null when the window could not be read.
What is counted, stretch by stretch:
  events     each checked lie down and get up is found when the reading has the same kind of event within 60 seconds;
             the difference in seconds is kept. Events in the reading that match no checked event are "extra".
  flat       minutes of flat lying: checked, read, and the minutes on which both agree. The end of a flat stretch is
             the time of the LAST flat picture, in the checked answers and in a reading alike, and that picture
             counts for its 10 seconds: 21:40:00 to 21:41:50 is 12 pictures, 2.0 minutes.
  alerts     what ../shared/rules.py would have sent. The benchmark nights are ordinary nights, so the right number is 0.
  not read   windows with no answer.
  set aside  windows the rules do not count: read as one posture from start to end, with no event, while the windows
             around it hold the other (rules.islands). Such a window leaves no trace in the other counts, so it is
             shown here. Set aside means the rules discarded the reading because it is unlikely, not that it was
             proved wrong: a horse can change posture between the last picture of one window and the first of the
             next. Whether it was wrong is for the checked answers to say.
"""
import datetime as dt, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
import rules

F = "%Y-%m-%d %H:%M:%S"
P = lambda s: dt.datetime.strptime(s, F)
MATCH_S = 60


def overlap(a, b):
    """Seconds on which two lists of (start, end) agree."""
    return sum(max(0.0, (min(y, v) - max(x, u)).total_seconds()) for x, y in a for u, v in b)


def score(checked, answers):
    out = {"events": [], "extra_events": [], "flat": {"checked_min": 0.0, "read_min": 0.0, "agree_min": 0.0}, "alerts": [], "windows": 0, "not_read": [], "set_aside": []}
    by_start = {P(a["start"]): a.get("answer") for a in answers}
    for st in checked["stretches"]:
        t0, t1 = P(st["start"]), P(st["end"]); recs = []; t = t0
        while t < t1:
            ans = rules.usable(by_start.get(t))[0]; recs.append((t, ans)); out["windows"] += 1          # an answer the night watch would not use (empty, broken, nothing seen) is not read here either
            if ans is None: out["not_read"].append(t.strftime(F))
            t += dt.timedelta(minutes=10)
        _, ev, fl = rules.timeline(recs)
        out["set_aside"] += [t.strftime(F) for t in rules.islands(recs)]
        read = [(t, k) for t, k, _ in ev if k in ("lie_down", "get_up")]; used = set()
        for e in [e for e in checked["events"] if t0 <= P(e["time"]) < t1]:
            et = P(e["time"]); best = None
            for i, (t, k) in enumerate(read):
                if i in used or k != e["kind"]: continue
                d = (t - et).total_seconds()
                if abs(d) <= MATCH_S and (best is None or abs(d) < abs(best[1])): best = (i, d)
            if best: used.add(best[0])
            out["events"].append({"kind": e["kind"], "checked": e["time"], "found": best is not None, "seconds_off": None if best is None else int(best[1])})
        out["extra_events"] += [{"kind": k, "time": t.strftime(F)} for i, (t, k) in enumerate(read) if i not in used]
        cf = [(P(f["start"]), P(f["end"]) + dt.timedelta(seconds=10)) for f in checked["flat"] if t0 <= P(f["start"]) < t1]      # the last flat picture stands for its 10 seconds
        rf = [(a, b + dt.timedelta(seconds=10)) for a, b, _ in rules.join(fl, rules.FLAT_JOIN_S)]
        out["flat"]["checked_min"] += sum((b - a).total_seconds() for a, b in cf) / 60; out["flat"]["read_min"] += sum((b - a).total_seconds() for a, b in rf) / 60
        out["flat"]["agree_min"] += overlap(cf, rf) / 60
        out["alerts"] += [{"rule": a["rule"], "time": a["time"].strftime(F)} for a in rules.alerts(recs, t0)]
    out["flat"] = {k: round(v, 1) for k, v in out["flat"].items()}
    return out


def show(name, r):
    found = [e for e in r["events"] if e["found"]]
    print(f"\n{name}")
    print(f"  events found: {len(found)} of {len(r['events'])}" + (", off by " + ", ".join(f"{abs(e['seconds_off'])} s" for e in found) if found else ""))
    for e in r["events"]:
        if not e["found"]: print(f"    MISSED {e['kind']} at {e['checked']}")
    print(f"  extra events: {len(r['extra_events'])}" + ("".join(f"\n    {e['kind']} at {e['time']}" for e in r["extra_events"])))
    f = r["flat"]; print(f"  flat lying: checked {f['checked_min']} min, read {f['read_min']} min, agree on {f['agree_min']} min")
    print(f"  alerts the rules would send: {len(r['alerts'])}" + ("".join(f"\n    {a['rule']} at {a['time']}" for a in r["alerts"])))
    print(f"  windows not read: {len(r['not_read'])} of {r['windows']}" + ("".join(f"\n    {t}" for t in r["not_read"])))
    print(f"  windows set aside by the rules as misread: {len(r['set_aside'])}" + ("".join(f"\n    {t}" for t in r["set_aside"])))


def selftest():
    ok = True
    def check(name, c):
        nonlocal ok; print(("PASS " if c else "FAIL ") + name); ok = ok and bool(c)
    checked = {"stretches": [{"start": "2026-01-10 21:30:00", "end": "2026-01-10 22:00:00"}],
               "events": [{"kind": "lie_down", "time": "2026-01-10 21:34:00"}, {"kind": "get_up", "time": "2026-01-10 21:55:10"}],
               "flat": [{"start": "2026-01-10 21:40:00", "end": "2026-01-10 21:41:50"}]}
    A = lambda s, sp, ep, ev, fl=(): {"start": "2026-01-10 " + s, "answer": {"start_posture": sp, "end_posture": ep, "events": [{"kind": k, "time": t, "confidence": 0.9} for k, t in ev],
                                                                           "flat_stretches": [{"start": a, "end": b, "confidence": 0.9} for a, b in fl]}}
    right = [A("21:30:00", "standing", "lying_sternal", [("lie_down", "21:34:00")]), A("21:40:00", "lying_flat", "lying_sternal", [], [("21:40:00", "21:41:50")]),
             A("21:50:00", "lying_sternal", "standing", [("get_up", "21:55:10")])]
    r = score(checked, right)
    check("the checked answers scored against themselves: both events found, 0 seconds off, flat agrees in full", [e["seconds_off"] for e in r["events"]] == [0, 0] and r["flat"] == {"checked_min": 2.0, "read_min": 2.0, "agree_min": 2.0} and not r["extra_events"] and not r["alerts"])
    late = [A("21:30:00", "standing", "lying_sternal", [("lie_down", "21:34:40")]), right[1], A("21:50:00", "lying_sternal", "standing", [("get_up", "21:57:00")])]
    r = score(checked, late)
    check("a lie down 40 seconds late is found, a get up 110 seconds late is missed and counted as extra", [e["found"] for e in r["events"]] == [True, False] and r["events"][0]["seconds_off"] == 40 and len(r["extra_events"]) == 1)
    r = score(checked, [right[0], right[2]])
    check("a window with no answer is counted as not read", r["not_read"] == ["2026-01-10 21:40:00"] and r["windows"] == 3)
    r = score(checked, [A("21:30:00", "standing", "standing", []), A("21:40:00", "standing", "standing", []), A("21:50:00", "standing", "standing", [])])
    check("a reading that sees nothing: both events missed, no flat", [e["found"] for e in r["events"]] == [False, False] and r["flat"]["read_min"] == 0)
    r = score(checked, [A("21:30:00", "standing", "standing", []), A("21:40:00", "lying_sternal", "lying_sternal", []), A("21:50:00", "standing", "standing", [])])
    check("a window read as lying between two windows read as standing is shown as set aside, and adds no event", r["set_aside"] == ["2026-01-10 21:40:00"] and not r["extra_events"] and not score(checked, right)["set_aside"])
    r = score(checked, [{"start": "2026-01-10 21:30:00", "answer": {}}, right[1], right[2]])
    check("an empty answer is counted as not read, as the night watch counts it", r["not_read"] == ["2026-01-10 21:30:00"])
    print("SELFTEST " + ("PASS" if ok else "FAIL")); return 0 if ok else 1


def main():
    if "--selftest" in sys.argv: return selftest()
    if len(sys.argv) < 2: print(__doc__); return 0
    night = Path(sys.argv[1]); night = night if night.exists() else HERE / sys.argv[1]
    checked = json.loads((night / "checked.json").read_text())
    print(f"{checked['horse']}, night of {checked['night']}. Checked answers: {checked['status']}")
    files = [Path(f) for f in sys.argv[2:]] or sorted(night.glob("*_answers.json"))
    for f in files:
        d = json.loads(f.read_text()); answers = d["answers"] if isinstance(d, dict) else d
        show(f.name + (": " + d["reader"] if isinstance(d, dict) and d.get("reader") else ""), score(checked, answers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
