#!/usr/bin/env python3
"""pictures.py: one small picture every 10 seconds, from a camera or from a recorded video, and the 10 minute windows
both ways of reading the night work on.

Pictures are named by the clock, p_YYYYMMDD_HHMMSS.jpg, 768 by 432 pixels. No sound is ever taken: the camera's sound
track is dropped before anything is written.

Needs: ffmpeg on the PATH, and pillow.

  python3 pictures.py --selftest
"""
import datetime as dt, hashlib, re, shutil, subprocess, sys, tempfile
from pathlib import Path

SIZE = (768, 432)
STEP_S = 10
WINDOW_S = 600
MISSING_OK = 12          # pictures of one window that may be missing (each is filled with the picture before it)
NAME = re.compile(r"p_(\d{8})_(\d{6})\.jpg$")


def ffmpeg():
    f = shutil.which("ffmpeg")
    if not f: sys.exit("ffmpeg is not installed (see the guide, step 2)")
    return f


def redact(text, url=""):
    """Text from ffmpeg with the camera address, and any user name and password inside an address, taken out. Whatever is
    printed ends up in a log file, and a log file gets shared when something goes wrong."""
    text = str(text)
    if url: text = text.replace(url, "the camera address")
    return re.sub(r"([a-z][a-z0-9+.-]*://)[^\s/@]*@", r"\1...@", text, flags=re.I)


def distinct(pictures):
    """How many really different pictures a window holds. A camera that has frozen, or a stream that repeats its last
    picture, gives the same picture again and again under new clock times."""
    seen = {}
    for _, p in pictures:
        if p not in seen: seen[p] = hashlib.sha1(Path(p).read_bytes()).hexdigest()
    return len(set(seen.values()))


def camera_command(url, outdir):
    """The one long running ffmpeg that keeps a picture every 10 seconds from a camera stream. No sound (-an)."""
    src = ["-rtsp_transport", "tcp", "-i", url] if "://" in url else ["-re", "-stream_loop", "-1", "-threads", "1", "-i", url]      # a file path: a recorded video played again and again at its own speed, for trying things out
    return [ffmpeg(), "-nostdin", "-loglevel", "error", *src, "-an",
            "-vf", f"fps=1/{STEP_S},scale={SIZE[0]}:{SIZE[1]}", "-q:v", "3", "-strftime", "1", str(Path(outdir) / "p_%Y%m%d_%H%M%S.jpg")]


def one_picture(url, dst):
    """One picture from the camera, to check the address and the view. Returns "" or the reason it failed (the address is never shown)."""
    src = ["-rtsp_transport", "tcp", "-i", url] if "://" in url else ["-i", url]
    try: r = subprocess.run([ffmpeg(), "-nostdin", "-loglevel", "error", "-y", *src, "-an", "-frames:v", "1", "-vf", f"scale={SIZE[0]}:{SIZE[1]}", "-q:v", "3", "-update", "1", str(dst)], capture_output=True, text=True, timeout=40)
    except subprocess.TimeoutExpired: return "no answer from the camera within 40 seconds"
    if r.returncode or not Path(dst).exists(): return redact((r.stderr.strip().splitlines() or ["no picture came back"])[-1], url)[:200]
    return ""


def start_camera(url, outdir):
    Path(outdir).mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(camera_command(url, outdir), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def from_video(video, start, outdir):
    """A recorded video standing in for a camera: its pictures, one every 10 seconds of video time, named as if the
    video had started at `start` (a datetime). Returns the picture paths in time order."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="zoka_", dir=str(outdir)))
    try:
        r = subprocess.run([ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-i", str(video), "-an",
                            "-vf", f"fps=1/{STEP_S}:start_time=0,scale={SIZE[0]}:{SIZE[1]}", "-q:v", "3", str(tmp / "f_%05d.jpg")],
                           capture_output=True, text=True)
        frames = sorted(tmp.glob("f_*.jpg"))
        if r.returncode or not frames: raise RuntimeError("could not read the video: " + redact(r.stderr[-300:], str(video)))
        out = []
        for k, f in enumerate(frames):
            p = outdir / f"p_{start + dt.timedelta(seconds=STEP_S * k):%Y%m%d_%H%M%S}.jpg"
            f.replace(p); out.append(p)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def time_of(path):
    m = NAME.search(Path(path).name)
    return dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S") if m else None


def window_start(t):
    return t.replace(minute=t.minute - t.minute % 10, second=0, microsecond=0)


def window_pictures(folder, t0):
    """The 60 picture slots of the window that starts at t0 (:00, :10, ... :50 of each minute): [(slot time, path or
    None)]. A camera picture is not taken exactly on the slot, so each picture goes to the slot nearest its own time."""
    slots = {}
    for p in sorted(Path(folder).glob(f"p_{t0:%Y%m%d}_*.jpg")) + (sorted(Path(folder).glob(f"p_{t0 + dt.timedelta(seconds=WINDOW_S):%Y%m%d}_*.jpg")) if (t0 + dt.timedelta(seconds=WINDOW_S)).date() != t0.date() else []):
        t = time_of(p)
        if t is None or p.stat().st_size < 3000: continue
        k = int(((t - t0).total_seconds() + STEP_S / 2) // STEP_S)
        if 0 <= k < WINDOW_S // STEP_S and k not in slots: slots[k] = p
    return [(t0 + dt.timedelta(seconds=STEP_S * k), slots.get(k)) for k in range(WINDOW_S // STEP_S)]


def filled(slots):
    """Missing pictures filled with the picture before (or the first one after, at the very start). Returns
    (list of (time, path), number filled), or (None, number missing) when more than MISSING_OK are missing."""
    missing = sum(1 for _, p in slots if p is None)
    if missing > MISSING_OK or missing == len(slots): return None, missing
    out, last = [], next(p for _, p in slots if p is not None)
    for t, p in slots:
        last = p or last; out.append((t, last))
    return out, missing


def _font(size=26):
    from PIL import ImageFont
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        try: return ImageFont.truetype(f, size)
        except OSError: pass
    try: return ImageFont.load_default(size)
    except TypeError: return ImageFont.load_default()


def make_video(pictures, dst):
    """A 10 minute video from 60 pictures [(time, path)]: one frame every 10 seconds, the clock time printed top left on
    every frame, no sound track. Returns {"frames", "seconds", "bytes"} after checking the file that was written."""
    from PIL import Image, ImageDraw
    dst = Path(dst); dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="zoka_", dir=str(dst.parent))); font = _font()
    try:
        for k, (t, p) in enumerate(pictures):
            im = Image.open(p).convert("RGB").resize(SIZE); d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 300, 36], fill=(0, 0, 0)); d.text((8, 4), t.strftime("%Y-%m-%d %H:%M:%S"), fill=(255, 255, 0), font=font)
            im.save(tmp / f"f_{k + 1:05d}.jpg", quality=92)
        r = subprocess.run([ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-framerate", f"1/{STEP_S}", "-i", str(tmp / "f_%05d.jpg"), "-an",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-r", f"1/{STEP_S}",
                            "-map_metadata", "-1", "-movflags", "+faststart", str(dst)], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("could not write the video: " + r.stderr[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    info = probe(dst)
    if info["sound"]: dst.unlink(); raise RuntimeError("the video has a sound track; it was deleted and is not sent")
    return info


def probe(video):
    import json
    fp = shutil.which("ffprobe")
    if not fp: sys.exit("ffprobe is not installed (it comes with ffmpeg)")
    j = json.loads(subprocess.run([fp, "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,nb_read_frames:format=duration", "-of", "json", str(video)],
                                  capture_output=True, text=True).stdout or "{}")
    kinds = [s.get("codec_type") for s in j.get("streams", [])]
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    return {"frames": int(v.get("nb_read_frames") or 0), "seconds": float((j.get("format") or {}).get("duration") or 0), "bytes": Path(video).stat().st_size, "sound": "audio" in kinds}


def selftest():
    from PIL import Image
    ok = True
    def check(name, c):
        nonlocal ok; print(("PASS " if c else "FAIL ") + name); ok = ok and bool(c)
    td = Path(tempfile.mkdtemp()); t0 = dt.datetime(2026, 1, 10, 23, 50, 0)
    try:
        for k in range(60):
            if k in (5, 6, 30): continue                                        # three pictures missing
            t = t0 + dt.timedelta(seconds=10 * k + 3)                           # a camera never hits the slot exactly
            Image.effect_noise((768, 432), 40).convert("RGB").save(td / f"p_{t:%Y%m%d_%H%M%S}.jpg", quality=90)
        slots = window_pictures(td, t0)
        check("60 slots, 3 of them empty", len(slots) == 60 and sum(1 for _, p in slots if p is None) == 3)
        pics, n = filled(slots)
        check("the 3 missing pictures are filled with the picture before", pics is not None and n == 3 and pics[5][1] == pics[4][1] and pics[6][1] == pics[4][1])
        check("a frozen view is seen: 60 clock times, one picture", distinct([(t0, pics[0][1])] * 60) == 1 and distinct(pics) == 57)
        check("a window that crosses midnight keeps its pictures", window_start(t0 + dt.timedelta(minutes=9, seconds=59)) == t0 and slots[59][1] is not None)
        info = make_video(pics, td / "w.mp4")
        check("the video has 60 frames, 600 seconds, no sound", info["frames"] == 60 and abs(info["seconds"] - 600) < 1 and not info["sound"])
        back = from_video(td / "w.mp4", t0, td / "back")
        check("read back as a stand in camera: 60 pictures named by the clock", len(back) == 60 and time_of(back[0]) == t0 and time_of(back[-1]) == t0 + dt.timedelta(seconds=590))
        for _, p in slots[10:25]:
            if p: p.unlink()
        check("15 missing pictures: the window is not used", filled(window_pictures(td, t0))[0] is None)
        check("a camera address with a user name and password is taken out of anything printed", "made-up-word" not in redact("rtsp://someone:made-up-word@192.0.2.20:554/s: Connection refused") and "someone" not in redact("x rtsp://someone:made-up-word@192.0.2.20/s", "rtsp://someone:made-up-word@192.0.2.20/s"))
        cmd = camera_command("rtsp://camera.example/stream", td)
        check("the camera command drops the sound and takes one picture every 10 seconds", "-an" in cmd and "fps=1/10,scale=768:432" in cmd)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print("SELFTEST " + ("PASS" if ok else "FAIL")); return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else print(__doc__) or 0)
