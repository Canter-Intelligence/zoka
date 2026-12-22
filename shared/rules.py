#!/usr/bin/env python3
"""rules.py: from the answers for a night of 10 minute recordings to the few phone alerts worth waking for.

Input: a list of (start time, answer) in time order, where each answer is the JSON the video model returned for one
10 minute recording (see prompt.txt), or None for a recording that could not be read.

Alert only when:
  flat      the horse lies flat more than 30 minutes in a row
  roll      a roll straight from standing (within 60 seconds of lying down, or with no lie down read before it);
            the third roll in one lie down; a roll followed by staying down 10 minutes or more
  cycles    down, up and down again within 30 minutes (sent at the second lie down)
  severe    the third lie down within 15 minutes, with a get up between each (sent at that third lie down, in place
            of the "down, up and down again" message for it: one message, not two)
How long the horse is down is not an alert by itself (decided Dec 21 2026): horses differ too much for one limit. Every
lie down and its length is in the morning summary.
Every other event is kept for the morning summary and wakes nobody.

Three things keep a wrong or unclear answer from turning into a false alert or a false "all is well":
  usable()     an answer that is empty, malformed, holds a time that is not a clock time, or says the horse could not
               be seen from start to end, counts as a recording that was NOT read.
  summary()    recordings in which the reader listed a stretch of a minute or more as skipped or cannot_tell are
               named in the morning summary. They do not change the timeline: the video model lists the 10 seconds
               between two pictures around every change as cannot_tell, and has listed a whole recording that way
               while reading the horse as standing in every picture, so the list cannot be taken as "not seen".
  alerts()     a newest recording read as lying from start to end with no event at all, with standing (or nothing)
               before it, is held for one recording: it sends nothing until the next recording shows whether it must
               be set aside. A recording that holds a roll, a lie down or a get up is never held and never set aside.

These limits are a starting point from a small number of checked nights. They are not veterinary advice. Change them
at the top of this file for your own horse.

Both ways of reading the night use this one file. The video model (video-model) returns such an answer itself. The local
software (zoka-local) reads one picture every 10 seconds; answer_from_samples() turns the pictures of one 10 minute
window into the same kind of answer. The local model reads single pictures, so it never reports a roll.

  python3 rules.py --selftest
"""
import datetime as dt

HORSE = "Your horse"
FLAT_S, CYCLE_S = 30 * 60, 30 * 60
SEVERE_N, SEVERE_S = 3, 15 * 60          # this many lie downs within this time, a get up between each
ROLL_FROM_STANDING_S, ROLL_MANY, ROLL_STAY_S = 60, 3, 10 * 60
BRIDGE_S = 660          # one unread recording inside a lie down is bridged
FLAT_JOIN_S, ROLL_JOIN_S = 20, 30
PICTURE_S = 10          # seconds between pictures. The end of a flat stretch is the time of the LAST flat picture, so the stretch lasts until PICTURE_S after it.
def flat_s(a, b): return (b - a).total_seconds() + PICTURE_S          # how long a flat stretch lasted, its last picture counted
UNSURE_S = 60           # a stretch the reader lists as skipped or cannot_tell is named in the summary from this length on
BOUNDARY_S = 30         # two recordings this close are neighbours: a posture change between them is an event
LYING = ("lying_sternal", "lying_flat", "lying")


def clock(t0, hms):
    """A clock time HH:MM:SS from an answer, as a datetime near the recording that starts at t0 (handles midnight)."""
    try: h, m, s = (int(x) for x in str(hms).strip().split(":")[:3])
    except (ValueError, TypeError): return None
    if not (0 <= h <= 23 and 0 <= m <= 59 and 0 <= s <= 59): return None          # 25:00:00 is not a clock time
    t = t0.replace(hour=h, minute=m, second=s, microsecond=0)
    if t < t0 - dt.timedelta(hours=12): t += dt.timedelta(days=1)
    if t > t0 + dt.timedelta(hours=12): t -= dt.timedelta(days=1)
    return t


def st(p): return "lying" if p in LYING else "standing" if p == "standing" else "unknown"


POSTURES = LYING + ("standing", "not_in_view", "cannot_tell")
_T0 = dt.datetime(2000, 1, 1)


def usable(ans):
    """(answer, "") when an answer can be used, or (None, why) when it must count as a recording that was not read.
    Not usable: anything that is not an object, a start or end posture that is missing or not one of the known words,
    an event or flat stretch with a time that is not a clock time, and an answer in which the horse could not be seen
    at the start and at the end and no lie down or get up was seen in between."""
    if not isinstance(ans, dict): return None, "the answer is not an object"
    for k in ("start_posture", "end_posture"):
        if ans.get(k) not in POSTURES: return None, f"{k} is missing or is not a known word"
    for k in ("events", "flat_stretches", "skipped", "cannot_tell"):
        v = ans.get(k)
        if v is not None and (not isinstance(v, list) or any(not isinstance(e, dict) for e in v)): return None, f"{k} is not a list of entries"
    for e in ans.get("events") or []:
        if e.get("kind") not in ("lie_down", "get_up", "roll"): return None, "an event is of an unknown kind"
        if clock(_T0, e.get("time")) is None: return None, "an event has a time that is not a clock time"
    for k in ("flat_stretches", "skipped", "cannot_tell"):
        for f in ans.get(k) or []:
            if clock(_T0, f.get("start")) is None or clock(_T0, f.get("end")) is None: return None, f"an entry of {k} has a time that is not a clock time"
    if st(ans["start_posture"]) == st(ans["end_posture"]) == "unknown" and not [e for e in ans.get("events") or [] if e["kind"] in ("lie_down", "get_up")]:
        return None, f"the horse could not be seen (start: {ans['start_posture']}, end: {ans['end_posture']})"
    return ans, ""


def _moves(ans): return sorted((e for e in ans.get("events") or [] if e.get("kind") in ("lie_down", "get_up")), key=lambda e: str(e.get("time")))
def _rolls(ans): return [e for e in ans.get("events") or [] if e.get("kind") == "roll"]
def _whole(ans):
    """One posture from start to end and NO event of any kind. A recording that holds a roll, a lie down or a get up is
    never held and never set aside: what it reports is judged like any other recording."""
    return isinstance(ans, dict) and not _moves(ans) and not _rolls(ans) and st(ans.get("start_posture")) == st(ans.get("end_posture")) != "unknown"
def _end(ans):
    cur = st(ans.get("start_posture"))
    for e in _moves(ans): cur = "lying" if e["kind"] == "lie_down" else "standing"
    return cur


def held(recs):
    """True when the newest recording must wait for the next one before it may send anything: it is read as lying from
    start to end with no event of any kind (no roll either), and the recording before it ended standing, was not read, or does not exist. That is
    exactly the reading islands() sets aside once the next recording starts standing. Without the wait, a wrong
    recording could send an alert 10 minutes before the rules find out it was wrong."""
    if not recs or not _whole(recs[-1][1]) or st(recs[-1][1].get("start_posture")) != "lying": return False
    if len(recs) == 1: return True
    (ta, a), (tb, _) = recs[-2], recs[-1]
    if not isinstance(a, dict) or abs((tb - ta).total_seconds() - 600) > BOUNDARY_S: return True
    return _end(a) != "lying"


def islands(recs):
    """Start times of recordings read as ONE posture from start to end, with no event of any kind, while the recording before and the
    one after (both read, both neighbours in time) hold the other posture at the joins. A horse cannot change posture
    exactly at both joins, so this is a misreading (seen once in our tests: a horse standing asleep in a blanket, seen from
    behind, was read as lying for one whole recording). Such a recording counts as not read.
    The first recording of a night has nothing before it, so it is judged by the one after it alone: lying from
    start to end, no event, and the next recording starts standing (seen once: the 21:30 recording of the
    benchmark night, a horse standing at the wall in a blanket read as lying). What this gives up: a horse that really
    lay through the whole first recording and got up exactly at the join loses those 10 minutes of lying."""
    out = []
    whole, end = _whole, _end
    if len(recs) > 1:
        (tb, b), (tc, c) = recs[0], recs[1]
        if whole(b) and isinstance(c, dict) and abs((tc - tb).total_seconds() - 600) <= BOUNDARY_S and st(b.get("start_posture")) == "lying" and st(c.get("start_posture")) == "standing": out.append(tb)
    for i in range(1, len(recs) - 1):
        (ta, a), (tb, b), (tc, c) = recs[i - 1], recs[i], recs[i + 1]
        if not (whole(b) and isinstance(a, dict) and isinstance(c, dict)): continue
        if abs((tb - ta).total_seconds() - 600) > BOUNDARY_S or abs((tc - tb).total_seconds() - 600) > BOUNDARY_S: continue
        me = st(b.get("start_posture"))
        if end(a) not in (me, "unknown") and st(c.get("start_posture")) not in (me, "unknown"): out.append(tb)
    return out


def timeline(recs):
    """recs: [(start datetime, answer dict or None)] in time order. Returns the night read from the answers:
    segs [(a, b, 'standing'|'lying'|'unknown')], events [(t, kind, confidence)], flats [(a, b, confidence)]."""
    segs, events, flats = [], [], []
    odd = set(islands(recs))
    recs = [(t, None if t in odd else ans) for t, ans in recs]
    prev = None                                                # (end time, posture at the end) of the recording before
    for i, (t0, ans) in enumerate(recs):
        t1 = t0 + dt.timedelta(seconds=600)
        if i + 1 < len(recs): t1 = min(t1, recs[i + 1][0]) if recs[i + 1][0] > t0 else t1
        if not isinstance(ans, dict):
            segs.append((t0, t1, "unknown")); prev = None; continue
        cur, a = st(ans.get("start_posture")), t0
        # A get up (or lie down) that falls at the end of a recording is in neither answer. When one
        # recording ends lying and the next starts standing (or the other way), that change is an event at the boundary;
        # its confidence is None, which marks it as read from the two postures and not seen directly.
        if prev and abs((t0 - prev[0]).total_seconds()) <= BOUNDARY_S and "unknown" not in (prev[1], cur) and prev[1] != cur:
            events.append((t0, "get_up" if cur == "standing" else "lie_down", None))
        evs = []
        for e in ans.get("events") or []:
            t = clock(t0, e.get("time"))
            if t is None or e.get("kind") not in ("lie_down", "get_up", "roll"): continue
            evs.append((min(max(t, t0), t1), e["kind"], e.get("confidence")))
        mine = []
        for t, kind, conf in sorted(evs, key=lambda x: x[0]):
            events.append((t, kind, conf))
            if kind == "roll": continue
            mine.append((a, t, cur)); a, cur = t, ("lying" if kind == "lie_down" else "standing")
        mine.append((a, t1, cur))
        segs += mine; prev = (t1, mine[-1][2])
        ever_lying = any(s[2] == "lying" for s in mine)
        for f in ans.get("flat_stretches") or []:                      # a flat stretch counts only inside its own recording, and only in a recording that holds lying at all
            fa, fb = clock(t0, f.get("start")), clock(t0, f.get("end"))
            if fa and fb and fb >= fa and ever_lying and fa < t1 and fb >= t0: flats.append((max(fa, t0), min(fb, t1), f.get("confidence")))
    return [s for s in segs if s[1] > s[0]], sorted(events, key=lambda x: x[0]), sorted(flats, key=lambda x: x[0])


def lying_bouts(segs):
    """[(start, end, bridged)]: runs of lying; an unknown stretch of up to BRIDGE_S between two lying stretches is bridged."""
    out, i = [], 0
    while i < len(segs):
        if segs[i][2] != "lying": i += 1; continue
        a, b, bridged, j = segs[i][0], segs[i][1], False, i + 1
        while j < len(segs):
            if segs[j][2] == "lying": b = segs[j][1]; j += 1
            elif (segs[j][2] == "unknown" and (segs[j][1] - segs[j][0]).total_seconds() <= BRIDGE_S
                  and j + 1 < len(segs) and segs[j + 1][2] == "lying"):
                bridged = True; b = segs[j + 1][1]; j += 2
            else: break
        out.append((a, b, bridged)); i = j
    return out


def join(spans, gap_s):
    out = []
    for a, b, c in spans:
        if out and (a - out[-1][1]).total_seconds() <= gap_s: out[-1] = (out[-1][0], max(out[-1][1], b), out[-1][2])
        else: out.append((a, b, c))
    return out


CONFIRM_N = 3           # local pictures: a posture change counts once 3 pictures in a row (30 seconds) show it
FLAT_GAP_S = 20         # local pictures: flat pictures up to this far apart are one flat stretch
NOT_FOUND_MAX = 0.5     # local pictures: a window with more than half its pictures unread ends as cannot_tell


def answer_from_samples(t0, samples, before=None):
    """One 10 minute window read picture by picture, as the same kind of answer the video model gives.
    samples: [(datetime, word)] in time order, word one of standing, lying_sternal, lying_flat, or any other word
    (not_found, unsure, no_view) for a picture that gave no reading.
    before: the posture ("standing" or "lying") at the end of the window before, or None.
    A change of posture counts only when CONFIRM_N pictures in a row show it; its time is the first of them.
    Returns (answer, posture at the end) so the next window can start from it."""
    words = [(t, w) for t, w in samples if w in ("standing", "lying_sternal", "lying_flat")]
    if not samples or len(words) < (1 - NOT_FOUND_MAX) * len(samples):
        return {"start_posture": "cannot_tell", "end_posture": "cannot_tell", "events": [], "flat_stretches": [],
                "skipped": [], "cannot_tell": [{"start": t0.strftime("%H:%M:%S"), "end": (t0 + dt.timedelta(seconds=600)).strftime("%H:%M:%S"),
                                                "reason": "most pictures gave no reading"}]}, None
    state = before or st(words[0][1])
    start, events, run = state, [], []
    for t, w in words:
        s = st(w)
        if s == state: run = []; continue
        run.append(t)
        if len(run) >= CONFIRM_N:
            state = s; events.append({"kind": "lie_down" if s == "lying" else "get_up", "time": run[0].strftime("%H:%M:%S"), "confidence": None, "note": "read from single pictures"}); run = []
    flats, cur = [], None
    for t, w in words:
        if w == "lying_flat" and state_at(events, start, t0, t) == "lying":
            if cur and (t - cur[1]).total_seconds() <= FLAT_GAP_S: cur[1] = t
            else:
                cur = [t, t]; flats.append(cur)
    flats = [f for f in flats if (f[1] - f[0]).total_seconds() >= 20]          # one flat picture alone is not a stretch
    fine = lambda s_, t: ("lying_flat" if any(a <= t <= b for a, b in flats) else "lying_sternal") if s_ == "lying" else s_
    return {"start_posture": fine(start, words[0][0]), "end_posture": fine(state, words[-1][0]), "events": events,
            "flat_stretches": [{"start": a.strftime("%H:%M:%S"), "end": b.strftime("%H:%M:%S"), "confidence": None} for a, b in flats],
            "skipped": [], "cannot_tell": []}, state


def state_at(events, start, t0, t):
    """standing or lying at time t inside a window, from its start posture and its events."""
    cur = start
    for e in events:
        et = clock(t0, e["time"])
        if et and et <= t: cur = "lying" if e["kind"] == "lie_down" else "standing"
    return cur


def summary(recs):
    """The night in plain numbers, for the morning: every lie down with its length, flat stretches, rolls, and the
    recordings that could not be read or were set aside."""
    segs, events, flats = timeline(recs)
    odd = islands(recs)
    rose = lambda b: any(k == "get_up" and abs((t - b).total_seconds()) < 1 for t, k, _ in events)
    def long_(t0, u):
        a, b = clock(t0, u.get("start")), clock(t0, u.get("end"))
        return a is not None and b is not None and (b - a).total_seconds() >= UNSURE_S
    unsure = [t for t, ans in recs if isinstance(ans, dict) and t not in odd and any(long_(t, u) for u in (ans.get("skipped") or []) + (ans.get("cannot_tell") or []))]
    return {"lie_downs": [{"down": a.strftime("%Y-%m-%d %H:%M:%S"), "up_or_last_seen": b.strftime("%Y-%m-%d %H:%M:%S"), "get_up_seen": rose(b),
                           "minutes": round((b - a).total_seconds() / 60, 1), "one_recording_unread_inside": bridged} for a, b, bridged in lying_bouts(segs)],
            "partly_unseen": [t.strftime("%Y-%m-%d %H:%M:%S") for t in unsure],
            "flat": [{"start": a.strftime("%Y-%m-%d %H:%M:%S"), "end": b.strftime("%Y-%m-%d %H:%M:%S"), "minutes": round(flat_s(a, b) / 60, 1)} for a, b, _ in join(flats, FLAT_JOIN_S)],
            "rolls": [t.strftime("%Y-%m-%d %H:%M:%S") for t, k, _ in events if k == "roll"],
            "not_read": [t.strftime("%Y-%m-%d %H:%M:%S") for t, ans in recs if not isinstance(ans, dict)],
            "set_aside": [t.strftime("%Y-%m-%d %H:%M:%S") for t in odd]}


def hm(t): return t.strftime("%-I:%M %p")
def conf_txt(c): return f" (confidence {c:.2f})" if isinstance(c, (int, float)) else ""


def alerts(recs, since):
    """Every alert the night so far calls for: [{key, rule, time, at, title, message}]. `time` is the event's own time,
    `at` the moment to show in the clip. Alerts about anything before `since` are left out."""
    if held(recs): recs = list(recs[:-1]) + [(recs[-1][0], None)]          # wait one recording; see held()
    segs, events, flats = timeline(recs)
    if not segs: return []
    seen_to = segs[-1][1]
    rose = lambda b: any(k == "get_up" and abs((t - b).total_seconds()) < 1 for t, k, _ in events)
    # Still so at the end of what has been read: nothing later was read, and no get up was seen. A flat stretch ends at
    # its last flat picture, so it is still going on only when that is the last picture read (step = PICTURE_S).
    now_ = lambda b, step=0: (seen_to - b).total_seconds() <= step and not any(k == "get_up" and t >= b for t, k, _ in events)
    S = lambda sec: dt.timedelta(seconds=sec)
    hms = lambda t: t.strftime("%-I:%M:%S %p")
    out = []
    bouts = lying_bouts(segs)
    for a, b, c in join(flats, FLAT_JOIN_S):
        mins = int(flat_s(a, b) // 60)
        if flat_s(a, b) > FLAT_S and a >= since:
            out.append({"key": f"flat@{a:%Y%m%d_%H%M%S}", "rule": "flat", "time": a, "at": min(a + S(FLAT_S), seen_to - S(20)),
                        "title": f"{HORSE} flat more than 30 minutes",
                        "message": (f"{HORSE} has been lying flat since {hm(a)}, {mins} minutes so far" if now_(b, PICTURE_S) else f"{HORSE} lay flat from {hm(a)} to {hm(b)}, {mins} minutes") + conf_txt(c) + "."})
    rolls = [(t, c) for t, k, c in events if k == "roll" and t >= since]
    used = set()
    for a, b, _ in bouts:
        mine = [(t, c) for t, c in rolls if a - S(ROLL_JOIN_S) <= t <= b + S(ROLL_JOIN_S)]
        used.update(t for t, _ in mine)
        if not mine: continue
        t, c = mine[0]
        if (t - a).total_seconds() <= ROLL_FROM_STANDING_S and any(abs((e - a).total_seconds()) < 1 and k == "lie_down" for e, k, _ in events):
            out.append({"key": f"rollstand@{t:%Y%m%d_%H%M%S}", "rule": "roll_from_standing", "time": t, "at": t - S(8),
                        "title": f"{HORSE} rolled straight from standing",
                        "message": f"{HORSE} lay down at {hms(a)} and rolled at {hms(t)}, straight from standing" + conf_txt(c) + "."})
        if len(mine) >= ROLL_MANY:
            t, c = mine[ROLL_MANY - 1]
            out.append({"key": f"rolls@{a:%Y%m%d_%H%M%S}", "rule": "rolls_in_one_lie_down", "time": t, "at": t - S(8),
                        "title": f"{HORSE} rolled {ROLL_MANY} times in one lie down",
                        "message": f"{HORSE} has rolled {len(mine)} times since lying down at {hm(a)} (" + ", ".join(hms(x) for x, _ in mine) + ")."})
        for t, c in mine:                                           # a roll, then still down 10 minutes later (one push for the lie-down)
            if (b - t).total_seconds() >= ROLL_STAY_S:
                out.append({"key": f"rollstay@{a:%Y%m%d_%H%M%S}", "rule": "roll_then_stays_down", "time": t, "at": min(t + S(ROLL_STAY_S), seen_to - S(20)),
                            "title": f"{HORSE} rolled and stayed down",
                            "message": f"{HORSE} rolled at {hms(t)} and " + (f"is still down {int((b - t).total_seconds() // 60)} minutes later" if now_(b) else f"stayed down for {int((b - t).total_seconds() // 60)} more minutes" + (f", up at {hm(b)}" if rose(b) else f", last seen down at {hm(b)}")) + conf_txt(c) + "."})
                break
    for t, c in rolls:                                              # a roll with no lie-down read around it
        if t in used or any(0 < (t - u).total_seconds() <= ROLL_JOIN_S for u, _ in rolls): continue
        out.append({"key": f"rollstand@{t:%Y%m%d_%H%M%S}", "rule": "roll_from_standing", "time": t, "at": t - S(8),
                    "title": f"{HORSE} rolled straight from standing",
                    "message": f"{HORSE} rolled at {hms(t)}; no lie-down was read before it" + conf_txt(c) + "."})
    downs = [(t, c) for t, k, c in events if k == "lie_down"]
    ups = [t for t, k, c in events if k == "get_up"]
    for (t1, _), (t2, c2) in zip(downs, downs[1:]):
        if t2 >= since and (t2 - t1).total_seconds() <= CYCLE_S and any(t1 < u < t2 for u in ups):
            u = max(x for x in ups if t1 < x < t2)
            out.append({"key": f"cycles@{t2:%Y%m%d_%H%M%S}", "rule": "cycles", "time": t2, "at": t2 - S(8),
                        "title": f"{HORSE} down, up and down again within 30 minutes",
                        "message": f"{HORSE} lay down at {hm(t1)}, got up at {hm(u)} and lay down again at {hm(t2)}" + conf_txt(c2) + "."})
    for i in range(len(downs) - SEVERE_N + 1):                      # down, up, down, up, down within 15 minutes
        run = downs[i:i + SEVERE_N]; t1, (tn, cn) = run[0][0], run[-1]
        if tn >= since and (tn - t1).total_seconds() <= SEVERE_S and all(any(a < u < b for u in ups) for (a, _), (b, _) in zip(run, run[1:])):
            out.append({"key": f"severe@{tn:%Y%m%d_%H%M%S}", "rule": "severe", "time": tn, "at": tn - S(8),
                        "title": f"{HORSE} down {SEVERE_N} times within 15 minutes",
                        "message": f"{HORSE} has lain down {SEVERE_N} times since {hm(t1)}, getting up in between (" + ", ".join(hms(t) for t, _ in run) + ")" + conf_txt(cn) + ". Go and look now."})
    worst = {x["time"] for x in out if x["rule"] == "severe"}           # the third lie down gets one message, the severe one, not two
    out = [x for x in out if not (x["rule"] == "cycles" and x["time"] in worst)]
    return sorted(out, key=lambda x: x["time"])


def selftest():
    ok = True
    def check(name, c):
        nonlocal ok; print(("PASS " if c else "FAIL ") + name); ok = ok and bool(c)
    D = lambda s: dt.datetime.strptime("2026-01-10 " + s, "%Y-%m-%d %H:%M:%S")
    since = D("00:00:00")
    st_ = lambda p: {"start_posture": p, "end_posture": p, "events": [], "flat_stretches": []}
    R = lambda start, end, evs: {"start_posture": start, "end_posture": end, "events": [{"kind": k, "time": t, "confidence": 0.8} for k, t in evs], "flat_stretches": []}
    rules = lambda recs: [x["rule"] for x in alerts(recs, since)]
    night = [(D("00:40:00"), R("standing", "lying_sternal", [("lie_down", "00:46:16")])), (D("00:50:00"), st_("lying_sternal")), (D("01:00:00"), st_("lying_sternal")),
             (D("01:10:00"), st_("lying_sternal")), (D("01:20:00"), R("lying_sternal", "standing", [("roll", "01:20:16"), ("get_up", "01:20:23")]))]
    check("a healthy lie down: 34 minutes, one roll, up at once: no alert", rules(night) == [])
    long = [(D("01:00:00"), R("standing", "lying_sternal", [("lie_down", "01:04:00")]))] + [(D("01:00:00") + dt.timedelta(minutes=10 * i), st_("lying_sternal")) for i in range(1, 13)]
    check("down 2 hours 6 minutes: no alert; how long a horse is down is not an alert by itself", rules(long) == [] and summary(long)["lie_downs"][0]["minutes"] > 120)
    FL = lambda h, a, b: (D(h), {"start_posture": "lying_flat", "end_posture": "lying_flat", "events": [], "flat_stretches": [{"start": a, "end": b, "confidence": 0.9}]})
    fl = [FL("02:00:00", "02:05:00", "02:10:00"), FL("02:10:00", "02:10:00", "02:20:00"), FL("02:20:00", "02:20:00", "02:30:00"), FL("02:30:00", "02:30:00", "02:36:30")]
    check("flat 31 minutes in a row across four recordings: one alert", rules(fl) == ["flat"])
    check("flat 25 minutes: no alert", rules(fl[:3]) == [])
    check("the end of a flat stretch is its last flat picture: 02:05:00 to 02:06:50 is 12 pictures, 2.0 minutes", summary([FL("02:00:00", "02:05:00", "02:06:50")])["flat"][0]["minutes"] == 2.0)
    check("flat from 02:00:00 with the last flat picture at 02:29:50 is 30 minutes, not more: no alert; one picture more: alert", rules([FL("02:00:00", "02:00:00", "02:10:00"), FL("02:10:00", "02:10:00", "02:20:00"), FL("02:20:00", "02:20:00", "02:29:50")]) == [] and rules([FL("02:00:00", "02:00:00", "02:10:00"), FL("02:10:00", "02:10:00", "02:20:00"), FL("02:20:00", "02:20:00", "02:30:00")]) == ["flat"])
    check("lies down and rolls 20 seconds later: roll straight from standing", rules([(D("03:00:00"), R("standing", "standing", [("lie_down", "03:02:00"), ("roll", "03:02:20"), ("get_up", "03:03:00")]))]) == ["roll_from_standing"])
    check("three rolls in one lie down: one alert", rules([(D("03:00:00"), R("lying_sternal", "standing", [("roll", "03:02:10"), ("roll", "03:04:00"), ("roll", "03:06:00"), ("get_up", "03:07:00")]))]) == ["rolls_in_one_lie_down"])
    check("a roll, then still down 17 minutes later: one alert", rules([(D("03:00:00"), R("lying_sternal", "lying_sternal", [("roll", "03:02:10")])), (D("03:10:00"), st_("lying_sternal"))]) == ["roll_then_stays_down"])
    cy = [(D("04:00:00"), R("standing", "standing", [("lie_down", "04:01:00"), ("get_up", "04:05:00")])), (D("04:10:00"), R("standing", "lying_sternal", [("lie_down", "04:18:00")]))]
    check("down, up and down again within 30 minutes: one alert", rules(cy) == ["cycles"])
    sv = [(D("04:00:00"), R("standing", "standing", [("lie_down", "04:01:00"), ("get_up", "04:03:00"), ("lie_down", "04:06:00"), ("get_up", "04:08:00")])), (D("04:10:00"), R("standing", "lying_sternal", [("lie_down", "04:13:00")]))]
    a_sv = alerts(sv, since)
    check("down three times within 15 minutes, up in between: the severe alert, at the third lie down", [x["rule"] for x in a_sv].count("severe") == 1 and [x for x in a_sv if x["rule"] == "severe"][0]["time"] == D("04:13:00") and "Go and look now" in [x for x in a_sv if x["rule"] == "severe"][0]["message"])
    sv2 = [sv[0], (D("04:10:00"), R("standing", "lying_sternal", [("lie_down", "04:17:00")]))]
    check("the third lie down 16 minutes after the first: not severe (the 30 minute rule still alerts)", "severe" not in rules(sv2) and "cycles" in rules(sv2))
    check("down twice within 15 minutes: not severe", "severe" not in rules(cy) and "severe" not in rules(sv[:1]))
    bd = [(D("05:00:00"), R("standing", "lying_sternal", [("lie_down", "05:03:00")])), (D("05:10:00"), st_("standing"))]
    check("lying at the end of one recording, standing at the start of the next: a get up at the join", [k for _, k, _ in timeline(bd)[1]] == ["lie_down", "get_up"])
    isl = [(D("02:00:00"), st_("standing")), (D("02:10:00"), st_("lying_sternal")), (D("02:20:00"), st_("standing"))]
    check("one whole recording read as lying between two standing ones is not counted", islands(isl) == [D("02:10:00")] and lying_bouts(timeline(isl)[0]) == [])
    first = [(D("21:30:00"), st_("lying_sternal")), (D("21:40:00"), R("standing", "lying_sternal", [("lie_down", "21:49:00")])), (D("21:50:00"), st_("lying_sternal"))]
    check("the 21:30 case: the first recording of a night read as lying, the next starts standing: not counted, one lie down at 21:49", islands(first) == [D("21:30:00")] and [(a, k) for a, k, _ in timeline(first)[1]] == [(D("21:49:00"), "lie_down")] and [a for a, _, _ in lying_bouts(timeline(first)[0])] == [D("21:49:00")])
    check("a first recording read as lying with the next one also lying is kept", islands([(D("21:30:00"), st_("lying_sternal")), (D("21:40:00"), st_("lying_sternal"))]) == [])
    check("a first recording with a lie down in it is kept even when the next starts standing", islands(bd) == [])
    check("a first recording read as standing with the next one starting lying is kept (only lying is the known misreading)", islands([(D("21:30:00"), st_("standing")), (D("21:40:00"), st_("lying_sternal"))]) == [])
    check("a first recording with nothing read after it is kept", islands([(D("21:30:00"), st_("lying_sternal")), (D("21:40:00"), None)]) == [] and islands([(D("21:30:00"), st_("lying_sternal"))]) == [])
    check("standing all night: no alert", rules([(D("01:00:00"), st_("standing")), (D("01:10:00"), st_("standing"))]) == [])
    T = lambda s: D(s)
    grid = lambda a, n, w: [(T(a) + dt.timedelta(seconds=10 * k), w) for k in range(n)]
    smp = grid("06:00:00", 20, "standing") + grid("06:03:20", 40, "lying_sternal")
    ans, end = answer_from_samples(T("06:00:00"), smp)
    check("single pictures: standing then lying gives one lie down at the first lying picture", [(e["kind"], e["time"]) for e in ans["events"]] == [("lie_down", "06:03:20")] and end == "lying")
    smp = grid("06:10:00", 30, "lying_sternal"); smp[10] = (smp[10][0], "standing"); smp[11] = (smp[11][0], "standing")
    ans, end = answer_from_samples(T("06:10:00"), smp, before="lying")
    check("single pictures: two wrong pictures in a row do not make a get up", ans["events"] == [] and end == "lying")
    smp = grid("06:20:00", 12, "lying_sternal") + grid("06:22:00", 12, "lying_flat") + grid("06:24:00", 36, "lying_sternal")
    ans, end = answer_from_samples(T("06:20:00"), smp, before="lying")
    check("single pictures: a flat stretch with its start and end", [(f["start"], f["end"]) for f in ans["flat_stretches"]] == [("06:22:00", "06:23:50")])
    smp = grid("06:30:00", 20, "standing") + grid("06:33:20", 40, "not_found")
    ans, end = answer_from_samples(T("06:30:00"), smp, before="standing")
    check("single pictures: horse not found in most pictures is cannot_tell, not standing", ans["start_posture"] == "cannot_tell" and end is None)
    smp = grid("06:30:00", 20, "standing") + grid("06:33:20", 40, "unsure")
    check("single pictures: most pictures too unsure to count is cannot_tell as well, and not usable as a reading", answer_from_samples(T("06:30:00"), smp, before="standing")[0]["start_posture"] == "cannot_tell" and usable(answer_from_samples(T("06:30:00"), smp)[0])[0] is None)
    # an outside review, blocker 5: answers that must not count as read, and times that are not clock times
    bad = R("standing", "standing", [("lie_down", "25:00:00")])
    check("an event at 25:00:00 is not a clock time: no crash, and the answer is not usable", clock(D("20:00:00"), "25:00:00") is None and timeline([(D("20:00:00"), bad)])[1] == [] and usable(bad)[0] is None)
    check("an empty answer, and an answer that is not an object, are not usable", usable({})[0] is None and usable([])[0] is None and usable(None)[0] is None)
    check("cannot_tell or not_in_view from start to end with no event is not usable, and says why", usable(st_("cannot_tell"))[0] is None and "could not be seen" in usable(st_("not_in_view"))[1])
    check("an ordinary answer is usable as it is", usable(night[0][1]) == (night[0][1], "") and usable(st_("standing"))[0] is not None)
    part = dict(st_("lying_sternal"), cannot_tell=[{"start": "02:03:00", "end": "02:05:50", "reason": "dark"}])
    short = dict(st_("lying_sternal"), cannot_tell=[{"start": "02:03:00", "end": "02:03:10", "reason": "between two pictures"}])
    check("the summary names a recording with a stretch of a minute or more the reader was unsure of, and not one with the 10 seconds between two pictures", summary([(D("02:00:00"), part)])["partly_unseen"] == ["2026-01-10 02:00:00"] and summary([(D("02:00:00"), short)])["partly_unseen"] == [])
    # blocker 6: a whole recording read as lying waits for the next one
    wr = [(D("20:00:00"), R("standing", "standing", [("lie_down", "20:01:00"), ("get_up", "20:05:00")])), (D("20:10:00"), st_("lying_sternal")), (D("20:20:00"), st_("standing"))]
    check("down 20:01, up 20:05, then a whole recording read as lying: nothing is sent yet", held(wr[:2]) and rules(wr[:2]) == [])
    check("the next recording starts standing: the lying one is set aside, and nothing was ever sent", rules(wr) == [] and islands(wr) == [D("20:10:00")])
    wr2 = wr[:2] + [(D("20:20:00"), st_("lying_sternal"))]
    check("the next recording is lying too: the alert is sent then, one recording later", not held(wr2) and rules(wr2) == ["cycles"])
    check("the next recording could not be read: the alert is sent then, not held for ever", rules(wr[:2] + [(D("20:20:00"), None)]) == ["cycles"])
    check("a recording that holds a real lie down is never held", not held(cy) and rules(cy) == ["cycles"])
    check("a lying recording after a lying one is not held", not held(long))
    # item 31: the words of an alert say only what was seen
    rs = [(D("03:00:00"), R("lying_sternal", "lying_sternal", [("roll", "03:02:10")])), (D("03:10:00"), st_("lying_sternal"))]
    msg = alerts(rs + [(D("03:20:00"), None), (D("03:30:00"), None)], since)[0]["message"]
    check("a lie down that ends in recordings that could not be read is not called up", "last seen down" in msg and "up at" not in msg)
    check("a lie down that ends with a get up is called up", "up at" in alerts(rs + [(D("03:20:00"), R("lying_sternal", "standing", [("get_up", "03:22:00")]))], since)[0]["message"])
    over = fl + [(D("02:40:00"), R("lying_sternal", "standing", [("get_up", "02:41:00")]))]
    going = fl[:3] + [FL("02:30:00", "02:30:00", "02:39:50")]
    check("a flat stretch that has ended is not described as going on", "so far" in alerts(going, since)[0]["message"] and "so far" not in alerts(over, since)[0]["message"] and "lay flat from" in alerts(over, since)[0]["message"])
    sm = summary(night)
    check("the summary says whether the get up was seen", sm["lie_downs"][0]["get_up_seen"] is True and summary(rs + [(D("03:20:00"), None), (D("03:30:00"), None)])["lie_downs"][0]["get_up_seen"] is False)
    check("summary: one lie down of 34 minutes and one roll", len(sm["lie_downs"]) == 1 and 33 < sm["lie_downs"][0]["minutes"] < 35 and len(sm["rolls"]) == 1)
    # the second outside review (Dec 21 2026). Each one failed before its fix.
    r3 = [(D("20:00:00"), st_("standing")), (D("20:10:00"), R("lying_sternal", "lying_sternal", [("roll", "20:11:00"), ("roll", "20:12:00"), ("roll", "20:13:00")])), (D("20:20:00"), st_("standing"))]
    check("a recording read as lying with three rolls in it is not held: the rolls are judged at once", not held(r3[:2]) and "rolls_in_one_lie_down" in rules(r3[:2]))
    check("and it is not set aside when the next recording starts standing: the rolls stay in the alerts and in the summary", islands(r3) == [] and "rolls_in_one_lie_down" in rules(r3) and len(summary(r3)["rolls"]) == 3)
    check("a recording read as lying with no event at all between two standing ones is still set aside", islands(isl) == [D("02:10:00")])
    three = [(D("20:00:00"), R("standing", "lying_sternal", [("lie_down", "20:01:00"), ("get_up", "20:02:00"), ("lie_down", "20:03:00"), ("get_up", "20:04:00"), ("lie_down", "20:05:00")]))]
    a3 = alerts(three, since)
    check("down 20:01, 20:03 and 20:05 with a get up between each: one message at the second lie down, and ONE at the third (the severe one), not two", [(x["rule"], x["time"]) for x in a3] == [("cycles", D("20:03:00")), ("severe", D("20:05:00"))])
    check("the severe message tells you to go and look once", [x for x in a3 if x["rule"] == "severe"][0]["message"].count("Go and look") == 1)
    ended = fl[:3] + [(D("02:30:00"), {"start_posture": "lying_flat", "end_posture": "lying_sternal", "events": [], "flat_stretches": [{"start": "02:30:00", "end": "02:39:30", "confidence": 0.9}]})]
    check("a flat stretch whose last flat picture is 30 seconds before the end of what was read has ended: it is not described as going on", "so far" not in alerts(ended, since)[0]["message"] and "lay flat from" in alerts(ended, since)[0]["message"])
    up = [(D("03:00:00"), R("lying_sternal", "lying_sternal", [("roll", "03:02:10")])), (D("03:10:00"), R("lying_sternal", "standing", [("get_up", "03:19:50")]))]
    check("a horse that got up 10 seconds before the end of the recording is not called still down", "still down" not in alerts(up, since)[0]["message"] and "up at" in alerts(up, since)[0]["message"])
    wild = [(D("20:00:00"), {"start_posture": "standing", "end_posture": "standing", "events": [], "flat_stretches": [{"start": "20:00:00", "end": "21:00:00", "confidence": 0.9}]})]
    check("a flat stretch of an hour inside an answer for 10 minutes of standing is not counted: no flat time and no alert", summary(wild)["flat"] == [] and rules(wild) == [])
    over = [(D("02:00:00"), {"start_posture": "lying_flat", "end_posture": "lying_flat", "events": [], "flat_stretches": [{"start": "02:00:00", "end": "03:00:00", "confidence": 0.9}]})]
    check("a flat stretch that runs past the end of its own recording counts only to the end of that recording", summary(over)["flat"][0]["end"] == "2026-01-10 02:10:00" and rules(over) == [])
    print("SELFTEST " + ("PASS" if ok else "FAIL")); return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest() if "--selftest" in sys.argv else print(__doc__) or 0)
