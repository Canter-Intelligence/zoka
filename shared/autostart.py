#!/usr/bin/env python3
"""autostart.py: on a Mac, have the night watch and the horse page start by themselves every time you log in, and
start again if they ever stop. This is what brings the watch back after a power cut or a restart.

From the top folder of the kit:

  .venv/bin/python shared/autostart.py on        set it up and start both now
  .venv/bin/python shared/autostart.py status    say whether both are running
  .venv/bin/python shared/autostart.py off       stop both and remove the set up
  .venv/bin/python shared/autostart.py --selftest

"on" writes two small files into the folder Library/LaunchAgents of your home folder (zoka.watch.plist and
zoka.page.plist). They hold the place of this kit on your computer and nothing else: no camera address, no user name
and no password. What the two programs print goes to Library/Logs/zoka-watch.log and zoka-page.log.

It starts the local watch (zoka-local). The optional upgrade is not started this way, because its key must not be
written into a file.

Two things this cannot do for you: the Mac itself must turn on again after a power cut, and somebody (or the Mac's
automatic login) must log in. Until someone has logged in, nothing is watching.
"""
import os, plistlib, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
JOBS = {"zoka.watch": ("zoka-local/watch.py", "zoka-watch.log"), "zoka.page": ("horse-page/serve.py", "zoka-page.log")}
ASKS_FIRST = ("Desktop", "Documents", "Downloads")      # macOS does not let a program that starts by itself read these without asking


def asks_first(kit, home):
    """The name of the protected folder the kit sits in, or "" when it sits somewhere a program started at login may read."""
    kit, home = Path(kit), Path(home)
    return next((n for n in ASKS_FIRST if kit == home / n or home / n in kit.parents), "")


def plists(kit, python, ffmpeg_folder, home):
    """The two set up files as plain values: {file name: contents}."""
    out = {}
    for label, (program, log) in JOBS.items():
        run = [str(python), str(Path(kit) / program)]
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


def on():
    home = Path.home(); agents = home / "Library/LaunchAgents"
    where = asks_first(KIT, home)
    if where: sys.exit(f"The kit is inside your {where} folder. A program that starts by itself is not allowed to read that folder without asking.\n"
                       "Move the kit's folder into your home folder (the one with your name), do the install lines of step 2 of the guide again there, and run this again.")
    sys.path.insert(0, str(HERE)); import night
    s = night.load_settings(KIT / "zoka-local" / "settings.json")
    if night.camera_missing(s): sys.exit(night.camera_missing(s) + "\nFill in zoka-local/settings.json first (step 6 of the guide).")
    if night.stand_in(s): sys.exit("camera_address in zoka-local/settings.json names a recorded video, not a camera. That is for trying things out (step 4 of the guide).\n"
                                   "A watch that starts by itself is for a real camera: put the camera's address there first (step 6), then run this again.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg: sys.exit("ffmpeg is not installed (see the guide, step 2)")
    if not (KIT / ".venv").exists() or KIT / ".venv" not in Path(sys.executable).parents: sys.exit("Start this with the kit's own Python, as the guide shows:  .venv/bin/python shared/autostart.py on")
    agents.mkdir(parents=True, exist_ok=True); (home / "Library/Logs").mkdir(parents=True, exist_ok=True)
    late = False
    for name, body in plists(KIT, sys.executable, Path(ffmpeg).parent, home).items():
        f = agents / name
        with open(f, "wb") as fh: plistlib.dump(body, fh)
        if not start(body["Label"], f): late = True
    if late: print("The set up is written. It could not be started from here; both programs will start the next time you log in on this Mac."); return 0
    print("Done. The watch and the horse page are running now, and will start by themselves every time you log in on this Mac.\n"
          "Close the two terminal windows of step 7 if they are still open: you do not need them any more.\n"
          "Check with:  .venv/bin/python shared/autostart.py status"); return 0


def off():
    for label in JOBS:
        stop(label); f = Path.home() / "Library/LaunchAgents" / (label + ".plist")
        if f.exists(): f.unlink()
    print("Stopped and removed. Nothing starts by itself any more."); return 0


def status():
    for label, (program, log) in JOBS.items():
        there = (Path.home() / "Library/LaunchAgents" / (label + ".plist")).exists()
        print(f"{program}: " + ("running" if running(label) else "set up, but NOT running now; look at Library/Logs/" + log + " in your home folder" if there else "not set up"))
    return 0


def selftest():
    import tempfile
    ok = True
    def check(what, hit):
        nonlocal ok
        ok &= bool(hit); print(("PASS  " if hit else "FAIL  ") + what)
    home = Path("/people/someone"); kit = home / "zoka"
    p = plists(kit, kit / ".venv/bin/python", "/opt/homebrew/bin", home)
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
    print("self test " + ("passed" if ok else "FAILED")); return 0 if ok else 1


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "--selftest": return selftest()
    if what not in ("on", "off", "status"): print(__doc__); return 1
    if sys.platform != "darwin": sys.exit("This command is for a Mac. On Linux, use a systemd service; this kit has no written steps for that yet.")
    return {"on": on, "off": off, "status": status}[what]()


if __name__ == "__main__":
    sys.exit(main())
