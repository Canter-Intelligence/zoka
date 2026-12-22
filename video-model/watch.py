#!/usr/bin/env python3
"""watch.py: the optional upgrade. Watch one horse through the night with the commercial video model.

  read -s OPENAI_API_KEY; export OPENAI_API_KEY
                                       type that line, press Return, paste your own key, press Return again. The key
                                       is not shown and is not kept in the terminal's history. (The name of the
                                       variable goes with the provider in settings.json; this is the one we use.)
  python3 watch.py                     watch the camera named in settings.json (leave it running)
  python3 watch.py --video FILE [FILE ...] --start "2026-01-10 21:30:00"
                                       recorded video as a stand in camera, read at once; messages are printed, not sent.
                                       THIS SENDS THE VIDEO TO THE PROVIDER AND COSTS MONEY, like a real night.
  python3 watch.py --check             read settings.json and say what is missing; sends nothing

Every 10 minutes the 60 pictures of the window become one short video with the clock printed on it; ask.py sends it and
deletes it at the provider as soon as the answer has come back; ../shared/rules.py decides what is worth an alert. The
night stops asking when one more request could pass the spending limit in settings.json, and says so once. The window
videos kept on this computer are deleted after 24 hours, like the pictures.
"""
import argparse, datetime as dt, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "shared"))
import ask, night, pictures

def main():
    ap = argparse.ArgumentParser(description="Watch one horse through the night with the commercial video model.")
    ap.add_argument("--settings", default=str(HERE / "settings.json")); ap.add_argument("--video", nargs="+"); ap.add_argument("--start")
    ap.add_argument("--out"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    s = night.load_settings(a.settings); cfg = ask.config(s); key = os.environ.get(cfg["key_env"], "").strip(); cap = ask.spend_limit(s)
    second = ask.second_look_setting(s)          # on unless the settings say false
    if a.check:
        print("settings read"); print(f"provider: {cfg['provider']}, model: {cfg['model']}"); print(f"videos and the key go to: {cfg['api']} and nowhere else")
        print("key: " + ("set in this terminal" if key else f"NOT set (see README.md, Set it up, step 3; the variable is {cfg['key_env']})"))
        night.check_camera(s)
        print(f"spending limit: {cap:.2f} US dollars a night; the night stops asking when one more request could pass it")
        print("second look at a window read as lying from start to end: " + ("ON (one more request for each such window)" if second else "OFF (second_look is false in the settings)"))
        print("phone alerts: " + ("topic set" if s.get("ntfy_topic") else "not set; messages are only printed"))
        return 0
    if not key: sys.exit(f"set the environment variable {cfg['key_env']} to your own key first (see README.md)")

    def read_window(t0, pics):
        (n.dir / "requests").mkdir(exist_ok=True); (n.dir / "videos").mkdir(exist_ok=True)
        left = ask.retry_leftovers(n.root, key, cfg, n.problem)          # one list for every night, so an upload left by an earlier night is tried again
        stem = f"{t0:%Y-%m-%d_%H-%M-%S}"; vid = n.dir / "videos" / f"{stem}.mp4"
        if not ask.room(n.dir, cap)[0]: r = {"limit": True, "problem": "spending limit reached; not sent"}      # before the video is even made
        else:
            info = pictures.make_video(pics, vid)
            if info["frames"] != 60: return None, f"{info['frames']} frames in the video, not 60; not sent"
            r = ask.send_window(vid, t0.strftime(night.F), key, cfg, n.dir, cap, stem, s.get("timezone_words", "local time"), second, n.problem, leftovers=n.root)
        return after(r, left)

    def after(r, left):
        """What one window's result means for the owner. An upload that was not deleted, on any try of this window or
        left over from before, comes first: it is reported even when the spending limit stops the reading."""
        if r.get("undeleted") or r.get("deleted") is False or r.get("gone_after_delete") is False or left:
            n.say("undeleted", f"{s.get('horse', 'Your horse')}: an upload was not deleted", f"A video sent to the provider could not be confirmed deleted there. The watch tries again before every window, on later nights too. If it is still there tomorrow, delete it by hand in the provider's account pages (Files); its id is in undeleted_uploads.json in the folder {n.root.name} beside the settings.", send=not a.video)
        if r.get("limit") or r.get("limit_after"):
            n.say("limit", f"{s.get('horse', 'Your horse')}: spending limit reached", f"{ask.spent(n.dir):.2f} of the limit of {cap:.2f} US dollars for this night are counted as spent, and one more request could pass it. The video model is not asked again tonight. The horse is not being watched.", send=not a.video)
        if r.get("limit"): return None, r["problem"]
        cost = (r.get("cost_usd") or 0) + (r.get("second_cost_usd") or 0)
        note = f"cost {round(cost, 4) if r.get('cost_usd') is not None else None}, {r['seconds']} s, every upload deleted at the provider: {bool(r['deleted'] and r['gone_after_delete'] and not r.get('undeleted'))}" + (f"; second look {r['second']}" if r.get("second") else "") + (f"; {r['problem']}" if r["problem"] else "")
        return r["answer"], note

    n = night.Night(s, read_window, "video model " + cfg["model"], a.out or (night.trial_folder(s) if a.video else None))
    if a.video:
        if not a.start: sys.exit('give --start "YYYY-MM-DD HH:MM:SS": the clock time at which the first video begins')
        sm = n.replay([Path(v) for v in a.video], dt.datetime.strptime(a.start, night.F))
        print(json.dumps({k: sm[k] for k in ("lie_downs", "flat", "rolls", "not_read", "set_aside", "windows_read", "windows")}, indent=1)); print(f"spent: {ask.spent(n.dir):.2f} US dollars")
        return 0
    n.run()


if __name__ == "__main__":
    sys.exit(main())
