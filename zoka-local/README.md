# zoka-local: the night watch on your own computer

Everything here runs on a computer in your barn or house. No account with anyone, and no picture or video leaves your
property. If you set up phone alerts, the short text of an alert goes through a notification service; nothing else.

**Read this first.** The local model still falls short on real overnight video and is being improved. This folder is
the honest state of it, not a finished product. The numbers are below.

## What is here

| File | What it does |
|---|---|
| `watch.py` | The night watch. Keeps one picture every 10 seconds, reads each 10 minutes, sends alerts, writes a morning summary, feeds the horse page. |
| `reader.py` | Reads one picture: finds the horse if a horse finder is set, cuts it out, asks the posture model. A picture counts as not read when it is blank, when the finder sees no horse, or when the posture model gives its answer a confidence below 0.5. |
| `weights/zoka_posture.onnx` | The posture model. It has its own license, AGPL-3.0; see `weights/README.md`. The training checkpoint it was made from is beside it; you do not need it to run the watch. |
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
line of `settings.json`; the section "No camera yet?" near the end of the guide has the details. Such a trial is
read at any time of day, whatever hours are set.

The watch reads all day, every day, unless you set hours. That is what the same time on the `night_start` and
`night_end` lines of `settings.json` means (the example file has `07:00` on both): a new day begins at that time, and
the summary of the last 24 hours is written then. If the horse leaves the stall during the day, set the hours to when
it is in; the guide's step 5 says how. `.venv/bin/python zoka-local/watch.py --test-message` sends one test message
to your phone.

## How well it works today

Three nights of one horse are in `../benchmark/`. I confirmed every change against the pictures. On the first night:

| | Lie downs and get ups found (of 4) | Events that did not happen | Flat lying (7.7 minutes checked) | Alerts sent (right number: 0) |
|---|---|---|---|---|
| The commercial video model (`../video-model/`) | 4 | 0 | 7.5 minutes | 0 |
| This folder as you get it: the posture model reads the whole picture | 2 | 8 | 8.7 minutes | 3 |
| The posture model after our research site's own horse finder | 4 | 0 | 16.2 minutes | 0 |

Read the middle row carefully: **as you get it, this folder would have sent three alerts on an ordinary night.**
The other two nights went no better. Night two: 4 of 6 events found, 16 that did not happen, 7 alerts. Night three: 2 of 3 found, 11 that did not happen, 5 alerts, and 2 of 17 windows not read. Across the three nights: 8 of 13 events found, and 15 alerts when none was called for (`../benchmark/README.md` has the tables).
The posture model was trained on pictures of a horse already cut out of the stall. Given the whole stall it reads a
lying horse as lying only part of the time, so one lie down turns into several. On this night it also missed the
start and the end of the first lie down altogether, so its morning summary was wrong about when the horse lay down
and got up.

**It cannot reliably tell whether a horse has left the stall.** Without a horse finder nothing checks that a horse is in the
picture: the posture model answers standing, on the chest or flat for whatever it is shown. Two things are caught. A
picture the model is unsure of (confidence below 0.5) counts as not read, and so does a blank picture from a covered
or dark lens; when most pictures of a 10 minute window are like that, the window counts as not read. A camera that
has frozen on one picture is caught too, also when only the camera's own clock in the picture still changes. A clear view of an empty stall is not caught. The limit of 0.5 is a setting
(`"posture_min_confidence"`): on the first benchmark night a higher limit sent fewer false alerts and read fewer windows
(0.6: fewer false alerts, and one window of 13 not read; 0.7: no alert, four not read, and only one of the four events found).

The last row shows what the same posture model does when a horse finder cuts the horse out first. That finder is the
one our research site runs. It is not in this kit, because it was trained on a public dataset whose terms we have not
finished checking. Even with it, the flat lying time is read at about twice what it was, and one 10 minute stretch
with the horse standing at the wall went unread because the finder lost the horse in 42 of 60 pictures. We also tried
the freely available general purpose finders: from this camera height they found the horse in none of 780 pictures.

So, today: use this folder to try the idea, to get the picture page, and to help improve it. Read its morning summary
as a rough guide, not as a record of the night. Do not rely on its alerts. An openly licensed horse finder for the view from above is the next piece of work.

## If you have a horse finder

`settings.json` has a line `"horse_finder_model"`. Give it the path of an ONNX detection model whose output rows are
`x1, y1, x2, y2, score, class` for a 640 by 640 picture (the form the common YOLO exports with built in box filtering
give). `reader.py` then cuts the horse out before the posture model sees it. It takes the box with the best score
whatever its class, so the finder must be one that finds horses only. We have not tried this with any public finder.

## What it never does

- It never records or keeps sound.
- It does not report rolls yet. It reads single pictures 10 seconds apart; a roll is a movement.
- It does not know your horse. The same limits apply to every horse.
- It keeps the pictures of the last 24 hours and then deletes them. The newest picture on the horse page and the
  folders of trials (`run-trial/`, `run-recorded-video/`) stay until you delete them.
- It does not hide the camera password from other people who use the same computer: while the watch runs, the camera
  address with its password can be seen in the computer's list of running programs.

It is an evolving monitoring tool. Like any monitoring tool, it is no substitute for regular welfare checks by people who know the horse, or for the insight and experience of a qualified veterinarian.
