# zoka-local: the night watch on your own computer

Everything here runs on a computer in your barn or house. No account with anyone, and no picture leaves your
property. If you set up phone alerts, the short text of an alert goes through a notification service; nothing else.

**Read this first.** The local model still falls short on real overnight video and is being improved. This folder is
the honest state of it, not a finished product. The numbers are below.

## What is here

| File | What it does |
|---|---|
| `watch.py` | The night watch. Keeps one picture every 10 seconds, reads each 10 minutes, sends alerts, writes a morning summary, feeds the horse page. |
| `reader.py` | Reads one picture: finds the horse if a horse finder is set, cuts it out, asks the posture model. |
| `weights/zoka_posture.onnx` | The posture model. It has its own license, AGPL-3.0; see `weights/README.md`. |
| `settings.example.json` | Copy to `settings.json` and fill in. |
| `requirements.txt` | The three Python packages needed: ONNX Runtime, NumPy and Pillow. |
| `../shared/` | The parts both ways of watching share: pictures, alert rules, the night loop, phone messages. |

## Try it in five minutes, without a camera

From the top folder of the kit (after the two install steps in `../guides/one-stall.md`):

```
cp zoka-local/settings.example.json zoka-local/settings.json
.venv/bin/python zoka-local/watch.py --check
.venv/bin/python zoka-local/watch.py --video benchmark/chico_2026-12-17/windows/chico_2026-12-17_2*.mp4 --start "2026-12-17 21:30:00"
```

The last line reads 70 minutes of a real night of one horse, Chico, as if it came from a camera, and prints the
messages it would have sent and the morning summary. It takes a few seconds. Its pictures and answers go to
`zoka-local/run-trial/`, which you can delete.

To run the live watch and the picture page without a camera, put the path of a video file on the `camera_address`
line of `settings.json`; the guide's step 4 has the details.

## How well it works today

One night of one horse is in `../benchmark/`. The horse's owner confirmed every change against the pictures. On that night:

| | Lie downs and get ups found (of 4) | Events that did not happen | Flat lying (7.7 minutes checked) | Alerts sent (right number: 0) |
|---|---|---|---|---|
| The commercial video model (`../video-model/`) | 4 | 0 | 7.5 minutes | 0 |
| This folder as you get it: the posture model reads the whole picture | 2 | 10 | 10.2 minutes | 4 |
| The posture model after our research site's own horse finder | 4 | 0 | 16.2 minutes | 0 |

Read the middle row carefully: **as you get it, this folder would have woken you four times on an ordinary night.**
The posture model was trained on pictures of a horse already cut out of the stall. Given the whole stall it reads a
lying horse as lying only part of the time, so one lie down turns into several.

The last row shows what the same posture model does when a horse finder cuts the horse out first. That finder is the
one our research site runs. It is not in this kit, because it was trained on a public dataset whose terms we have not
finished checking. Even with it, the flat lying time is read at about twice what it was, and one 10 minute stretch
with the horse standing at the wall went unread because the finder lost the horse in 42 of 60 pictures. We also tried
the freely available general purpose finders: from this camera height they found the horse in none of 780 pictures.

So, today: use this folder to try the idea, to get the picture page and the morning summary, and to help improve it.
Do not rely on its alerts. An openly licensed horse finder for the view from above is the next piece of work.

## If you have a horse finder

`settings.json` has a line `"horse_finder_model"`. Give it the path of an ONNX detection model whose output rows are
`x1, y1, x2, y2, score, class` for a 640 by 640 picture (the form the common YOLO exports with built in box filtering
give). `reader.py` then cuts the horse out before the posture model sees it.

## What it never does

- It never records or keeps sound.
- It never reports a roll. It reads single pictures 10 seconds apart; a roll is a movement.
- It does not know your horse. The same limits apply to every horse.
- It keeps the pictures of the last 24 hours and then deletes them.

It is a research tool, not a substitute for barn checks or a veterinarian.
