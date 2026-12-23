#!/usr/bin/env python3
"""autostart.py: on a Mac, have the night watch and the horse page start by themselves every time you log in, and
start again if they ever stop. This is what brings the watch back after a power cut or a restart.

From the top folder of the kit:

  .venv/bin/python shared/autostart.py on --page all          the watch, and the picture page for everyone on the
                                                              same network (NO LOGIN: see step 8 of the guide)
  .venv/bin/python shared/autostart.py on --page 127.0.0.1    the watch, and the picture page only on the address you
                                                              give (this computer itself, or its address in a
                                                              private network app)
  .venv/bin/python shared/autostart.py on --page none         the watch only, no picture page
  .venv/bin/python shared/autostart.py on                     set up before: the same choice again. Never set up: it
                                                              stops and asks you to choose
  .venv/bin/python shared/autostart.py status                 say what is running, and who the page answers to
  .venv/bin/python shared/autostart.py off                    stop both and remove the set up
  .venv/bin/python shared/autostart.py --selftest

The page is started the way you chose in step 8 of the guide, and never any other way: there is no choice that is
made for you. A page for everyone on the network is said out loud here, in the terminal, not only in a log file.

"on" writes one or two small files into the folder Library/LaunchAgents of your home folder (zoka.watch.plist, and
zoka.page.plist if you chose a page). They hold the place of this kit on your computer and the address you chose for
the page, and nothing else: no camera address, no user name and no password. What the two programs print goes to Library/Logs/zoka-watch.log and zoka-page.log.

It starts the local watch (zoka-local). The optional upgrade is not started this way, because its key must not be
written into a file.

Two things this cannot do for you: the Mac itself must turn on again after a power cut, and somebody (or the Mac's
automatic login) must log in. Until someone has logged in, nothing is watching.
"""
import inspect, os, plistlib, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
JOBS = {"zoka.watch": ("zoka-local/watch.py", "zoka-watch.log"), "zoka.page": ("horse-page/serve.py", "zoka-page.log")}
ASKS_FIRST = ("Desktop", "Documents", "Downloads")      # macOS does not let a program that starts by itself read these without asking


def asks_first(kit, home):
    """The name of the protected folder the kit sits in, or "" when it sits somewhere a program started at login may read."""
    kit, home = Path(kit), Path(home)
    return next((n for n in ASKS_FIRST if kit == home / n or home / n in kit.parents), "")


def page_choice(words):
    """The choice after --page as "all", "none" or an address, or (None, why) when it cannot be used."""
    import re
    w = (words or "").strip()
    if w.lower() in ("all", "none"): return w.lower(), ""
    if re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.:-]*", w): return w, ""
    return None, f'"{w}" is not all, none or an address such as 127.0.0.1'


def chosen_before(agents):
    """The page choice of an earlier set up, read from the files it wrote: "all", "none", an address, or None when the
    watch was never set up to start by itself."""
    agents = Path(agents)
    if not (agents / "zoka.watch.plist").exists(): return None
    try:
        with open(agents / "zoka.page.plist", "rb") as fh: run = plistlib.load(fh)["ProgramArguments"]
    except (OSError, KeyError, ValueError): return "none"
    return run[run.index("--address") + 1] if "--address" in run and run.index("--address") + 1 < len(run) else "all"


def plists(kit, python, ffmpeg_folder, home, page="none"):
    """The set up files as plain values: {file name: contents}. page: "all" (the picture page for everyone on the
    network), an address (the page answers only there), or "none" (no page is started). Nothing is opened to the
    network unless the owner chose it."""
    out = {}
    for label, (program, log) in JOBS.items():
        if label == "zoka.page" and page == "none": continue
        run = [str(python), str(Path(kit) / program)]
        if label == "zoka.page" and page != "all": run += ["--address", page]
        if label == "zoka.watch": run = ["/usr/bin/caffeinate", "-i"] + run          # keeps the Mac from going to sleep while the watch runs
        out[label + ".plist"] = {"Label": label, "ProgramArguments": run, "WorkingDirectory": str(kit), "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 60,
                                 "EnvironmentVariables": {"PATH": f"{ffmpeg_folder}:/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONUNBUFFERED": "1"},
                                 "StandardOutPath": str(Path(home) / "Library/Logs" / log), "StandardErrorPath": str(Path(home) / "Library/Logs" / log)}
    return out


def ctl(*a): return subprocess.run(["launchctl", *a], capture_output=True, text=True)
def domain(): return f"gui/{os.getuid()}"
def running(label): return "state = running" in ctl("print", f"{domain()}/{label}").stdout


def stop(label):
    """Stops one of the two and waits until it is really gone (the Mac takes a few seconds over it)."""
    ctl("bootout", f"{domain()}/{label}")
    for _ in range(40):
        if ctl("print", f"{domain()}/{label}").returncode != 0: return
        time.sleep(0.5)


def start(label, f):
    stop(label)
    for _ in range(5):
        if ctl("bootstrap", domain(), str(f)).returncode == 0: return True
        time.sleep(2)
    return False


CHOOSE = ("Say how the picture page should start, the same way you chose in step 8 of the guide. Add one of these to the line:\n"
          "  --page all          for everyone on the same network as this computer. The page has NO LOGIN.\n"
          "  --page ADDRESS      only on that address: 127.0.0.1 for this computer itself, or its address in a private network app\n"
          "  --page none         no picture page; the watch and the phone messages work without it\n"
          "Nothing was started.")


def on(page_words=None):
    home = Path.home(); agents = home / "Library/LaunchAgents"
    if page_words is None:
        page = chosen_before(agents)
        if page is None: sys.exit(CHOOSE)
    else:
        page, why = page_choice(page_words)
        if page is None: sys.exit(why + ".\n" + CHOOSE)
    where = asks_first(KIT, home)
    if where: sys.exit(f"The kit is inside your {where} folder. A program that starts by itself is not allowed to read that folder without asking.\n"
                       "Move the kit's folder into your home folder (the one with your name), do the install lines of step 4 of the guide again there, and run this again.")
    sys.path.insert(0, str(HERE)); import night
    s = night.load_settings(KIT / "zoka-local" / "settings.json", all_day=True)
    if night.camera_missing(s): sys.exit(night.camera_missing(s) + "\nFill in zoka-local/settings.json first (step 5 of the guide).")
    if night.stand_in(s): sys.exit("camera_address in zoka-local/settings.json names a recorded video, not a camera. That is for trying things out (see 'No camera yet?' near the end of the guide).\n"
                                   "A watch that starts by itself is for a real camera: put the camera's address there first (step 5), then run this again.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg: sys.exit("ffmpeg is not installed (see the guide, step 4)")
    if not (KIT / ".venv").exists() or KIT / ".venv" not in Path(sys.executable).parents: sys.exit("Start this with the kit's own Python, as the guide shows:  .venv/bin/python shared/autostart.py on")
    agents.mkdir(parents=True, exist_ok=True); (home / "Library/Logs").mkdir(parents=True, exist_ok=True)
    late = False
    if page == "none":                                                # a page set up earlier is stopped and removed
        stop("zoka.page"); (agents / "zoka.page.plist").unlink(missing_ok=True)
    for name, body in plists(KIT, sys.executable, Path(ffmpeg).parent, home, page).items():
        f = agents / name
        with open(f, "wb") as fh: plistlib.dump(body, fh)
        if not start(body["Label"], f): late = True
    print(page_words_for(page))
    if late: print("The set up is written. It could not be started from here; it will start the next time you log in on this Mac."); return 0
    print("Done. " + ("The watch is running now, and will start by itself" if page == "none" else "The watch and the picture page are running now, and will start by themselves") + " every time you log in on this Mac.\n"
          "Close the terminal windows of steps 6 and 7 if they are still open: you do not need them any more.\n"
          "Check with:  .venv/bin/python shared/autostart.py status"); return 0


def page_words_for(page):
    """Who the picture page answers to, said out loud in the terminal."""
    if page == "none": return "PICTURE PAGE: not started. Only the watch starts by itself."
    if page == "all": return ("PICTURE PAGE: NO LOGIN. It answers to EVERYONE on the same network as this computer: on a barn Wi-Fi shared with boarders, staff or guests, that is all of them.\n"
                              "To change that, run this line again with  --page 127.0.0.1  (this computer only), --page and a private network address, or --page none.")
    return f"PICTURE PAGE: answers only on the address {page}."


def off():
    for label in JOBS:
        stop(label); f = Path.home() / "Library/LaunchAgents" / (label + ".plist")
        if f.exists(): f.unlink()
    print("Stopped and removed. Nothing starts by itself any more."); return 0


def status():
    for label, (program, log) in JOBS.items():
        there = (Path.home() / "Library/LaunchAgents" / (label + ".plist")).exists()
        print(f"{program}: " + ("running" if running(label) else "set up, but NOT running now; look at Library/Logs/" + log + " in your home folder" if there else "not set up"))
    page = chosen_before(Path.home() / "Library/LaunchAgents")
    if page is not None: print(page_words_for(page))
    return 0


def selftest():
    import tempfile
    ok = True
    def check(what, hit):
        nonlocal ok
        ok &= bool(hit); print(("PASS  " if hit else "FAIL  ") + what)
    home = Path("/people/someone"); kit = home / "zoka"
    p = plists(kit, kit / ".venv/bin/python", "/opt/homebrew/bin", home, "all")
    w, g = p["zoka.watch.plist"], p["zoka.page.plist"]
    check("two set up files, one for the watch and one for the horse page", sorted(p) == ["zoka.page.plist", "zoka.watch.plist"])
    check("the watch is run with the kit's own Python, kept awake, from the kit's folder", w["ProgramArguments"] == ["/usr/bin/caffeinate", "-i", "/people/someone/zoka/.venv/bin/python", "/people/someone/zoka/zoka-local/watch.py"] and w["WorkingDirectory"] == "/people/someone/zoka")
    check("the page is run with the kit's own Python", g["ProgramArguments"] == ["/people/someone/zoka/.venv/bin/python", "/people/someone/zoka/horse-page/serve.py"])
    check("both start at login and are started again if they stop", all(x["RunAtLoad"] is True and x["KeepAlive"] is True for x in (w, g)))
    check("ffmpeg's folder is on the path given to the watch", w["EnvironmentVariables"]["PATH"].startswith("/opt/homebrew/bin:"))
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "zoka.watch.plist"
        with open(f, "wb") as fh: plistlib.dump(w, fh)
        text = f.read_text()
        with open(f, "rb") as fh: back = plistlib.load(fh)
    check("the file reads back the same, and holds no camera line, user name or password", back == w and not any(x in text.lower() for x in ("camera", "password", "rtsp", "user_")))
    check("a kit inside Documents is refused, by name", asks_first(home / "Documents/zoka", home) == "Documents" and asks_first(home / "Desktop", home) == "Desktop")
    check("a kit in the home folder, or in a folder that only sounds like Documents, is accepted", asks_first(kit, home) == "" and asks_first(home / "Documents2/zoka", home) == "")
    # the second outside review (Dec 21 2026): the page starts the way the owner chose, and no other way
    args = inspect.signature(plists).parameters
    check("with no choice given, no picture page is set up at all: nothing is opened to the network without being asked", "page" in args and sorted(plists(kit, kit / ".venv/bin/python", "/opt/homebrew/bin", home)) == ["zoka.watch.plist"])
    one = plists(kit, kit / ".venv/bin/python", "/opt/homebrew/bin", home, "127.0.0.1") if "page" in args else {}
    check("the choice of step 8 to keep the page on one address is the one used at login", one.get("zoka.page.plist", {}).get("ProgramArguments", [])[-2:] == ["--address", "127.0.0.1"])
    check("the choice of no page sets up the watch alone", "page" in args and sorted(plists(kit, kit / ".venv/bin/python", "/opt/homebrew/bin", home, "none")) == ["zoka.watch.plist"])
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); before = globals().get("chosen_before", lambda a: "missing")
        first = before(d)
        for name, body in one.items():
            with open(d / name, "wb") as fh: plistlib.dump(body, fh)
        again = before(d); (d / "zoka.page.plist").unlink(missing_ok=True); none = before(d)
        with open(d / "zoka.page.plist", "wb") as fh: plistlib.dump(g, fh)
        check("the on line typed again later (after a change of settings) keeps the earlier choice: an address, no page, or everyone", (first, again, none, before(d)) == (None, "127.0.0.1", "none", "all"))
    try: on_plain = "page_words" in inspect.signature(on).parameters and "Nothing was started" in CHOOSE
    except NameError: on_plain = False
    check("a first set up with no choice stops and asks; nothing is started", on_plain and chosen_before(Path("/people/someone/nowhere")) is None)
    words = globals().get("page_words_for", lambda p: "")
    check("a page for everyone on the network is said out loud in the terminal, with NO LOGIN in capitals", "NO LOGIN" in words("all") and "EVERYONE" in words("all") and "NO LOGIN" not in words("127.0.0.1") and "not started" in words("none"))
    check("a choice that is not all, none or an address is refused", globals().get("page_choice", lambda w: (w, ""))("--help; rm")[0] is None and globals().get("page_choice", lambda w: (None, ""))("192.0.2.7") == ("192.0.2.7", ""))
    print("self test " + ("passed" if ok else "FAILED")); return 0 if ok else 1


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "--selftest": return selftest()
    if what not in ("on", "off", "status"): print(__doc__); return 1
    if sys.platform != "darwin": sys.exit("This command is for a Mac. On Linux, use a systemd service; this kit has no written steps for that yet.")
    if what == "on":
        rest = sys.argv[2:]
        if rest and (rest[0] != "--page" or len(rest) != 2): sys.exit(CHOOSE)
        return on(rest[1] if rest else None)
    return {"off": off, "status": status}[what]()


if __name__ == "__main__":
    sys.exit(main())
