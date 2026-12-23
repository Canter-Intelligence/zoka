#!/usr/bin/env python3
"""night.py: the night watch both ways of reading share.

Through the night it keeps one small picture every 10 seconds, hands each finished 10 minute window to a reader
(the local posture model in zoka-local, or the video model in video-model), keeps the answer, and lets rules.py decide
whether anything is worth a message to your phone. In the morning it writes a summary of the night.

It also keeps the newest picture and a short status file for the horse page.

The two programs that use it are zoka-local/watch.py and video-model/watch.py. Settings are in settings.json beside
each of them (copy settings.example.json).

  python3 night.py --selftest        checks that a broken settings file is reported with the right line, how a watch
                                     started in the middle of its hours counts its windows, that a message which
                                     cannot be sent is kept and tried again, and that an answer which says nothing
                                     never counts as a window read, and that a page folder, a log or an answer file
                                     that cannot be written never stops the watch
"""
import datetime as dt, json, re, shutil, signal, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import notify, pictures, rules

F = "%Y-%m-%d %H:%M:%S"
QUIET_S = 32 * 60            # no window read for this long after the last one was due: one "watch is down" message (about 40 minutes after the last good window ended)
STALE_S = 90                 # no new picture for this long: the camera reader is stopped and started again
KEEP_PICTURES_H = 24         # pictures, and the window videos of the optional upgrade, are deleted after this many hours
RETRY_S = (60, 60, 120, 300) # a message that could not be sent is tried again after these waits, then every 5 minutes
GIVE_UP_H = 24               # and given up, out loud, after this many hours
FROZEN_MIN = 30              # a window with fewer different pictures than this shows a frozen view and is not read
DISK_LOW_GB = 2.0


def write_json(path, obj, indent=None):
    """Written beside the file and then moved into place, so a power cut never leaves half a file behind."""
    path = Path(path); tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=indent) + "\n"); tmp.replace(path)


def read_json(path, default, loud=print):
    """A file of the watch's own that cannot be read (cut short by a power loss, for example) is moved aside and said out
    loud, and the watch goes on from `default`. It must never keep the watch from starting."""
    path = Path(path)
    try: return json.loads(path.read_text())
    except FileNotFoundError: return default
    except (OSError, ValueError) as e:
        aside = path.with_name(path.name + ".unreadable")
        try: path.replace(aside)
        except OSError: pass
        loud(f"{path.parent.name}/{path.name} could not be read ({type(e).__name__}). It was moved aside as {aside.name} and the watch goes on without it."); return default


def explain(text, err):
    """A broken settings file, in plain words: which line, and what is most likely wrong with it."""
    lines = text.splitlines()
    show = lambda n: "" if not 1 <= n <= len(lines) or "password" in lines[n - 1] else f"\n    line {n} reads:  {lines[n - 1].strip()}"
    n, msg = err.lineno, err.msg
    before = text[:err.pos].rstrip(); prev = before.count("\n") + 1          # the line of the last thing written before the problem
    at = text[err.pos:err.pos + 1]
    if msg.startswith("Expecting ',' delimiter"):
        if prev < n: return f"line {prev} should end with a comma." + show(prev)
        return f"something is missing on line {n}, most likely a comma or a quote mark." + show(n)
    if msg.startswith("Expecting property name"):
        if at == "}" and before.endswith(","): return f"line {prev} is the last line before the closing bracket, so it must not end with a comma. Take that comma away." + show(prev)
        return f"on line {n} the name at the start of the line must be between quote marks." + show(n)
    if msg.startswith("Illegal trailing comma"): return f"line {prev} is the last line before the closing bracket, so it must not end with a comma. Take that comma away." + show(prev)
    if msg.startswith("Unterminated string") or msg.startswith("Invalid control character"): return f"a closing quote mark is missing on line {n}." + show(n)
    if msg.startswith("Expecting ':' delimiter"): return f"on line {n} a colon or a quote mark is missing after the name." + show(n)
    if msg.startswith("Expecting value"): return f"on line {n} the part after the colon is missing or has lost a quote mark." + show(n)
    if msg.startswith("Extra data"): return f"line {n} has something after the final closing bracket. Remove it." + show(n)
    return f"the problem is on line {n} or the line above it." + show(n)


def straight(text):
    """Some editors turn the straight quote marks of a settings file into curly ones as you type. A file that cannot
    be read as it is gets its curly double quote marks read as straight ones; a file that reads as it is stays untouched."""
    try: json.loads(text); return text
    except ValueError: return text.translate({0x201C: '"', 0x201D: '"', 0x201E: '"', 0x201F: '"'})


ALL_DAY = "07:00"          # the local watch reads all day unless hours are set: night_start and night_end hold the same time, and a new day begins then


def all_day(s):
    """True when night_start and night_end are the same time: the watch reads all day, every day, and a new day begins at that time."""
    return s.get("night_start", "20:00") == s.get("night_end", "07:00")


def hours(s):
    """The hours of the watch, in words."""
    return f"all day, every day (a new day begins at {s.get('night_end', '07:00')})" if all_day(s) else f"{s.get('night_start', '20:00')} to {s.get('night_end', '07:00')}"


def problems(text, all_day=False):
    """What is wrong with the text of a settings file: a list of plain sentences, empty when it is fine. all_day: the
    same time on both lines is allowed and means all day (the local watch); without it that is refused (the video model,
    which costs money for every 10 minutes it reads)."""
    text = straight(text)
    try: s = json.loads(text)
    except json.JSONDecodeError as e: return [explain(text, e)]
    if not isinstance(s, dict): return ["the file must begin with { and end with }."]
    out = []
    lines = text.splitlines(); where = lambda k: next((f"line {i}: " for i, l in enumerate(lines, 1) if f'"{k}"' in l), "")
    for k in ("night_start", "night_end"):
        v = s.get(k, ALL_DAY if all_day else "20:00")
        if not (isinstance(v, str) and re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", v)): out.append(f'{where(k)}{k} must be a time between quote marks, like "20:00".')
    hm = lambda k: s.get(k, ALL_DAY if all_day else "20:00" if k == "night_start" else "07:00")
    if not out:
        for k in ("night_start", "night_end"):                       # windows are 10 minutes long and start on the hour marks; a time in between would be rounded without a word
            if int(hm(k).split(":")[1]) % 10: out.append(f'{where(k)}{k} must be on a 10 minute mark, like "20:00" or "20:10", not "{hm(k)}".')
        a, b = (int(hm(k).split(":")[0]) * 60 + int(hm(k).split(":")[1]) for k in ("night_start", "night_end"))
        if a == b and not all_day: out.append(f'{where("night_end")}night_start and night_end are the same time. Give the hour the watch should begin and the hour it should end.')
    for k in ("horse", "horse_id", "camera_address", "camera_user", "camera_password", "ntfy_topic"):
        if k in s and not isinstance(s[k], str): out.append(f"{where(k)}{k} must be between quote marks.")
    if isinstance(s.get("horse_id"), str) and not re.fullmatch(r"[A-Za-z0-9_-]+", s["horse_id"]): out.append(f"{where('horse_id')}horse_id must be one short word of letters and digits, with no spaces, like horse1.")
    if "alerts" in s and "ntfy_topic" not in s: out.append(f'{where("alerts")}the alerts line is from an older settings file. Replace it with a line  "ntfy_topic": "",')
    return out


def load_settings(path, all_day=False):
    p = Path(path)
    if not p.exists(): sys.exit(f"{p.name} is missing: copy settings.example.json to settings.json and fill it in (see the guide)")
    text = p.read_text(encoding="utf-8", errors="replace"); bad = problems(text, all_day)
    if bad: sys.exit(f"{p.name} cannot be used as it is. Nothing was started.\n  " + "\n  ".join(bad) + "\nChange only the words between the quote marks, and keep every quote mark and comma.")
    s = json.loads(straight(text)); s["_folder"] = str(p.resolve().parent)
    if all_day: s.setdefault("night_start", ALL_DAY); s.setdefault("night_end", ALL_DAY)
    return s


def camera_url(s):
    """The stream address with the camera's user name and password put in (they are kept as separate settings).
    A camera_address that is the path of a video file is a recorded video standing in for a camera; a path that does
    not begin with / is looked for from the folder of the settings file."""
    url, user, pw = s.get("camera_address", "").strip(), s.get("camera_user", ""), s.get("camera_password", "")
    if url and "://" not in url: return str((Path(s["_folder"]) / Path(url).expanduser()).resolve())
    if user and "://" in url and "@" not in url:
        from urllib.parse import quote
        a, b = url.split("://", 1); url = f"{a}://{quote(user, safe='')}:{quote(pw, safe='')}@{b}"
    return url


def stand_in(s):
    """True when camera_address names a recorded video file and not a camera."""
    url = (s.get("camera_address") or "").strip()
    return bool(url) and "://" not in url and "CAMERA_ADDRESS" not in url


def camera_missing(s):
    """A sentence when there is nothing to watch yet, or "" when there is."""
    url = camera_url(s)
    if not url or "CAMERA_ADDRESS" in url: return "camera address NOT set (camera_address in settings.json)"
    if "://" not in url and not Path(url).is_file(): return f"the video file named in camera_address was not found: {url}"
    return ""


def night_of(now, s):
    """(start, end) of the night that `now` belongs to, or of the next one."""
    h1, m1 = (int(x) for x in s.get("night_start", "20:00").split(":")); h2, m2 = (int(x) for x in s.get("night_end", "07:00").split(":"))
    start = now.replace(hour=h1, minute=m1, second=0, microsecond=0); end = now.replace(hour=h2, minute=m2, second=0, microsecond=0)
    if end <= start:
        if now < end: start -= dt.timedelta(days=1)
        else: end += dt.timedelta(days=1)
    elif now >= end:                                                 # hours within one day, and today's are over: the next ones are tomorrow's
        start += dt.timedelta(days=1); end += dt.timedelta(days=1)
    return start, end


def by_when(s):
    """One hour after the end of the night, in words: "8 AM" for a night that ends at 07:00."""
    h, m = (int(x) for x in s.get("night_end", "07:00").split(":")); h = (h + 1) % 24
    return f"{h % 12 or 12}{'' if m == 0 else f':{m:02d}'} {'AM' if h < 12 else 'PM'}"


def check_camera(s):
    """For --check: say whether the camera address is set, and if it is, take one picture so the view can be looked at."""
    url, missing = camera_url(s), camera_missing(s)
    if missing: print(missing); return
    dst = Path(s["_folder"]) / "test.jpg"; why = pictures.one_picture(url, dst)
    if "://" not in url: print("camera: TEST. A recorded video is standing in for the camera; messages and the horse page will be marked as a test")
    print(f"camera: one picture saved as {dst.name} beside the settings; open it and check that the whole stall floor is in view" if not why else f"camera: NO picture ({why})")


def test_message(s):
    """One test message to the phone, so that phone alerts can be tried without waiting for a night. Returns what to tell the person."""
    if not (s.get("ntfy_topic") or "").strip(): return 'No test message was sent: the ntfy_topic line in settings.json is empty. Put your topic name between its quote marks first.'
    how = notify.send(s, "TEST from Zoka", "This is a test message from your barn computer. If you can read it on your phone, phone alerts work.", urgent=True, quiet=True)
    if how == "sent": return "The test message was sent. It should appear on your phone within a few seconds. If it does not, the topic name in the ntfy app and the one in settings.json are not the same."
    return f"The test message could NOT be sent ({how}). Is this computer connected to the internet?"


class Night:
    def __init__(self, settings, read_window, label, out=None):
        self.s, self.read_window = settings, read_window
        rules.HORSE = settings.get("horse", "Your horse")
        self.stand_in = stand_in(settings)            # a recorded video in place of the camera: kept apart and marked as a test everywhere
        self.label = label + (" (TEST: a recorded video, not a camera)" if self.stand_in else "")
        self.root = Path(out) if out else Path(settings["_folder"]) / (settings.get("data_folder", "run") + ("-recorded-video" if self.stand_in else ""))
        self.pics = self.root / "pictures"            # made when a watch or a trial starts, not before
        self.dir = None; self.end = None; self.recs = []; self.sent = set(); self.messages = []; self.last_read = None; self.down_said = False
        self.began = None; self.before = set()        # when the watch first ran for this night, and the windows before that
        self.pending = None; self.told = set(); self.morning_done = False; self.last_note = ""
        self.clock = dt.datetime.now; self.launched = None
        self.log_lost = False; self.write_trouble = ""    # a log or a file of the watch's own that could not be written

    # ---- problems are said out loud, once each, and logged
    def problem(self, text):
        if text in self.told: return
        self.told.add(text); print("PROBLEM: " + text, flush=True)
        if self.dir is not None: self.log(type="problem", text=text)

    def keep(self, what, write):
        """One write of the watch's own files. A write that fails (a full disk, a folder that cannot be written) is said
        out loud and never stops what comes after it: reading, alerts and messages go on from what is held in memory."""
        try: write(); return True
        except OSError as e:
            self.write_trouble = f"{what} could not be written ({type(e).__name__}: {e.strerror or e})"
            self.problem(self.write_trouble + ". The watch goes on. Is the disk full?"); return False

    def guarded(self, what, do, *a):
        """One part of a pass of the watch. A part that fails is said out loud and the other parts still run."""
        try: return do(*a)
        except Exception as e:
            self.problem(f"{what} failed ({type(e).__name__}: {pictures.redact(e, camera_url(self.s))}). The rest of the watch goes on, and this is tried again on the next pass.")
            if isinstance(e, OSError): self.write_trouble = f"{what} failed ({type(e).__name__}: {e.strerror or type(e).__name__})"

    # ---- one night's folder and what was already done in it
    def open(self, start, end=None):
        self.start, self.end = start, end
        self.dir = self.root / f"night_{start:%Y-%m-%d_%H%M}"; (self.dir / "answers").mkdir(parents=True, exist_ok=True)       # the start hour is in the name: a trial in the afternoon and the real night of the same date never share a folder
        self.recs = []
        for f in sorted((self.dir / "answers").glob("*.json")):
            d = read_json(f, None, self.problem)
            if not isinstance(d, dict) or "start" not in d: continue          # a file cut short by a power loss was moved aside; its window is read again
            self.recs.append((dt.datetime.strptime(d["start"], F), rules.usable(d.get("answer"))[0]))
        self.sent = set(read_json(self.dir / "sent.json", [], self.problem))
        if self.pending is None: self.pending = read_json(self.root / "undelivered.json", [], self.problem)
        self.messages = []; self.last_read = None; self.down_said = False; self.began = None; self.before = set(); self.last_note = ""
        self.morning_done = "morning" in self.sent or self._waiting("morning")

    def first_start(self, now):
        """When the watch first ran for this night. Kept in the night's folder, so stopping and starting again later does not move it."""
        f = self.dir / "watch_started.txt"
        first = self.start if self.recs else now                      # answers already there and no note: the watch ran before, so nothing is called "before the watch started"
        if not f.exists() and not self.keep("the note of when the watch started", lambda: f.write_text(first.strftime(F) + "\n")): self.began = first; return first
        try: self.began = dt.datetime.strptime(f.read_text().strip(), F)
        except (ValueError, OSError): self.began = self.start; self.problem("watch_started.txt could not be read; the whole night is counted")
        return self.began

    def log(self, night=None, **kw):
        """One line in the night's log. A log that cannot be written must never stop the watch: it is said once, and what
        the watch does is still printed."""
        try:
            with open(self.root / (night or self.dir.name) / "log.jsonl", "a") as f: f.write(json.dumps({"time": dt.datetime.now().strftime(F), **kw}) + "\n")
        except OSError as e:
            if not self.log_lost: self.log_lost = True; self.write_trouble = f"the log could not be written ({type(e).__name__}: {e.strerror or e})"; print("PROBLEM: " + self.write_trouble + ". The watch goes on; what it does is only printed until this is fixed. Is the disk full?", flush=True)

    # ---- messages: sent, or kept and tried again. Never marked sent unless they went through.
    def _waiting(self, key): return any(p["key"] == key and p["night"] == self.dir.name for p in self.pending or [])

    def _mark_sent(self, night, key):
        if night == self.dir.name: self.sent.add(key); keys = self.sent
        else: keys = set(read_json(self.root / night / "sent.json", [], self.problem)) | {key}
        self.keep("the list of messages sent", lambda: write_json(self.root / night / "sent.json", sorted(keys)))

    def say(self, key, title, message, urgent=True, send=True):
        if key in self.sent or self._waiting(key): return
        if self.stand_in: title, message = "TEST " + title, "TEST with a recorded video, not a camera. " + message
        if send: how = notify.send(self.s, title, message, urgent)
        else: how = "printed"; print(f"MESSAGE (not sent, replay): {title}: {message}", flush=True)
        self.messages.append({"key": key, "title": title, "message": message, "result": how})
        if how.startswith("failed"):                                  # NOT delivered: say so, keep it, try again (retry() below)
            now = self.clock()
            print(f"MESSAGE NOT DELIVERED ({how}); it is kept and will be tried again: {title}", flush=True)
            self.pending.append({"night": self.dir.name, "key": key, "title": title, "message": message, "urgent": urgent, "first": now.strftime(F), "tries": 1,
                                 "next": (now + dt.timedelta(seconds=RETRY_S[0])).strftime(F), "topic": (self.s.get("ntfy_topic") or "").strip()})
            self.keep("the list of messages still to send", lambda: write_json(self.root / "undelivered.json", self.pending))
            self.log(type="message_failed", key=key, title=title, message=message, result=how); return
        self._mark_sent(self.dir.name, key); self.log(type="message", key=key, title=title, message=message, result=how)

    def retry(self, now=None):
        """Tries every undelivered message again: after 1 minute, 1 more, 2 more, then every 5 minutes, for 24 hours. A message
        that arrives more than 5 minutes late says so and gives the time it was written."""
        now = now or self.clock(); keep, changed = [], False
        for p in self.pending or []:
            P = lambda k: dt.datetime.strptime(p[k], F)
            if now < P("next"): keep.append(p); continue
            changed = True; late = (now - P("first")).total_seconds()
            if late > GIVE_UP_H * 3600:
                print(f"MESSAGE NEVER DELIVERED in {GIVE_UP_H} hours, given up: {p['title']}: {p['message']}", flush=True)
                self.log(night=p["night"], type="message_given_up", key=p["key"], title=p["title"], tries=p["tries"]); continue
            text = p["message"] if late <= 300 else f"DELAYED: written at {P('first'):%H:%M on %b %-d}, it could not be sent until now. " + p["message"]
            to = dict(self.s, ntfy_topic=p["topic"]) if p.get("topic") else self.s          # a kept message goes to the topic it was written for, also after the settings changed
            how = notify.send(to, p["title"], text, p["urgent"], tries=1, quiet=True); p["tries"] += 1
            if how == "printed": how = "failed: no topic is set, so it cannot reach a phone"          # never counted as delivered
            if how.startswith("failed"):
                p["next"] = (now + dt.timedelta(seconds=RETRY_S[min(p["tries"] - 1, len(RETRY_S) - 1)])).strftime(F); keep.append(p)
                print(f"MESSAGE STILL NOT DELIVERED (try {p['tries']}, {how}): {p['title']}", flush=True)
                self.log(night=p["night"], type="message_failed", key=p["key"], title=p["title"], result=how, tries=p["tries"]); continue
            print(f"MESSAGE DELIVERED LATE (try {p['tries']}): {p['title']}: {text}", flush=True)
            self._mark_sent(p["night"], p["key"]); self.log(night=p["night"], type="message", key=p["key"], title=p["title"], message=text, result=how, tries=p["tries"])
        if changed: self.pending = keep; self.keep("the list of messages still to send", lambda: write_json(self.root / "undelivered.json", keep))

    # ---- one window
    def window(self, t0, send=True):
        if any(t == t0 for t, _ in self.recs) or t0 in self.before: return
        pics, n = pictures.filled(pictures.window_pictures(self.pics, t0))
        if pics is None and self.began and t0 < self.began:          # the watch was not running yet: not a window that failed, and not counted
            self.before.add(t0); self.log(type="window", start=t0.strftime(F), read=False, note="before the watch started"); return
        answer, note, unusable = None, f"{n} of 60 pictures missing", None
        if pics is not None:
            different = pictures.distinct(pics)
            if different < FROZEN_MIN:                                # the same picture under new clock times: nothing was seen, so nothing is read (or paid for)
                note = f"the camera picture did not change: {different} different pictures in 60 (a frozen or repeated view)"
            else:
                try: answer, note = self.read_window(t0, pics)
                except (Exception, SystemExit) as e: answer, note = None, f"reader failed: {type(e).__name__}: {e}"
                if answer is not None:
                    unusable = answer; answer, why = rules.usable(answer)
                    if answer is None: note = f"the answer could not be used: {why}" + (f" ({note})" if note else "")
                    else: unusable = None
                if n: note = f"{note}; {n} missing pictures were filled with the picture before"
        rec = {"start": t0.strftime(F), "reader": self.label, "answer": answer, "note": note}
        if unusable is not None: rec["unusable_answer"] = unusable
        self.keep(f"the answer for the window of {t0:%H:%M}", lambda: write_json(self.dir / "answers" / f"{t0:%Y-%m-%d_%H-%M-%S}.json", rec, indent=1))
        self.recs.append((t0, answer)); self.recs.sort(key=lambda r: r[0])
        self.log(type="window", start=t0.strftime(F), read=answer is not None, note=note)
        if answer is not None: self.last_read = t0 + dt.timedelta(seconds=pictures.WINDOW_S); self.down_said = False
        else: self.last_note = note; print(f"window {t0:%H:%M} NOT read: {note}", flush=True)
        try: found = rules.alerts(self.recs, self.start)
        except Exception as e:
            found = []; self.problem(f"the alert rules failed on tonight's answers ({type(e).__name__}: {e}). No alert can be worked out until this is fixed.")
            self.say("rules", f"{rules.HORSE}: the alert rules failed", "The watch is reading, but its alert rules failed on tonight's answers, so no alert can be worked out. The horse is not being watched for alerts. Look at the watch's log.", send=send)
        for a in found:
            self.say(a["key"], a["title"], a["message"] + ("" if "Go and look" in a["message"] else " Go and look."), send=send)

    def morning(self, send=True):
        sm = rules.summary(self.recs); sm.update({"night": f"{self.start:%Y-%m-%d}", "reader": self.label, "windows_read": sum(1 for _, a in self.recs if a is not None),
                                                  "windows": len(self.recs), "messages": self.messages})
        late = self.began is not None and self.began > self.start + dt.timedelta(seconds=pictures.WINDOW_S)
        if late: sm["watch_started"] = self.began.strftime(F)
        self.keep("the morning summary file", lambda: write_json(self.dir / "morning.json", sm, indent=1))
        horse = rules.HORSE
        if sm["lie_downs"]:
            parts = [f"down {x['down'][11:16]} " + (f"to {x['up_or_last_seen'][11:16]}" if x["get_up_seen"] else f"and last seen down {x['up_or_last_seen'][11:16]}") + f" ({round(x['minutes'])} min" + (", one recording inside it not read" if x["one_recording_unread_inside"] else "") + ")" for x in sm["lie_downs"]]
            text = f"{horse}: {len(parts)} lie down{'s' if len(parts) != 1 else ''}: " + "; ".join(parts) + "."
        else: text = f"{horse}: no lie down read."
        flat = sum(x["minutes"] for x in sm["flat"])
        if flat: text += f" Flat {round(flat)} min in all."
        if sm["rolls"]: text += f" Rolls: {len(sm['rolls'])}."
        text += f" {sm['windows_read']} of {sm['windows']} windows read."
        many = lambda k, one, more: "" if not sm[k] else f" {len(sm[k])} {one if len(sm[k]) == 1 else more}."
        text += many("set_aside", "window was set aside as a misreading", "windows were set aside as misreadings") + many("partly_unseen", "window holds a stretch the reader was unsure of", "windows hold a stretch the reader was unsure of")
        failed = sum(1 for m in self.messages if m["result"].startswith("failed"))
        if failed: text += f" {failed} message{'s' if failed != 1 else ''} of this night could not be sent when written."
        if late: text += f" The watch started at {self.began:%H:%M}; the time before that is not counted."
        text += f" If you have no morning message by {by_when(self.s)}, the watch is not running or its messages are not getting through."
        self.morning_done = True
        self.say("morning", f"{horse}: the last 24 hours" if all_day(self.s) else f"{horse}: the night", text, urgent=False, send=send)
        return sm

    # ---- for the horse page
    def page(self, newest, now=None):
        dst = self.s.get("horse_page_folder")
        if not dst or newest is None: return
        now = now or self.clock(); dst = Path(self.s["_folder"]) / dst; hid = self.s.get("horse_id", "horse1")
        (dst / "pictures").mkdir(parents=True, exist_ok=True); (dst / "status").mkdir(parents=True, exist_ok=True)
        tmp = dst / "pictures" / f".{hid}.jpg"; shutil.copyfile(newest, tmp); tmp.replace(dst / "pictures" / f"{hid}.jpg")
        segs, _, _ = rules.timeline(self.recs) if self.recs else ([], [], [])
        last = next((s for s in reversed(segs) if s[2] != "unknown"), None)
        watching = self.dir is not None and self.end is not None and self.start <= now < self.end
        since = max(self.start, self.launched or self.start) if watching else None          # since when the watch has been reading tonight; the page warns when nothing was read long after that
        # Times are also given as seconds since 1970, which mean the same on a phone in another time zone.
        write_json(dst / "status" / f"{hid}.json", {"picture_time": pictures.time_of(newest).strftime(F), "picture_epoch": int(pictures.time_of(newest).timestamp()),
                                                    "posture": last[2] if last else "not read yet", "read_up_to": last[1].strftime(F) if last else None,
                                                    "read_up_to_epoch": int(last[1].timestamp()) if last else None, "watching": watching,
                                                    "night_start": self.s.get("night_start", "20:00"), "night_end": self.s.get("night_end", "07:00"),
                                                    "stand_in": self.stand_in, "written_epoch": int(now.timestamp()), "reader": self.label,
                                                    "watching_since": since.strftime(F) if since else None, "watching_since_epoch": int(since.timestamp()) if since else None})

    # ---- live, from a camera
    def read_due(self, upto):
        """Reads every window of this night that has ended by `upto` and is not read yet, oldest first. Nothing is skipped:
        a window that was due while the watch was busy or stopped is read late, or counted as not read."""
        t = self.start
        while t + dt.timedelta(seconds=pictures.WINDOW_S + 15) <= upto:
            self.window(t); t += dt.timedelta(seconds=pictures.WINDOW_S)

    def close_night(self):
        """Before a night is left: read what is still due, then the morning message. So a slow reader near the end of the
        night cannot make the last window vanish from the count."""
        if self.end is not None: self.read_due(self.end + dt.timedelta(seconds=15))
        if self.recs and not self.morning_done: self.morning()

    def tick(self, now=None):
        """One pass of the live watch at clock time `now`: open the right night, read the windows that are due, warn when
        nothing could be read for too long, and send the morning message. (Undelivered messages are tried again by step().)"""
        now = now or self.clock()
        if self.launched is None: self.launched = now
        start, end = night_of(now - dt.timedelta(seconds=90), self.s)       # 90 seconds of grace, so the last window of a night is still read
        if self.dir is None or self.start != start:
            if self.dir is not None: self.close_night()
            self.open(start, end); self.first_start(now)
        if start <= now:
            self.guarded("reading the windows that are due", self.read_due, min(now, end + dt.timedelta(seconds=15)))
            now = self.clock()                                         # reading can take minutes: look at the clock again
            ref = max(self.last_read or start, self.launched)          # a watch started in the middle of the night counts from when it started
            if not self.down_said and now < end and (now - ref).total_seconds() > QUIET_S + pictures.WINDOW_S:
                self.down_said = True
                self.say(f"down@{now:%Y%m%d_%H%M}", f"{rules.HORSE}: the watch is down", f"Nothing could be read since {ref:%H:%M}." + (f" The last reason: {self.last_note}." if self.last_note else "")
                         + " The camera, this computer or the connection may be down. The horse is not being watched.")
            if now >= end + dt.timedelta(seconds=30) and not self.morning_done: self.close_night()                # the windows still due first, then the morning message

    def step(self, now=None):
        """One pass of the live watch. The watch itself comes first: the windows that are due, the alerts, the warning
        that nothing could be read. Then the messages still to send, the tidying up and the horse page, each on its
        own: one that fails (a page folder that cannot be written, a full disk) is said out loud and never keeps the
        others from running."""
        now = now or self.clock()
        self.guarded("reading the night", self.tick, now)
        self.guarded("sending the messages that are still waiting", self.retry, self.clock())
        self.guarded("tidying up old pictures", self.housekeeping, self.clock())
        self.guarded("writing the horse page", lambda: self.page(pictures.newest(self.pics)))
        if self.write_trouble and self.dir is not None:               # loud: on the phone too, once a night
            self.say(f"files@{self.start:%Y%m%d}", f"{rules.HORSE}: the watch cannot write its files", f"On the watching computer, {self.write_trouble}. Its disk may be full, or a folder cannot be written. The watch goes on reading and sending messages, but the picture page or the night's record may be out of date. Go and look at the computer.")

    def housekeeping(self, now):
        """Old pictures and old window videos are deleted, and a nearly full disk is said out loud."""
        for p in self.pics.glob("p_*.jpg"):
            t = pictures.time_of(p)
            if t and (now - t).total_seconds() > KEEP_PICTURES_H * 3600: p.unlink()
        for v in self.root.glob("night_*/videos/*.mp4"):
            if now.timestamp() - v.stat().st_mtime > KEEP_PICTURES_H * 3600: v.unlink()
        free = shutil.disk_usage(self.root).free / 1e9
        if free < DISK_LOW_GB and self.dir is not None:
            self.say(f"disk@{now:%Y%m%d}", f"{rules.HORSE}: the disk is nearly full", f"The watching computer has {free:.1f} GB of free space left. When it is full the watch stops. Free some space on it.")

    def run(self):
        url = camera_url(self.s)
        if camera_missing(self.s): sys.exit(camera_missing(self.s))
        self.pics.mkdir(parents=True, exist_ok=True)
        cam, cam_wait, cam_since = None, 0, 0
        def _stop(*_): raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, _stop); signal.signal(signal.SIGINT, _stop)      # stop cleanly however the stop is asked for, so the camera reader never stays behind
        if self.stand_in: print("TEST: camera_address names a recorded video, not a camera. Every message and the horse page are marked as a test, and everything is kept apart in " + self.root.name + "/.", flush=True)
        print(f"watching {rules.HORSE} with {self.label}; hours: {hours(self.s)}. Stop with Ctrl-C.", flush=True)
        try:
            while True:
                now = self.clock()
                try:
                    if cam is None or cam.poll() is not None:
                        if cam is not None and time.time() >= cam_wait:
                            print("the camera stream ended: " + pictures.redact((cam.stderr.read() or b"").decode(errors="replace"), url)[-200:].strip(), flush=True); cam = None; cam_wait = time.time() + 30          # the address is taken out BEFORE the text is cut short
                        if cam is None and time.time() >= cam_wait: cam = pictures.start_camera(url, self.pics); cam_since = time.time()
                    newest = pictures.newest(self.pics)
                    if cam is not None and cam.poll() is None and time.time() - cam_since > STALE_S and (newest is None or (now - pictures.time_of(newest)).total_seconds() > STALE_S):
                        print(f"no new picture for {STALE_S} seconds: starting the camera reader again", flush=True); cam.kill(); cam.wait(); cam = None; cam_wait = time.time() + 10
                except KeyboardInterrupt: raise
                except Exception as e:                                 # the camera reader could not be looked after: said out loud, and the watch still runs on the pictures there are
                    self.problem(f"looking after the camera reader failed ({type(e).__name__}: {pictures.redact(e, url)}). The watch goes on and tries again in 20 seconds.")
                self.step(now)                                         # every part of it is guarded on its own; see step()
                time.sleep(20)
        except KeyboardInterrupt:
            print("stopped", flush=True)
        finally:
            if cam is not None and cam.poll() is None: cam.terminate()

    # ---- a recorded video standing in for the camera: read at once, messages printed and not sent
    def replay(self, videos, start):
        """videos: recorded files in time order, each read from where the one before ended. Returns the morning summary."""
        t = start; got = []; self.pics.mkdir(parents=True, exist_ok=True)
        for v in videos:
            ps = pictures.from_video(v, t, self.pics); got += ps
            t = pictures.time_of(ps[-1]) + dt.timedelta(seconds=pictures.STEP_S)
        first = pictures.window_start(pictures.time_of(got[0])); last = pictures.time_of(got[-1])
        self.open(first)
        if self.recs: sys.exit(f"{self.dir} already holds answers from an earlier trial with the same start time. They would be used again in place of a new reading.\nDelete the folder {self.root} (it holds only trials), or give another folder with --out, and run this again.")
        w = first
        while w + dt.timedelta(seconds=pictures.WINDOW_S - pictures.STEP_S) <= last:
            self.window(w, send=False); w += dt.timedelta(seconds=pictures.WINDOW_S)
        return self.morning(send=False)          # a trial does not touch the horse page: that shows the live camera only


def trial_folder(s):
    """Where a recorded video read with --video leaves its pictures and answers: beside the settings, apart from the live watch."""
    return Path(s["_folder"]) / "run-trial"


def selftest():
    good = '{\n  "horse": "Thimble",\n  "horse_id": "horse1",\n  "camera_address": "rtsp://CAMERA_ADDRESS:554/stream",\n  "camera_password": "",\n  "night_start": "20:00",\n  "night_end": "07:00",\n  "ntfy_topic": ""\n}\n'
    ok = True
    def check(what, text, want):
        nonlocal ok
        got = problems(text); hit = (not got and want is None) or (want is not None and len(got) == 1 and want in got[0])
        ok &= hit; print(("PASS  " if hit else "FAIL  ") + what + ("" if hit else f"\n        got: {got}"))
    check("a good file: nothing reported", good, None)
    check("comma missing at the end of line 2: line 2 named", good.replace('"Thimble",', '"Thimble"'), "line 2 should end with a comma")
    check("comma after the last line: line 8 named", good.replace('"ntfy_topic": ""', '"ntfy_topic": "",'), "line 8 is the last line")
    check("closing quote mark missing on line 3: line 3 named", good.replace('"horse1",', '"horse1,'), "closing quote mark is missing on line 3")
    check("opening quote mark of a value missing on line 6: line 6 named", good.replace('"20:00"', '20:00"'), "on line 6")
    check("quote marks missing around a name on line 7: line 7 named", good.replace('"night_end"', 'night_end'), "on line 7 the name")
    curly = good.replace('"', '\u201c', 1).replace('"Thimble"', '\u201cThimble\u201d').replace('"20:00"', '\u201c20:00"')
    check("curly quote marks in place of straight ones: accepted", curly, None)
    hit = json.loads(straight(curly)) == json.loads(good) and straight('{"horse": "\u201cThimble\u201d"}') == '{"horse": "\u201cThimble\u201d"}'; ok &= hit
    print(("PASS  " if hit else "FAIL  ") + "the curly file gives the same settings as the straight one; curly marks inside a name in a good file are left alone")
    check("curly quote marks and a missing comma on line 2: line 2 still named", curly.replace('\u201cThimble\u201d,', '\u201cThimble\u201d'), "line 2 should end with a comma")
    check("colon missing on line 5: line 5 named", good.replace('"camera_password": ""', '"camera_password" ""'), "on line 5 a colon")
    check("a time that is not a time on line 6: named", good.replace('"20:00"', '"8 pm"'), "line 6: night_start must be a time")
    check("a horse_id with a space on line 3: named", good.replace('"horse1"', '"my horse"'), "line 3: horse_id must be one short word")
    check("the older nested alerts line: named", good.replace('"ntfy_topic": ""', '"alerts": { "ntfy_topic": "" }'), "older settings file")
    got = problems(good.replace('"camera_password": "",', '"camera_password": "made-up-word,'))
    hit = len(got) == 1 and "line 5" in got[0] and "made-up-word" not in got[0]; ok &= hit
    print(("PASS  " if hit else "FAIL  ") + "a broken line that holds the camera password is named by number and its text is not shown" + ("" if hit else f"\n        got: {got}"))
    # a watch started in the middle of its hours, on made up picture files and a stand in reader
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        D = lambda hms: dt.datetime.strptime("2026-01-10 " + hms, F)
        standing = lambda t0, pics: ({"start_posture": "standing", "end_posture": "standing", "events": []}, "stand in")
        def night(began):
            n = Night({"_folder": d, "horse": "Thimble", "data_folder": "run-" + began.replace(":", "")}, standing, "stand in")
            n.pics.mkdir(parents=True); n.open(D("20:00:00")); n.first_start(D(began))
            t = D(began)
            while t < D("21:30:00"): (n.pics / f"p_{t:%Y%m%d_%H%M%S}.jpg").write_bytes(f"{t}".encode() * 200); t += dt.timedelta(seconds=10)
            for hm in ("20:00", "20:10", "20:20", "20:30", "20:40", "20:50", "21:00", "21:10", "21:20"): n.window(D(hm + ":00"), send=False)
            return n, n.morning(send=False)
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()): (n, sm), (n2, sm2), (n3, sm3) = night("20:44:00"), night("20:00:00"), night("20:51:00")
        text = n.messages[-1]["message"]; logged = [json.loads(l) for l in (n.dir / "log.jsonl").read_text().splitlines()]
        def check2(what, hit):
            nonlocal ok
            ok &= bool(hit); print(("PASS  " if hit else "FAIL  ") + what + ("" if hit else f"\n        got: {sm} / {text}"))
        check2("watch started at 20:44: the five windows it did not see in full are not counted (4 of 4 windows read, none not read)", sm["windows_read"] == 4 and sm["windows"] == 4 and not sm["not_read"])
        check2("they are logged as before the watch started and leave no answer file", sum(1 for x in logged if x.get("note") == "before the watch started") == 5 and len(list((n.dir / "answers").glob("*.json"))) == 4)
        check2("every morning message ends with: If you have no morning message by 8 AM, the watch is not running or its messages are not getting through.", all(x.messages[-1]["message"].endswith(" If you have no morning message by 8 AM, the watch is not running or its messages are not getting through.") for x in (n, n2, n3)))
        check2("that hour is one hour after the end of the night (06:30 gives 7:30 AM, 23:00 gives 12 AM, 11:15 gives 12:15 PM)", [by_when({"night_end": e}) for e in ("06:30", "23:00", "11:15")] == ["7:30 AM", "12 AM", "12:15 PM"])
        check2("the morning message says when the watch started", "The watch started at 20:44" in text and sm.get("watch_started") == "2026-01-10 20:44:00")
        check2("watch started at 20:51: the window it started in has enough pictures and is read (4 of 4)", sm3["windows_read"] == 4 and sm3["windows"] == 4)
        check2("watch started on time: every window counted (9 of 9) and no start time in the message", sm2["windows_read"] == 9 and sm2["windows"] == 9 and "watch started" not in n2.messages[-1]["message"] and "watch_started" not in sm2)
        with contextlib.redirect_stdout(io.StringIO()):
            for f in list(n2.pics.glob("p_20260110_2110*.jpg")) + list(n2.pics.glob("p_20260110_2111*.jpg")) + list(n2.pics.glob("p_20260110_2112*.jpg")): f.unlink()
            for f in (n2.dir / "answers").glob("*21-10-00.json"): f.unlink()
            n4 = Night(n2.s, standing, "stand in"); n4.open(D("20:00:00")); n4.first_start(D("21:13:00")); n4.window(D("21:10:00"), send=False); sm4 = n4.morning(send=False)
        (n2.dir / "watch_started.txt").unlink(); n5 = Night(n2.s, standing, "stand in"); n5.open(D("20:00:00"))
        check2("a night that already has answers but no note of its start is not given a late start", n5.first_start(D("23:00:00")) == D("20:00:00"))
        check2("a window that fails after the watch started still counts as not read, also after a stop and start (8 of 9)", sm4["windows_read"] == 8 and sm4["windows"] == 9 and len(sm4["not_read"]) == 1 and n4.began == D("20:00:00"))

    # ---- the cases an outside review found (Dec 21 2026). Each one failed before its fix.
    import http.server, threading
    got = {"posts": [], "fail": True}
    class Ntfy(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
            if got["fail"]: self.send_response(503); self.end_headers(); return
            got["posts"].append((self.headers.get("Title"), body)); got.setdefault("paths", []).append(self.path); self.send_response(200); self.end_headers()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ntfy); threading.Thread(target=srv.serve_forever, daemon=True).start()
    def check3(what, hit, show=""):
        nonlocal ok
        ok &= bool(hit); print(("PASS  " if hit else "FAIL  ") + what + ("" if hit else f"\n        got: {show}"))
    def fill(n, a, b, same=False):
        t = D(a)
        while t < D(b): (n.pics / f"p_{t:%Y%m%d_%H%M%S}.jpg").write_bytes(b"x" * 4000 if same else f"{t}".encode() * 200); t += dt.timedelta(seconds=10)
    D = lambda hms: dt.datetime.strptime("2026-01-10 " + hms, F)
    lying = lambda t0, pics: ({"start_posture": "standing", "end_posture": "standing", "events": []}, "stand in")
    try:
        with tempfile.TemporaryDirectory() as d:
            base = {"_folder": d, "horse": "Thimble", "ntfy_topic": "made-up-topic", "ntfy_server": f"http://127.0.0.1:{srv.server_address[1]}", "night_start": "20:00", "night_end": "21:00"}
            # a message that cannot be sent
            n = Night(dict(base), lying, "stand in"); n.pics.mkdir(parents=True); n.clock = lambda: D("20:15:00"); n.open(D("20:00:00"), D("21:00:00"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out): n.say("alert1", "Thimble flat", "Flat since 8:01 PM.")
            logged = [json.loads(l) for l in (n.dir / "log.jsonl").read_text().splitlines()]
            check3("a message that cannot be sent is NOT marked sent", "alert1" not in n.sent and "alert1" not in read_json(n.dir / "sent.json", []), n.sent)
            check3("its failure is printed and logged", "NOT DELIVERED" in out.getvalue() and any(x["type"] == "message_failed" for x in logged), out.getvalue())
            check3("it is kept in undelivered.json for another try", [x["key"] for x in read_json(n.root / "undelivered.json", [])] == ["alert1"])
            with contextlib.redirect_stdout(io.StringIO()): n.say("alert1", "Thimble flat", "Flat since 8:01 PM."); n.retry(D("20:15:30"))
            check3("it is not tried again before a minute has passed, and not kept twice", len(n.pending) == 1 and n.pending[0]["tries"] == 1)
            with contextlib.redirect_stdout(io.StringIO()): n.retry(D("20:16:10"))
            check3("after a minute it is tried again; still failing, it is still not marked sent", n.pending[0]["tries"] == 2 and "alert1" not in n.sent)
            n2 = Night(dict(base), lying, "stand in"); n2.clock = lambda: D("20:30:00"); n2.open(D("20:00:00"), D("21:00:00")); got["fail"] = False
            out = io.StringIO()
            with contextlib.redirect_stdout(out): n2.say("alert1", "Thimble flat", "Flat since 8:01 PM."); n2.retry(D("20:30:00"))
            check3("after the watch is stopped and started the message is still waiting, and goes out when the connection is back", len(got["posts"]) == 1 and "alert1" in read_json(n2.dir / "sent.json", []) and not n2.pending, got["posts"])
            check3("a message that arrives late says so, with the time it was written", got["posts"][0][1].startswith("DELAYED: written at 20:15") and "Flat since 8:01 PM." in got["posts"][0][1] and "DELIVERED LATE" in out.getvalue(), got["posts"])
            got["fail"] = True
            with contextlib.redirect_stdout(io.StringIO()): n2.clock = lambda: D("20:40:00"); n2.say("alert2", "t", "m")
            n2.pending[0]["first"] = "2026-01-09 20:00:00"; out = io.StringIO()
            with contextlib.redirect_stdout(out): n2.retry(D("20:45:00"))
            check3("after 24 hours a message is given up out loud, never dropped without a word", "NEVER DELIVERED" in out.getvalue() and not n2.pending and "alert2" not in n2.sent)
            got["fail"] = False; got["posts"].clear()
            # answers that must not count as read; a frozen view
            calls = []
            def reader(answer):
                def f(t0, pics): calls.append(t0); return answer, "stand in"
                return f
            def one(answer, same=False, folder="x"):
                m = Night(dict(base, data_folder=folder, ntfy_topic=""), reader(answer), "stand in"); m.pics.mkdir(parents=True); m.open(D("20:00:00"), D("21:00:00")); fill(m, "20:00:00", "20:10:00", same)
                with contextlib.redirect_stdout(io.StringIO()): m.window(D("20:00:00"), send=False)
                return m, json.loads((m.dir / "answers" / "2026-01-10_20-00-00.json").read_text())
            m, a = one({}, folder="r1")
            check3("an empty answer does not count as a window read", m.last_read is None and a["answer"] is None and "could not be used" in a["note"], a)
            m, a = one({"start_posture": "not_in_view", "end_posture": "not_in_view", "events": []}, folder="r2")
            check3("an answer that says the horse was not in view from start to end does not count as read", m.last_read is None and "could not be seen" in a["note"], a)
            m, a = one({"start_posture": "standing", "end_posture": "standing", "events": [{"kind": "lie_down", "time": "25:00:00"}]}, folder="r3")
            check3("an answer with an event at 25:00:00 does not stop the watch and does not count as read", m.last_read is None and "not a clock time" in a["note"], a)
            m5 = Night(dict(base, data_folder="r3", ntfy_topic=""), lying, "stand in"); m5.open(D("20:00:00"), D("21:00:00"))
            check3("after a stop and start that answer is still not read, and the watch opens the night", m5.recs == [(D("20:00:00"), None)])
            calls.clear(); m, a = one({"start_posture": "standing", "end_posture": "standing", "events": []}, same=True, folder="r4")
            check3("a frozen view (60 clock times, one picture) is not handed to the reader and does not count as read", calls == [] and m.last_read is None and "did not change" in a["note"], a)
            # files cut short by a power loss
            (m5.dir / "sent.json").write_text('["morn'); (m5.dir / "answers" / "2026-01-10_20-00-00.json").write_text('{"start": "2026-01-10 20:0'); said = io.StringIO()
            with contextlib.redirect_stdout(said): m6 = Night(dict(base, data_folder="r3", ntfy_topic=""), lying, "stand in"); m6.open(D("20:00:00"), D("21:00:00"))
            check3("a sent.json and an answer file cut short by a power loss do not keep the watch from starting; both are named out loud", m6.sent == set() and m6.recs == [] and said.getvalue().count("PROBLEM") == 2 and (m6.dir / "sent.json.unreadable").exists(), said.getvalue())
            # the hours of the night
            setting = lambda a, b: '{\n  "night_start": "' + a + '",\n  "night_end": "' + b + '"\n}'
            check3("a start time of 20:07 is refused by name (it would be rounded to 20:00, before the hours you chose)", any("line 2: night_start must be on a 10 minute mark" in x for x in problems(setting("20:07", "07:00"))), problems(setting("20:07", "07:00")))
            check3("an end time of 07:07 is refused by name (its last 7 minutes would not be read)", any("night_end must be on a 10 minute mark" in x for x in problems(setting("20:00", "07:07"))))
            check3("for the video model, which costs money for every 10 minutes read, the same start and end time is refused (it would mean 24 hours without saying so)", any("same time" in x for x in problems(setting("20:00", "20:00"))))
            # all day, every day: the local watch (Dec 22 2026)
            ad = {"night_start": "07:00", "night_end": "07:00"}
            check3("for the local watch the same start and end time is accepted and means all day; so does a file without the two lines", problems(setting("07:00", "07:00"), all_day=True) == [] and problems("{}", all_day=True) == [] and all_day(ad) and not all_day({}) and "all day" in hours(ad) and hours({}) == "20:00 to 07:00")
            check3("all day: at 16:14 and at 03:00 the watch is inside its hours, and a new day begins at 07:00", night_of(D("16:14:00"), ad) == (D("07:00:00"), D("07:00:00") + dt.timedelta(days=1)) and night_of(D("03:00:00"), ad) == (D("07:00:00") - dt.timedelta(days=1), D("07:00:00")))
            dy = Night(dict(base, data_folder="allday", ntfy_topic="", **ad), lying, "stand in"); dy.pics.mkdir(parents=True); dy.clock = lambda: D("16:20:20"); fill(dy, "16:10:00", "16:20:00")
            with contextlib.redirect_stdout(io.StringIO()): dy.launched = D("16:05:00"); dy.tick(D("16:20:20")); sm = dy.morning(send=False)
            check3("all day: a watch started in the afternoon reads the window that is due, counts nothing before its start, and calls its summary the last 24 hours", sm["windows"] == 1 and sm["windows_read"] == 1 and dy.messages[-1]["title"] == "Thimble: the last 24 hours" and "by 8 AM" in dy.messages[-1]["message"], (sm["windows"], dy.messages[-1]))
            check3("hours within one day: after the end, the night is tomorrow's, so yesterday's posture is not shown", night_of(D("18:00:00"), {"night_start": "13:00", "night_end": "17:00"}) == (D("13:00:00") + dt.timedelta(days=1), D("17:00:00") + dt.timedelta(days=1)))
            check3("the usual hours are unchanged: at 21:00 and at 03:00 the night is 20:00 to 07:00", night_of(D("21:00:00"), {}) == (D("20:00:00"), D("07:00:00") + dt.timedelta(days=1)) and night_of(D("03:00:00"), {})[1] == D("07:00:00"))
            # a reader that takes far too long near the end of the night
            now = [D("20:05:00")]
            def slow(t0, pics):
                if t0 == D("20:10:00"): now[0] = D("21:05:00")        # this one answer took 45 minutes
                return {"start_posture": "standing", "end_posture": "standing", "events": []}, "stand in"
            w = Night(dict(base, data_folder="slow", ntfy_topic=""), slow, "stand in"); w.pics.mkdir(parents=True); w.clock = lambda: now[0]; fill(w, "20:00:00", "21:00:00")
            with contextlib.redirect_stdout(io.StringIO()):
                w.tick(); now[0] = D("20:10:20"); w.tick(); now[0] = D("20:20:20"); w.tick(); old = w.dir; w.tick()
            sm = json.loads((old / "morning.json").read_text())
            check3("a reader that hangs past the end of the night: the windows that came due meanwhile are still read, and the morning message counts all 6", sm["windows"] == 6 and sm["windows_read"] == 6 and w.start == D("20:00:00") + dt.timedelta(days=1), sm)
            # nothing read for too long
            now = [D("20:10:20")]; q = Night(dict(base, data_folder="quiet", night_end="23:00"), lying, "stand in"); q.pics.mkdir(parents=True); q.clock = lambda: now[0]; fill(q, "20:00:00", "20:10:00"); fill(q, "20:10:00", "21:00:00", same=True)
            with contextlib.redirect_stdout(io.StringIO()):
                for hm in ("20:10:20", "20:20:20", "20:30:20", "20:40:20", "20:50:20", "20:53:20"): now[0] = D(hm); q.tick()
            check3("a camera that freezes after 20:10 sets off the watch is down message at 20:53, with the reason", len(got["posts"]) == 1 and "watch is down" in got["posts"][0][0] and "did not change" in got["posts"][0][1], got["posts"])
            # a recorded video in place of the camera
            (Path(d) / "night.mp4").write_bytes(b"x")
            t = Night(dict(base, camera_address="night.mp4", horse_page_folder="page"), lying, "stand in"); t.pics.mkdir(parents=True); t.clock = lambda: D("20:15:00"); t.open(D("20:00:00"), D("21:00:00")); fill(t, "20:00:00", "20:10:00"); got["posts"].clear()
            with contextlib.redirect_stdout(io.StringIO()): t.say("k", "Thimble flat", "Flat."); t.page(max(t.pics.glob("p_*.jpg")), D("20:15:00"))
            st = json.loads((Path(d) / "page" / "status" / "horse1.json").read_text())
            (t.pics / "p_20260110_201500.jpg").write_bytes(b""); t.guarded("the page", lambda: t.page(pictures.newest(t.pics), D("20:15:00")))
            check3("an empty file left behind by a stopped camera reader is not put on the horse page: the page keeps the last whole picture", (Path(d) / "page" / "pictures" / "horse1.jpg").stat().st_size > 3000 and pictures.newest(t.pics).name == "p_20260110_200950.jpg", pictures.newest(t.pics))
            (t.pics / "p_20260110_201500.jpg").unlink()
            check3("a recorded video in place of the camera: kept in a folder of its own, apart from the real watch", t.root.name == "run-recorded-video" and Night(dict(base, camera_address="rtsp://192.0.2.20/s"), lying, "x").root.name == "run")
            check3("its messages and its line on the horse page are marked as a test", got["posts"][0][0].startswith("TEST ") and got["posts"][0][1].startswith("TEST with a recorded video") and st["stand_in"] is True, (got["posts"], st))
            check3("the horse page is told whether the watch is reading now, and times in a form that is the same in every time zone", st["watching"] is True and st["picture_epoch"] == int(D("20:09:50").timestamp()) and st["written_epoch"] == int(D("20:15:00").timestamp()), st)
            # ---- the second outside review (Dec 21 2026). Each one failed before its fix.
            (Path(d) / "notafolder").write_text("a file where the page folder should be")
            pw = Night(dict(base, data_folder="pagefail", horse_page_folder="notafolder"), lying, "stand in"); pw.pics.mkdir(parents=True); pw.clock = lambda: D("20:10:20"); fill(pw, "20:00:00", "20:10:00"); got["posts"].clear(); said = io.StringIO()
            with contextlib.redirect_stdout(said): pw.step(); pw.step()
            check3("a horse page folder that cannot be written does not stop the watch: the window that is due is still read", pw.recs == [(D("20:00:00"), {"start_posture": "standing", "end_posture": "standing", "events": []})], pw.recs)
            check3("and it is said out loud: printed, and once on the phone", "writing the horse page failed" in said.getvalue() and [x[0] for x in got["posts"]] == ["Thimble: the watch cannot write its files"], (said.getvalue(), got["posts"]))
            lg = Night(dict(base, data_folder="logfail", ntfy_topic=""), lying, "stand in"); lg.pics.mkdir(parents=True); lg.open(D("20:00:00"), D("21:00:00")); (lg.dir / "log.jsonl").mkdir(); fill(lg, "20:00:00", "20:10:00"); said = io.StringIO()
            with contextlib.redirect_stdout(said): lg.problem("something went wrong"); lg.window(D("20:00:00"), send=False)
            check3("a log that cannot be written does not stop the watch or the report of a problem; it is said once", len(lg.recs) == 1 and said.getvalue().count("the log could not be written") == 1 and "something went wrong" in said.getvalue(), said.getvalue())
            aw = Night(dict(base, data_folder="ansfail", ntfy_topic=""), lying, "stand in"); aw.pics.mkdir(parents=True); aw.open(D("20:00:00"), D("21:00:00")); fill(aw, "20:00:00", "20:10:00"); (aw.dir / "answers").rmdir(); (aw.dir / "answers").write_text("x")
            with contextlib.redirect_stdout(io.StringIO()): aw.window(D("20:00:00"), send=False)
            check3("an answer file that cannot be written (a full disk): the reading is still used for tonight's alerts, and the failure is kept for the phone", len(aw.recs) == 1 and aw.recs[0][1] is not None and "could not be written" in aw.write_trouble, aw.write_trouble)
            sev = {"start_posture": "standing", "end_posture": "lying_sternal", "events": [{"kind": k, "time": t} for k, t in (("lie_down", "20:01:00"), ("get_up", "20:02:00"), ("lie_down", "20:03:00"), ("get_up", "20:04:00"), ("lie_down", "20:05:00"))]}
            sv = Night(dict(base, data_folder="severe", ntfy_topic=""), lambda t0, pics: (sev, "stand in"), "stand in"); sv.pics.mkdir(parents=True); sv.open(D("20:00:00"), D("21:00:00")); fill(sv, "20:00:00", "20:10:00")
            with contextlib.redirect_stdout(io.StringIO()): sv.window(D("20:00:00"), send=False)
            check3("the third lie down within 15 minutes sends one message, and it says to go and look once", [m["key"][:6] for m in sv.messages] == ["cycles", "severe"] and sv.messages[1]["message"].count("Go and look") == 1 and sv.messages[0]["message"].endswith(" Go and look."), sv.messages)
            got["fail"] = True; tp = Night(dict(base, data_folder="topic"), lying, "stand in"); tp.clock = lambda: D("20:15:00"); tp.open(D("20:00:00"), D("21:00:00"))
            with contextlib.redirect_stdout(io.StringIO()): tp.say("a1", "Thimble flat", "Flat."); tp.s["ntfy_topic"] = ""; tp.retry(D("20:17:00"))
            check3("a kept message is never counted as delivered because the topic was taken out of the settings meanwhile", len(tp.pending) == 1 and "a1" not in tp.sent, tp.pending)
            got["fail"] = False; got["posts"].clear(); got["paths"] = []; tp.s["ntfy_topic"] = "another-made-up-topic"
            with contextlib.redirect_stdout(io.StringIO()): tp.retry(D("20:30:00"))
            check3("it goes to the topic it was written for, also after the topic in the settings was changed", got["paths"] == ["/made-up-topic"] and not tp.pending, got["paths"])
            got["fail"] = False; got["posts"].clear(); got["paths"] = []; told = test_message(dict(base, ntfy_topic="made-up-topic"))
            check3("a test message goes to the topic in the settings and says TEST; with no topic set nothing is sent, and that is said", got["paths"] == ["/made-up-topic"] and got["posts"][0][0] == "TEST from Zoka" and "was sent" in told and "No test message was sent" in test_message(dict(base, ntfy_topic="")) and len(got["posts"]) == 1, (got["paths"], told))
            got["fail"] = True; check3("a test message that cannot be sent says so", "could NOT be sent" in test_message(dict(base, ntfy_topic="made-up-topic"))); got["fail"] = False
            a1 = Night(dict(base, data_folder="aft", night_start="13:00", night_end="17:00"), lying, "x"); a1.open(D("13:00:00")); a2 = Night(dict(base, data_folder="aft"), lying, "x"); a2.open(D("20:00:00"))
            check3("an afternoon trial and the real night of the same date do not share a folder (or a morning message already marked sent)", a1.dir != a2.dir)
    finally:
        srv.shutdown()
    print("self test " + ("passed" if ok else "FAILED")); return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(selftest())
    print(__doc__)
