#!/usr/bin/env python3
"""watch.py: watch one horse through the night on your own computer. Nothing leaves your property except the short
text of an alert, and only if you set up phone alerts.

  python3 watch.py                      watch the camera named in settings.json (leave it running)
  python3 watch.py --video FILE [FILE ...] --start "2026-01-10 21:30:00"
                                        read recorded video as if it were the camera, at once; messages are
                                        printed, not sent. Use this to try the software before you mount a camera.
                                        Its pictures and answers go to run-trial/ beside the settings; delete it when you like.
  python3 watch.py --check              read settings.json, load the model files, and say what is missing
  python3 watch.py --test-message       send one test message to your phone, to see that phone alerts work

Each picture is read by reader.py (a horse finder, then the posture model). The pictures of each 10 minute window
become one answer; ../shared/rules.py decides what is worth an alert. The local model reads single pictures: it
never reports a roll, and it still makes mistakes on real nights (see README.md).
"""
import sys
if not (3, 10) <= sys.version_info[:2] <= (3, 14):
    sys.exit(f"This kit needs Python 3.10 to 3.14 (the guide installs 3.13). This is Python {sys.version_info[0]}.{sys.version_info[1]}, and ONNX Runtime, which runs the model, "
             "is not offered for it.\nMake the environment again with the two lines of step 4 of guides/one-stall.md:  python3.13 -m venv --clear .venv  and then the pip line.")
import argparse, datetime as dt, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "shared"))
import night, rules
NOT_INSTALLED = "A package this kit needs is not installed in this Python ({}). Run the pip line of step 4 of guides/one-stall.md, and start the kit with .venv/bin/python as the guide shows."
try:
    import reader
    from reader import Reader
except ImportError as e: sys.exit(NOT_INSTALLED.format(e.name))


def make_reader(s):
    base = Path(s["_folder"])
    posture = base / s.get("posture_model", "weights/zoka_posture.onnx")
    finder = s.get("horse_finder_model") or None
    if not posture.exists(): sys.exit(f"{posture} is missing")
    if finder and not (base / finder).exists(): sys.exit(f"{base / finder} is missing (horse_finder_model in settings.json)")
    low = s.get("posture_min_confidence", reader.POSTURE_MIN)
    if isinstance(low, bool) or not isinstance(low, (int, float)) or not 0.34 <= low <= 0.99: sys.exit('posture_min_confidence in settings.json must be a number from 0.34 to 0.99 (leave the line out for the usual 0.5)')
    try: return Reader(posture, base / finder if finder else None, low)
    except ImportError as e: sys.exit(NOT_INSTALLED.format(e.name))


def main():
    ap = argparse.ArgumentParser(description="Watch one horse through the night, locally.")
    ap.add_argument("--settings", default=str(HERE / "settings.json")); ap.add_argument("--video", nargs="+"); ap.add_argument("--start")
    ap.add_argument("--out"); ap.add_argument("--check", action="store_true"); ap.add_argument("--test-message", action="store_true")
    a = ap.parse_args()
    s = night.load_settings(a.settings, all_day=True)
    if night.stand_in(s): s["night_start"] = s["night_end"]          # a recorded video in place of the camera is a trial: it is read at any time of day, whatever hours are set
    if a.test_message: print(night.test_message(s)); return 0
    rd = make_reader(s); state = {"before": None, "at": None}
    from PIL import Image

    def read_window(t0, pics):
        samples = []
        for t, p in pics:
            r = rd.read(Image.open(p)); samples.append((t, r["posture"]))
            with open(n.dir / "readings.jsonl", "a") as f: f.write(json.dumps({"time": t.strftime(night.F), **r}) + "\n")
        if state["at"] != t0: state["before"] = None            # the window before this one was not read: nothing is carried over from an earlier hour or an earlier night
        answer, state["before"] = rules.answer_from_samples(t0, samples, state["before"]); state["at"] = t0 + dt.timedelta(seconds=600)
        count = lambda *words: sum(1 for _, w in samples if w in words)
        read = count("standing", "lying_sternal", "lying_flat")
        note = f"a posture read in {read} of {len(samples)} pictures" + "".join(f"; {count(w)} {words}" for w, words in (("unsure", "too unsure to count"), ("not_found", "with no horse found"), ("no_view", "blank")) if count(w))
        if not rd.finder: note += "; no horse finder, so an empty stall cannot be told from a horse"
        return (None if answer["start_posture"] == "cannot_tell" else answer), note

    n = night.Night(s, read_window, "local posture model" + ("" if rd.finder else " (no horse finder)"), a.out or (night.trial_folder(s) if a.video else None))
    if a.check:
        print("settings read; posture model loaded" + ("; horse finder loaded" if rd.finder else "; NO horse finder: the whole picture goes to the posture model, which is much weaker"))
        night.check_camera(s)
        print("hours: " + night.hours(s))
        print("phone alerts: " + ("topic set" if s.get("ntfy_topic") else "not set; messages are only printed"))
        return 0
    if a.video:
        if not a.start: sys.exit('give --start "YYYY-MM-DD HH:MM:SS": the clock time at which the first video begins')
        sm = n.replay([Path(v) for v in a.video], dt.datetime.strptime(a.start, night.F))
        print(json.dumps({k: sm[k] for k in ("lie_downs", "flat", "not_read", "set_aside", "windows_read", "windows")}, indent=1))
        return 0
    n.run()


if __name__ == "__main__":
    sys.exit(main())
