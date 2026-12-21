#!/usr/bin/env python3
"""night.py: the night watch both ways of reading share.

Through the night it keeps one small picture every 10 seconds, hands each finished 10 minute window to a reader
(the local posture model in zoka-local, or the video model in video-model), keeps the answer, and lets rules.py decide
whether anything is worth a message to your phone. In the morning it writes a summary of the night.

It also keeps the newest picture and a short status file for the horse page.

The two programs that use it are zoka-local/watch.py and video-model/watch.py. Settings are in settings.json beside
each of them (copy settings.example.json).

  python3 night.py --selftest        checks that a broken settings file is reported with the right line, and how a
                                     watch started in the middle of its hours counts its windows
"""
import datetime as dt, json, re, shutil, signal, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import notify, pictures, rules

F = "%Y-%m-%d %H:%M:%S"
QUIET_S = 32 * 60            # no window read for this long: one "watch is down" message
STALE_S = 90                 # no new picture for this long: the camera reader is stopped and started again
KEEP_PICTURES_H = 24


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


def problems(text):
    """What is wrong with the text of a settings file: a list of plain sentences, empty when it is fine."""
    text = straight(text)
    try: s = json.loads(text)
    except json.JSONDecodeError as e: return [explain(text, e)]
    if not isinstance(s, dict): return ["the file must begin with { and end with }."]
    out = []
    lines = text.splitlines(); where = lambda k: next((f"line {i}: " for i, l in enumerate(lines, 1) if f'"{k}"' in l), "")
    for k in ("night_start", "night_end"):
        v = s.get(k, "20:00")
        if not (isinstance(v, str) and re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", v)): out.append(f'{where(k)}{k} must be a time between quote marks, like "20:00".')
    for k in ("horse", "horse_id", "camera_address", "camera_user", "camera_password", "ntfy_topic"):
        if k in s and not isinstance(s[k], str): out.append(f"{where(k)}{k} must be between quote marks.")
    if isinstance(s.get("horse_id"), str) and not re.fullmatch(r"[A-Za-z0-9_-]+", s["horse_id"]): out.append(f"{where('horse_id')}horse_id must be one short word of letters and digits, with no spaces, like horse1.")
    if "alerts" in s and "ntfy_topic" not in s: out.append(f'{where("alerts")}the alerts line is from an older settings file. Replace it with a line  "ntfy_topic": "",')
    return out


def load_settings(path):
    p = Path(path)
    if not p.exists(): sys.exit(f"{p.name} is missing: copy settings.example.json to settings.json and fill it in (see the guide)")
    text = p.read_text(encoding="utf-8", errors="replace"); bad = problems(text)
    if bad: sys.exit(f"{p.name} cannot be used as it is. Nothing was started.\n  " + "\n  ".join(bad) + "\nChange only the words between the quote marks, and keep every quote mark and comma.")
    s = json.loads(straight(text)); s["_folder"] = str(p.resolve().parent)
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
    if "://" not in url: print("camera: a recorded video is standing in for the camera")
    print(f"camera: one picture saved as {dst.name} beside the settings; open it and check that the whole stall floor is in view" if not why else f"camera: NO picture ({why})")


class Night:
    def __init__(self, settings, read_window, label, out=None):
        self.s, self.read_window, self.label = settings, read_window, label
        rules.HORSE = settings.get("horse", "Your horse")
        self.root = Path(out) if out else Path(settings["_folder"]) / settings.get("data_folder", "run")
        self.pics = self.root / "pictures"            # made when a watch or a trial starts, not before
        self.dir = None; self.recs = []; self.sent = set(); self.messages = []; self.last_read = None; self.down_said = False
        self.began = None; self.before = set()        # when the watch first ran for this night, and the windows before that

    # ---- one night's folder and what was already done in it
    def open(self, start):
        self.start = start; self.dir = self.root / f"night_{start:%Y-%m-%d}"; (self.dir / "answers").mkdir(parents=True, exist_ok=True)
        self.recs = []
        for f in sorted((self.dir / "answers").glob("*.json")):
            d = json.loads(f.read_text()); self.recs.append((dt.datetime.strptime(d["start"], F), d.get("answer")))
        st = self.dir / "sent.json"
        self.sent = set(json.loads(st.read_text())) if st.exists() else set()
        self.messages = []; self.last_read = None; self.down_said = False; self.began = None; self.before = set()

    def first_start(self, now):
        """When the watch first ran for this night. Kept in the night's folder, so stopping and starting again later does not move it."""
        f = self.dir / "watch_started.txt"
        if not f.exists(): f.write_text((self.start if self.recs else now).strftime(F) + "\n")       # answers already there and no note: the watch ran before, so nothing is called "before the watch started"
        self.began = dt.datetime.strptime(f.read_text().strip(), F); return self.began

    def log(self, **kw):
        with open(self.dir / "log.jsonl", "a") as f: f.write(json.dumps({"time": dt.datetime.now().strftime(F), **kw}) + "\n")

    def say(self, key, title, message, urgent=True, send=True):
        if key in self.sent: return
        how = notify.send(self.s, title, message, urgent) if send else "printed"
        if not send: print(f"MESSAGE (not sent, replay): {title}: {message}", flush=True)
        self.sent.add(key); (self.dir / "sent.json").write_text(json.dumps(sorted(self.sent)))
        self.messages.append({"key": key, "title": title, "message": message, "result": how}); self.log(type="message", key=key, title=title, message=message, result=how)

    # ---- one window
    def window(self, t0, send=True):
        if any(t == t0 for t, _ in self.recs) or t0 in self.before: return
        pics, n = pictures.filled(pictures.window_pictures(self.pics, t0))
        if pics is None and self.began and t0 < self.began:          # the watch was not running yet: not a window that failed, and not counted
            self.before.add(t0); self.log(type="window", start=t0.strftime(F), read=False, note="before the watch started"); return
        answer, note = None, f"{n} of 60 pictures missing"
        if pics is not None:
            try: answer, note = self.read_window(t0, pics)
            except Exception as e: answer, note = None, f"reader failed: {type(e).__name__}: {e}"
        (self.dir / "answers" / f"{t0:%Y-%m-%d_%H-%M-%S}.json").write_text(json.dumps({"start": t0.strftime(F), "reader": self.label, "answer": answer, "note": note}, indent=1) + "\n")
        self.recs.append((t0, answer)); self.recs.sort(key=lambda r: r[0])
        self.log(type="window", start=t0.strftime(F), read=answer is not None, note=note)
        if answer is not None: self.last_read = t0 + dt.timedelta(seconds=pictures.WINDOW_S); self.down_said = False
        for a in rules.alerts(self.recs, self.start):
            self.say(a["key"], a["title"], a["message"] + " Go and look.", send=send)

    def morning(self, send=True):
        sm = rules.summary(self.recs); sm.update({"night": f"{self.start:%Y-%m-%d}", "reader": self.label, "windows_read": sum(1 for _, a in self.recs if a is not None),
                                                  "windows": len(self.recs), "messages": self.messages})
        late = self.began is not None and self.began > self.start + dt.timedelta(seconds=pictures.WINDOW_S)
        if late: sm["watch_started"] = self.began.strftime(F)
        (self.dir / "morning.json").write_text(json.dumps(sm, indent=1) + "\n")
        horse = rules.HORSE
        if sm["lie_downs"]:
            parts = [f"down {x['down'][11:16]} to {x['up_or_last_seen'][11:16]} ({round(x['minutes'])} min)" for x in sm["lie_downs"]]
            text = f"{horse}: {len(parts)} lie down{'s' if len(parts) != 1 else ''}: " + "; ".join(parts) + "."
        else: text = f"{horse}: no lie down read."
        flat = sum(x["minutes"] for x in sm["flat"])
        if flat: text += f" Flat {round(flat)} min in all."
        if sm["rolls"]: text += f" Rolls: {len(sm['rolls'])}."
        text += f" {sm['windows_read']} of {sm['windows']} windows read."
        if late: text += f" The watch started at {self.began:%H:%M}; the time before that is not counted."
        text += f" If you have no morning message by {by_when(self.s)}, the watch is not running."
        self.say("morning", f"{horse}: the night", text, urgent=False, send=send)
        return sm

    # ---- for the horse page
    def page(self, newest):
        dst = self.s.get("horse_page_folder")
        if not dst or newest is None: return
        dst = Path(self.s["_folder"]) / dst; hid = self.s.get("horse_id", "horse1")
        (dst / "pictures").mkdir(parents=True, exist_ok=True); (dst / "status").mkdir(parents=True, exist_ok=True)
        tmp = dst / "pictures" / f".{hid}.jpg"; shutil.copyfile(newest, tmp); tmp.replace(dst / "pictures" / f"{hid}.jpg")
        segs, _, _ = rules.timeline(self.recs) if self.recs else ([], [], [])
        last = next((s for s in reversed(segs) if s[2] != "unknown"), None)
        (dst / "status" / f"{hid}.json").write_text(json.dumps({"picture_time": pictures.time_of(newest).strftime(F), "posture": last[2] if last else "not read yet",
                                                                "read_up_to": last[1].strftime(F) if last else None, "reader": self.label}))

    # ---- live, from a camera
    def run(self):
        url = camera_url(self.s)
        if camera_missing(self.s): sys.exit(camera_missing(self.s))
        self.pics.mkdir(parents=True, exist_ok=True)
        cam, cam_wait, cam_since, began = None, 0, 0, dt.datetime.now()
        def _stop(*_): raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, _stop); signal.signal(signal.SIGINT, _stop)      # stop cleanly however the stop is asked for, so the camera reader never stays behind
        print(f"watching {rules.HORSE} with {self.label}; night {self.s.get('night_start', '20:00')} to {self.s.get('night_end', '07:00')}. Stop with Ctrl-C.", flush=True)
        try:
            while True:
                now = dt.datetime.now(); start, end = night_of(now - dt.timedelta(seconds=90), self.s)       # 90 seconds of grace, so the last window of a night is still read
                if cam is None or cam.poll() is not None:
                    if cam is not None and time.time() >= cam_wait:
                        print("the camera stream ended: " + (cam.stderr.read() or b"").decode(errors="replace")[-200:].strip(), flush=True); cam = None; cam_wait = time.time() + 30
                    if cam is None and time.time() >= cam_wait: cam = pictures.start_camera(url, self.pics); cam_since = time.time()
                newest = max(self.pics.glob("p_*.jpg"), default=None, key=lambda p: p.name)
                if cam is not None and cam.poll() is None and time.time() - cam_since > STALE_S and (newest is None or (now - pictures.time_of(newest)).total_seconds() > STALE_S):
                    print(f"no new picture for {STALE_S} seconds: starting the camera reader again", flush=True); cam.kill(); cam.wait(); cam = None; cam_wait = time.time() + 10
                if self.dir is None or self.start != start:
                    if self.dir is not None and self.recs and "morning" not in self.sent: self.morning()
                    self.open(start); self.first_start(now)
                self.page(newest)
                if start <= now:
                    t = pictures.window_start(start)
                    while t + dt.timedelta(seconds=pictures.WINDOW_S + 15) <= min(now, end + dt.timedelta(seconds=15)):
                        if t >= start - dt.timedelta(seconds=pictures.WINDOW_S): self.window(t)
                        t += dt.timedelta(seconds=pictures.WINDOW_S)
                    ref = max(self.last_read or start, began)          # a watch started in the middle of the night counts from when it started
                    if not self.down_said and now < end and (now - ref).total_seconds() > QUIET_S + pictures.WINDOW_S:
                        self.down_said = True
                        self.say(f"down@{now:%Y%m%d_%H%M}", f"{rules.HORSE}: the watch is down", f"Nothing could be read since {ref:%H:%M}. The camera, this computer or the connection may be down. The horse is not being watched.")
                    if now >= end + dt.timedelta(seconds=30) and self.recs and "morning" not in self.sent: self.morning()       # after the last window has been read
                for p in self.pics.glob("p_*.jpg"):
                    t = pictures.time_of(p)
                    if t and (now - t).total_seconds() > KEEP_PICTURES_H * 3600: p.unlink()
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
            while t < D("21:30:00"): (n.pics / f"p_{t:%Y%m%d_%H%M%S}.jpg").write_bytes(b"x" * 4000); t += dt.timedelta(seconds=10)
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
        check2("every morning message ends with: If you have no morning message by 8 AM, the watch is not running.", all(x.messages[-1]["message"].endswith(" If you have no morning message by 8 AM, the watch is not running.") for x in (n, n2, n3)))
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
    print("self test " + ("passed" if ok else "FAILED")); return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(selftest())
    print(__doc__)
