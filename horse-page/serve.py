#!/usr/bin/env python3
"""serve.py: show the horse page to phones and computers on your own network.

  python3 serve.py                        then open http://THIS-COMPUTER'S-ADDRESS:8010/ on your phone (same Wi-Fi)
  python3 serve.py 8020                   another port
  python3 serve.py --address 127.0.0.1    answer only on one address of this computer (see "Who can see it" below)
  python3 serve.py --selftest

The horses on the page come from the night watch's own settings (../zoka-local/settings.json, or ../video-model/),
so there is nothing to fill in here: the page takes the horse's name and horse_id from there and nothing else. The
camera address, user name and password in those files are never sent to anyone. Until a watch has settings, the page
shows the made up example horses of settings.json in this folder.

Who can see it: the page has NO login and is not encrypted. Anyone on the same network as this computer can open it
and see the pictures, the horses' names and the notes: on a barn Wi-Fi shared with boarders, staff or guests, that is
all of them. Nobody outside that network can, unless you set that up yourself; this kit does not open anything to the
internet. To keep the page to yourself:
  - run it only on a network that is yours alone (your own router, or a separate network for the camera and this
    computer), not on a shared or guest Wi-Fi; or
  - give --address with the address this computer has in a private network app such as Tailscale or WireGuard: the
    page then answers only there, to your own devices, and also when you are away; or
  - give --address 127.0.0.1: the page then answers only on this computer itself; or
  - do not start the page at all. The watch and the phone messages work without it.

It hands out only the page itself, the current picture of each horse and what the cards say. Nothing else in this
folder or on this computer can be fetched through it, and nothing can be changed through it.
"""
import functools, http.server, json, re, socket, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


WATCH_FOLDERS = [HERE.parent / "zoka-local", HERE.parent / "video-model"]


def watch_horses(folders=None, say=print):
    """The horses of every night watch settings file: name and id, and the optional stall and note lines. Nothing else is taken."""
    out, seen = [], set()
    for folder in (folders or WATCH_FOLDERS):
        files = sorted(Path(folder).glob("*.json"), key=lambda f: (f.name != "settings.json", f.name))
        for f in files:
            if f.name == "settings.example.json": continue
            text = f.read_text(encoding="utf-8", errors="replace")
            try: s = json.loads(text)
            except ValueError:
                try: s = json.loads(text.translate({0x201C: '"', 0x201D: '"', 0x201E: '"', 0x201F: '"'}))       # curly quote marks from an editor are read as straight ones
                except ValueError: s = None
            if s is None:
                say(f"{f.parent.name}/{f.name} could not be read; its horse is left off the page. Run that watch with --check to see which line is wrong."); continue
            if not isinstance(s, dict) or "camera_address" not in s: continue
            hid = str(s.get("horse_id") or "horse1")
            if hid in seen:
                say(f"{f.parent.name}/{f.name} has the same horse_id ({hid}) as another settings file; its horse is left off the page. Give every horse its own horse_id."); continue
            seen.add(hid); out.append({"id": hid, "name": str(s.get("horse") or hid), "stall": str(s.get("stall") or ""), "note": str(s.get("note") or "")})
    return out


def page_settings(folders=None, say=print):
    """What the page is given as settings.json: the title and the horses, and never a camera line."""
    try: mine = json.loads((HERE / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): mine = {}
    horses = watch_horses(folders, say); examples = not horses
    return {"title": "Example horses" if examples else mine.get("title") or "Horses", "picture_old_after_minutes": mine.get("picture_old_after_minutes", 3),
            "examples": examples, "horses": horses or mine.get("example_horses") or []}


WORDS = {"standing": "Standing", "lying": "Lying down", "unknown": "Not read", "not read yet": "Not read yet"}
READ_OLD_MIN = 25          # a posture read longer ago than this is not shown as the horse's posture now


def card(horse, st, now, old_after=3):
    """What one card says, worked out here on the watching computer and with its clock, so a phone in another time zone
    or with a wrong clock shows the same. st is the status the night watch wrote (or None), now is seconds since 1970.
    Returns the horse's lines plus tag (the posture word), down, note, old (a warning shown in red, or "") and test."""
    out = dict(horse, tag="No reading yet", down=False, old="", test=False, note=horse.get("note") or "")
    if not isinstance(st, dict): out["old"] = "No picture from the watch yet"; return out
    hhmm = lambda k: (st.get(k) or "")[11:16]
    def minutes(k):
        e = st.get(k + "_epoch")
        if e is None and st.get(k if k != "picture" else "picture_time"):       # a status written by an older watch: its clock time, read on this computer
            try: e = time.mktime(time.strptime(st[k if k != "picture" else "picture_time"], "%Y-%m-%d %H:%M:%S"))
            except ValueError: e = None
        return None if e is None else (now - e) / 60
    pic, read = minutes("picture"), minutes("read_up_to")
    out["test"] = bool(st.get("stand_in"))
    extra = (". " + out["note"]) if out["note"] else ""
    if pic is None or pic > old_after or pic < -2:
        out["tag"] = "Not known"
        out["old"] = "No picture time from the watch" if pic is None else f"No new picture for {round(pic)} minutes" if pic > 0 else "The picture is from later than this computer's clock; check the clock"
    elif st.get("watching") is False:
        out["tag"] = "Not watching now"; out["note"] = f"Picture {hhmm('picture_time')}. The watch reads from {st.get('night_start', '20:00')} to {st.get('night_end', '07:00')}" + extra
    elif st.get("posture") in (None, "not read yet") or read is None:
        since = None if st.get("watching_since_epoch") is None else (now - st["watching_since_epoch"]) / 60
        if since is not None and since > READ_OLD_MIN:                # the hours of the watch began long ago and nothing was ever read: a failed night, not a start
            out["tag"] = "Not known"; out["old"] = f"The picture is new, but nothing has been read since the watch began at {st.get('watching_since', '')[11:16]}"
        else: out["tag"] = "Not read yet"; out["note"] = f"Picture {hhmm('picture_time')}" + extra
    elif read > READ_OLD_MIN:
        out["tag"] = "Not known"; out["old"] = f"The picture is new, but nothing has been read since {hhmm('read_up_to')}"
    else:
        out["tag"] = WORDS.get(st["posture"], str(st["posture"])); out["down"] = st["posture"] == "lying"
        out["note"] = f"Picture {hhmm('picture_time')}, read up to {hhmm('read_up_to')}" + extra
    return out


def cards(folders=None, say=print, now=None, status_folder=None):
    """Everything the page shows, as one answer: the title, the clock of this computer, and a card for each horse."""
    r = page_settings(folders, say); now = time.time() if now is None else now; out = []
    for h in r["horses"]:
        try: st = json.loads((Path(status_folder or HERE / "status") / f"{h['id']}.json").read_text())
        except (OSError, ValueError): st = None
        out.append(card(h, st, now, r["picture_old_after_minutes"]))
    return {"title": r["title"], "examples": r["examples"], "clock": time.strftime("%H:%M", time.localtime(now)), "horses": out}


ALLOWED = re.compile(r"/(|index\.html|pictures/[A-Za-z0-9_-]+\.(jpg|svg))$")


class Quiet(http.server.SimpleHTTPRequestHandler):
    said = set()
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/cards.json":
            def once(text):
                if text not in Quiet.said: Quiet.said.add(text); print(text, flush=True)
            body = json.dumps(cards(say=once)).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        if not ALLOWED.fullmatch(path): return self.send_error(404)          # the page, the pictures and nothing else
        super().do_GET()
    do_HEAD = do_GET
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()       # a current picture, never an old copy
    def log_message(self, *a): pass
    def do_POST(self): self.send_error(405)
    do_PUT = do_DELETE = do_POST


def selftest():
    import tempfile
    ok = True
    def check(what, hit):
        nonlocal ok
        ok &= bool(hit); print(("PASS  " if hit else "FAIL  ") + what)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); said = []
        check("no watch settings yet: the made up example horses are shown and marked as examples", (lambda r: r["examples"] and len(r["horses"]) == 3)(page_settings([d], said.append)))
        (d / "settings.example.json").write_text('{"horse": "Not this one", "horse_id": "x", "camera_address": ""}')
        (d / "settings.json").write_text('{"horse": "Thimble", "horse_id": "thimble", "camera_address": "rtsp://192.0.2.20/s", "camera_user": "someone", "camera_password": "made-up-word"}')
        (d / "stall2.json").write_text('{"horse": "Moth", "horse_id": "moth", "camera_address": "", "stall": "Stall 2"}')
        (d / "stall3.json").write_text('{\u201chorse\u201d: \u201cQuince\u201d, \u201chorse_id\u201d: \u201cquince\u201d, \u201ccamera_address\u201d: \u201c\u201d}', encoding="utf-8")
        (d / "broken.json").write_text('{"horse": "Lost" "horse_id": "lost"}')
        r = page_settings([d], said.append); text = json.dumps(r)
        check("watch settings files: their horses, settings.json first, the example file left out", [h["id"] for h in r["horses"]][:2] == ["thimble", "moth"] and not r["examples"])
        check("a settings file saved with curly quote marks is read all the same", [h["name"] for h in r["horses"]] == ["Thimble", "Moth", "Quince"])
        check("the name and the optional stall line are taken", r["horses"][0]["name"] == "Thimble" and r["horses"][1]["stall"] == "Stall 2")
        check("no camera address, user name or password reaches the page", not any(w in text for w in ("192.0.2.20", "someone", "made-up-word", "camera")))
        check("a settings file that cannot be read is said once by name and left off", len(said) == 1 and "broken.json" in said[0])
    # what a card says (the cases an outside review found, Dec 21 2026)
    now = 1_800_000_000; h = {"id": "thimble", "name": "Thimble", "stall": "", "note": ""}
    ST = lambda **kw: dict({"picture_time": "2026-01-10 21:40:10", "picture_epoch": now - 20, "posture": "lying", "read_up_to": "2026-01-10 21:30:00", "read_up_to_epoch": now - 620, "watching": True, "night_start": "20:00", "night_end": "07:00", "stand_in": False}, **kw)
    c = card(h, ST(), now)
    check("a current picture and a reading 10 minutes old: the posture is shown, with both times", c["tag"] == "Lying down" and c["down"] and not c["old"] and c["note"] == "Picture 21:40, read up to 21:30")
    c = card(h, ST(read_up_to_epoch=now - 3 * 3600, read_up_to="2026-01-10 18:40:00"), now)
    check("a current picture with a posture read three hours ago: the old posture is NOT shown, and the card says so in red", c["tag"] == "Not known" and not c["down"] and "nothing has been read since 18:40" in c["old"])
    c = card(h, ST(picture_epoch=now - 600), now)
    check("no new picture for 10 minutes: said in red, and no posture is shown", c["old"] == "No new picture for 10 minutes" and c["tag"] == "Not known")
    c = card(h, ST(watching=False), now)
    check("outside the hours of the watch: the card says it is not watching now, and when it does", c["tag"] == "Not watching now" and "from 20:00 to 07:00" in c["note"] and not c["down"])
    check("the age of a picture is worked out on this computer, so a phone in another time zone gets the same card", card(h, ST(), now) == card(h, ST(), now) and "epoch" in "picture_epoch")
    check("a recorded video in place of the camera is marked as a test on the card", card(h, ST(stand_in=True), now)["test"] is True and card(h, ST(), now)["test"] is False)
    check("no status from the watch yet: said, and no posture", card(h, None, now)["old"] == "No picture from the watch yet")
    # the second outside review (Dec 21 2026)
    c = card(h, ST(posture="not read yet", read_up_to=None, read_up_to_epoch=None, watching_since="2026-01-10 20:00:00", watching_since_epoch=now - 15 * 60), now)
    check("the watch began 15 minutes ago and nothing is read yet: Not read yet, as expected at the start", c["tag"] == "Not read yet" and not c["old"])
    c = card(h, ST(posture="not read yet", read_up_to=None, read_up_to_epoch=None, watching_since="2026-01-10 20:00:00", watching_since_epoch=now - 100 * 60), now)
    check("the watch began 100 minutes ago and nothing was ever read: said in red, not shown as a start", c["tag"] == "Not known" and "nothing has been read since the watch began at 20:00" in c["old"])
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); said = []
        (d / "settings.json").write_text('{"horse": "Thimble", "horse_id": "horse1", "camera_address": ""}'); (d / "stall2.json").write_text('{"horse": "Moth", "horse_id": "horse1", "camera_address": ""}')
        check("two settings files with the same horse_id: the second horse is left off, and that is said by name", [x["name"] for x in watch_horses([d], said.append)] == ["Thimble"] and len(said) == 1 and "stall2.json" in said[0] and "same horse_id" in said[0])
    check("only the page and the pictures can be fetched: no settings file, no program, no other folder", all(ALLOWED.fullmatch(x) for x in ("/", "/index.html", "/pictures/horse1.jpg", "/pictures/no-picture.svg")) and not any(ALLOWED.fullmatch(x) for x in ("/settings.json", "/serve.py", "/status/horse1.json", "/../zoka-local/settings.json", "/pictures/../serve.py", "/pictures/.horse1.jpg", "/README.md")))
    print("self test " + ("passed" if ok else "FAILED")); return 0 if ok else 1


def main():
    if "--selftest" in sys.argv: return selftest()
    args = sys.argv[1:]; only = None
    if "--address" in args:
        i = args.index("--address")
        if i + 1 >= len(args): sys.exit("give an address after --address, for example --address 127.0.0.1")
        only = args[i + 1]; del args[i:i + 2]
    port = int(args[0]) if args else 8010
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("192.0.2.1", 9)); mine = s.getsockname()[0]; s.close()   # no packet is sent
    except OSError: mine = "THIS-COMPUTER"
    try: srv = http.server.ThreadingHTTPServer((only or "0.0.0.0", port), functools.partial(Quiet, directory=str(HERE)))
    except OSError as e: sys.exit(f"the page could not be started on {only or 'this computer'}, port {port}: {e.strerror}. Is it already running, or is the address not one of this computer's?")
    if only: mine = only; print(f"the page answers only on {only}", flush=True)
    else: print("NO LOGIN: anyone on the same network as this computer can open this page and see the pictures. On a shared barn Wi-Fi that is everyone on it. To keep it to yourself, see the top of serve.py or step 7 of the guide.", flush=True)
    r = page_settings(); first = r["horses"][0]["id"] if r["horses"] else "horse1"
    if r["examples"]: print("no night watch settings found yet: the page shows the made up example horses", flush=True)
    else: print("horses on the page: " + ", ".join(h["name"] for h in r["horses"]), flush=True)
    print(f"horse page: http://{mine}:{port}/   (one horse: add #{first} to the address). Stop with Ctrl-C.", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: print("stopped")


if __name__ == "__main__":
    sys.exit(main())
