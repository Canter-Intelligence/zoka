#!/usr/bin/env python3
"""serve.py: show the horse page to phones and computers on your own network.

  python3 serve.py            then open http://THIS-COMPUTER'S-ADDRESS:8010/ on your phone (same Wi-Fi)
  python3 serve.py 8020       another port
  python3 serve.py --selftest

The horses on the page come from the night watch's own settings (../zoka-local/settings.json, or ../video-model/),
so there is nothing to fill in here: the page takes the horse's name and horse_id from there and nothing else. The
camera address, user name and password in those files are never sent to anyone. Until a watch has settings, the page
shows the made up example horses of settings.json in this folder.

It serves only this folder, read only, with no login. Anyone on your Wi-Fi can open it; nobody outside can, unless you
set that up yourself. Seeing the page away from home is your own choice and your own setup (for example a private
network app such as Tailscale or WireGuard); this kit does not open anything to the internet.
"""
import functools, http.server, json, socket, sys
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
            if hid in seen: continue
            seen.add(hid); out.append({"id": hid, "name": str(s.get("horse") or hid), "stall": str(s.get("stall") or ""), "note": str(s.get("note") or "")})
    return out


def page_settings(folders=None, say=print):
    """What the page is given as settings.json: the title and the horses, and never a camera line."""
    try: mine = json.loads((HERE / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): mine = {}
    horses = watch_horses(folders, say); examples = not horses
    return {"title": "Example horses" if examples else mine.get("title") or "Horses", "picture_old_after_minutes": mine.get("picture_old_after_minutes", 3),
            "examples": examples, "horses": horses or mine.get("example_horses") or []}


class Quiet(http.server.SimpleHTTPRequestHandler):
    said = set()
    def do_GET(self):
        if self.path.split("?")[0] == "/settings.json":
            def once(text):
                if text not in Quiet.said: Quiet.said.add(text); print(text, flush=True)
            body = json.dumps(page_settings(say=once)).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        super().do_GET()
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
    print("self test " + ("passed" if ok else "FAILED")); return 0 if ok else 1


def main():
    if "--selftest" in sys.argv: return selftest()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8010
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("192.0.2.1", 9)); mine = s.getsockname()[0]; s.close()   # no packet is sent
    except OSError: mine = "THIS-COMPUTER"
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", port), functools.partial(Quiet, directory=str(HERE)))
    r = page_settings(); first = r["horses"][0]["id"] if r["horses"] else "horse1"
    if r["examples"]: print("no night watch settings found yet: the page shows the made up example horses", flush=True)
    else: print("horses on the page: " + ", ".join(h["name"] for h in r["horses"]), flush=True)
    print(f"horse page: http://{mine}:{port}/   (one horse: add #{first} to the address). Stop with Ctrl-C.", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: print("stopped")


if __name__ == "__main__":
    sys.exit(main())
