#!/usr/bin/env python3
"""watch.py: the optional upgrade. Watch one horse through the night with the commercial video model.

  export OPENAI_API_KEY=...            your own key, in this terminal only (the name of the variable goes with the
                                       provider in settings.json; this is the one for the provider we use)
  python3 watch.py                     watch the camera named in settings.json (leave it running)
  python3 watch.py --video FILE [FILE ...] --start "2026-01-10 21:30:00"
                                       recorded video as a stand in camera, read at once; messages are printed, not sent.
                                       THIS SENDS THE VIDEO TO THE PROVIDER AND COSTS MONEY, like a real night.
  python3 watch.py --check             read settings.json and say what is missing; sends nothing

Every 10 minutes the 60 pictures of the window become one short video with the clock printed on it; ask.py sends it and
deletes it at the provider once the answer is saved; ../shared/rules.py decides what is worth an alert. The night stops
asking when the spending limit in settings.json is reached, and says so once.
"""
import argparse, datetime as dt, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "shared"))
import ask, night, pictures

UNKNOWN_COST_USD = 0.15          # counted for a request whose cost could not be read


def spent(folder):
    tot = 0.0
    for f in Path(folder).glob("requests/*.json"):
        d = json.loads(f.read_text()); tot += d["cost_usd"] if d.get("cost_usd") is not None else (UNKNOWN_COST_USD if d.get("http") else 0.0)
    return round(tot, 4)


def main():
    ap = argparse.ArgumentParser(description="Watch one horse through the night with the commercial video model.")
    ap.add_argument("--settings", default=str(HERE / "settings.json")); ap.add_argument("--video", nargs="+"); ap.add_argument("--start")
    ap.add_argument("--out"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    s = night.load_settings(a.settings); cfg = ask.config(s); key = os.environ.get(cfg["key_env"], "").strip(); cap = float(s.get("spend_limit_usd_per_night", 10))
    if a.check:
        print("settings read"); print(f"provider: {cfg['provider']}, model: {cfg['model']}"); print("key: " + ("set in this terminal" if key else f"NOT set (export {cfg['key_env']}=...)"))
        night.check_camera(s)
        print(f"spending limit: {cap:.2f} US dollars a night"); print("phone alerts: " + ("topic set" if s.get("ntfy_topic") else "not set; messages are only printed"))
        return 0
    if not key: sys.exit(f"set the environment variable {cfg['key_env']} to your own key first (see README.md)")

    def read_window(t0, pics):
        (n.dir / "requests").mkdir(exist_ok=True); (n.dir / "videos").mkdir(exist_ok=True)
        if spent(n.dir) >= cap:
            n.say("limit", f"{s.get('horse', 'Your horse')}: spending limit reached", f"The limit of {cap:.2f} US dollars for this night is reached. The video model is not asked again tonight. The horse is not being watched.", send=not a.video)
            return None, "spending limit reached; not sent"
        stem = f"{t0:%Y-%m-%d_%H-%M-%S}"; vid = n.dir / "videos" / f"{stem}.mp4"
        info = pictures.make_video(pics, vid)
        if info["frames"] != 60: return None, f"{info['frames']} frames in the video, not 60; not sent"
        r = ask.ask(vid, t0.strftime(night.F), key, cfg, s.get("timezone_words", "local time"))
        if r["answer"] is None and r.get("http") in (0, 500, 502, 503, 504):          # one more try at once after a provider or network failure
            (n.dir / "requests" / f"{stem}_first_try.json").write_text(json.dumps(r, indent=1) + "\n"); r = ask.ask(vid, t0.strftime(night.F), key, cfg, s.get("timezone_words", "local time"))
        (n.dir / "requests" / f"{stem}.json").write_text(json.dumps(r, indent=1) + "\n")
        note = f"cost {r['cost_usd']}, {r['seconds']} s, deleted at the provider: {r['deleted'] and r['gone_after_delete']}" + (f"; {r['problem']}" if r["problem"] else "")
        return r["answer"], note

    n = night.Night(s, read_window, "video model " + cfg["model"], a.out or (night.trial_folder(s) if a.video else None))
    if a.video:
        if not a.start: sys.exit('give --start "YYYY-MM-DD HH:MM:SS": the clock time at which the first video begins')
        sm = n.replay([Path(v) for v in a.video], dt.datetime.strptime(a.start, night.F))
        print(json.dumps({k: sm[k] for k in ("lie_downs", "flat", "rolls", "not_read", "set_aside", "windows_read", "windows")}, indent=1)); print(f"spent: {spent(n.dir):.2f} US dollars")
        return 0
    n.run()


if __name__ == "__main__":
    sys.exit(main())
