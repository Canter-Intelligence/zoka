# Zoka: watch your own horse at night

DRAFT, not published.

Zoka is an open research project. It is for any horse owner who wants to know what their horse did overnight: when it lay down, how long it stayed down, whether it lay flat, whether it rolled, and when it got up. That is what it is built toward; the free local model does not report rolls yet, and its record of a night is still rough (the numbers are below). It needs one camera, one small computer and free software. No picture leaves your property unless you choose the optional upgrade described below. If you turn on phone messages, the text of each message goes through the ntfy notification service.

Zoka is named for Zoe and Beka, who caught a colic episode in Roman Candle, the author's horse, in time for the vet to come out and for him to reach the veterinary school. Without them he would most likely have died. Colic is often caught only because someone happens to look. This project is built with the aim of noticing the same signs when nobody is looking; it has not yet been shown to do that, and every night it has been tested on was a healthy night. Colic started it; the larger aim is a nightly record of each horse's rest and safety that any owner can read.

## Where the project stands

The local Zoka model works well on single pictures of a horse already cut out of the stall (a research test of standing against lying) but still falls short on real overnight video (for example a horse at the back wall, or a dog read as a horse). We are still working to improve it.

In the meantime, our own monitoring uses a commercial video model, which read our checked nights closely, with one known kind of mistake: a standing horse in a blanket is sometimes read as lying. We have seen that nine times: four times on live nights, in 3 of 52 readings when an earlier version of this kit sent the 13 videos of night one four times, and twice when the kit as it is now read night three. None led to an alert. The kit now asks a second time about any recording read as lying from start to end (the second look, on unless you turn it off). What was tested: the sharper question alone, put to the provider three times for each of eight chosen recordings (four where the mistake had happened and four with real lying), gave 24 right answers of 24. The full watch with both questions has run only on the three benchmark nights, where it caught one of the two new mistakes. `results/README.md` lists each one.

Our goal remains a complete, end to end open source solution, and this project will return to it.

It is an evolving monitoring tool. Like any monitoring tool, it is no substitute for barn checks or a veterinarian.

## What is in this kit

| Folder | What it is | Status |
|---|---|---|
| `guides/one-stall.md` | Start here. One camera, one small computer, free software, a picture of your horse on your phone. Plain words, no engineering background needed. | Tested on a Mac with a recorded video in place of the camera. Not yet tested on a Jetson or by an outside reader. |
| `guides/four-stalls.md` | What changes for four stalls on one computer. | Written, not yet tested. |
| `zoka-local/` | The local software: the night watch and the posture reader. No cloud and no account with anyone. | Runs. Falls short on real nights; the numbers are in its README. |
| `zoka-local/weights/` | The posture model weights. They have their own license, see `LICENSES.md`. | Here. This kit holds no horse finder. |
| `video-model/` | The optional upgrade: the prompt, the settings and the programs for the commercial video model. | Run once against the provider on all 59 benchmark videos on Dec 21 2026, as it is in this kit: all 13 lie downs and get ups found, one get up reported that did not happen, one video not read, no alert, every upload deleted (`benchmark/README.md`). Earlier versions were run five times on the 13 videos of night one. Changed again after a second outside review that day (the spending limit, uploads that could not be deleted, files that cannot be written); those changes are covered by the self tests, and night one was then run against the provider once more (all four events found, no alert, every upload deleted). Never run for a whole live night from a camera. |
| `shared/` | What both ways of watching share: the pictures, the alert rules, the night loop, the phone messages. | Here, each with a self test. |
| `horse-page/` | A small page that shows a current picture of each horse with one tap, and a card for each stall. It takes the horses from the night watch's settings, and shows made up example horses until there are any. | Here. |
| `benchmark/` | Parts of three real nights of one horse, Chico (59 videos, 590 minutes): the video, the checked answers, a scoring program, and how the local model and the commercial model each score. | Three nights. Events and flat times confirmed by the horse's owner, who also confirmed that no person is in any picture. |
| `results/` | What worked, what falls short, and the checked times from four nights. | Here. |
| `research-page/` | The research write up. | Draft. |

## The main path and the optional upgrade

**The main path is local and free.** The small computer in your barn keeps one picture from the camera every 10 seconds. The software reads the pictures there, shows you the newest one on your phone, and writes a morning summary. No picture leaves your property. Its alerts cannot be relied on yet, and its morning summary is a rough guide only: on our three benchmark nights the local model, as it is in this kit, found 8 of the 13 lie downs and get ups, read 35 that did not happen, and would have sent 15 alerts when nothing was wrong. It never reports a roll. The picture page has no login: anyone on the same network can open it (step 7 of the guide says how to keep it private).

**The optional upgrade costs money and sends pictures out.** One small picture every 10 seconds is sent to a commercial video model (currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in), which reads each 10 minutes and answers with what the horse did. In our tests this cost between 5 and 11 US cents for each 10 minutes, which is about 4 to 6 US dollars for one horse for one night, plus about 50 US cents for each hour the horse lies down (the second look asks about those recordings twice). How it scored on the first benchmark night, and the caution that goes with that score, are in `benchmark/README.md`. You need your own account with the provider. Read `video-model/README.md` before you decide.

## What an alert means

An alert means "go and look", nothing more. The rules in this kit alert on few things: a horse flat for more than 30 minutes; rolling in a way that is not an ordinary roll (with the optional video model only, because the local model never reports a roll); down, up and down again within 30 minutes; or the third lie down within 15 minutes with a get up between each, which sends one message in place of the one before it in this list. How long a horse is down is not an alert by itself; it is in the morning summary. Alerts are worked out every 10 minutes, so one reaches you up to about 12 minutes after the thing it is about, sometimes 10 minutes later, and later still when the provider or the connection is slow. They were set on a small number of nights at one barn. They will miss things, and they will sometimes be wrong. Keep doing your barn checks, and call your veterinarian when you are worried.

## Check it yourself

Every program that decides something has a test with known answers:

```
python3 shared/rules.py --selftest
python3 shared/pictures.py --selftest
python3 shared/night.py --selftest
python3 shared/autostart.py --selftest
python3 horse-page/serve.py --selftest
python3 zoka-local/reader.py --selftest
python3 benchmark/score.py --selftest
python3 video-model/ask.py --selftest
python3 benchmark/score.py chico_2026-12-17        # and chico_2026-12-18, chico_2026-12-19
```

`rules.py`, `night.py`, `autostart.py`, `serve.py` and `score.py` need only Python. `pictures.py`, `reader.py` and the last two checks of `ask.py` need the packages and ffmpeg of step 2 of the guide, so run those as `.venv/bin/python zoka-local/reader.py --selftest` and so on. The self tests cover the rules and safeguards they name. They do not cover a real camera, a real phone, a paid request to the provider, or the two `watch.py` programs as a whole.

## Known limitations

Plain words, one line each. The research page lists the ones an owner most needs to know.

- No sick horse has been in any tested night. Nothing here shows that colic would be caught.
- The guide does not yet say where to download the kit: the public repository does not exist yet.
- Tested on one Mac with recorded video. Not yet run on a Jetson or another Linux computer, by anyone outside the project, or with four stalls for a night. On Linux there are no written steps for starting by itself, and the install lines assume `apt`.
- The guide leaves finding the camera's RTSP address to the camera maker's manual.
- The video model programs have never run a whole live night from a camera. After the second outside review they read benchmark night one against the provider once; the cases the changes are for (the spending limit reached, an upload that cannot be deleted) did not come up in that run and are covered by self tests only.
- The watch does one thing at a time. A slow answer from the provider delays what comes after it, and deleting an upload is not counted in the time allowed for a recording, so an alert can come later than the 12 or 22 minutes named above.
- The spending limit is the kit's own count. It keeps 15 US cents free for each request before sending it, because the cost is not known beforehand. The provider's bill is the real number.
- The second look compares only whether both answers say lying from start to end. It does not compare flat spells or rolls. When the spending limit or the clock stops it, or no answer comes, the first reading is used and marked as not confirmed.
- A recording held back to be checked against the next one is not checked when it is the last of the night, or when the next one could not be read: an alert that rests on it alone is then not sent, or is sent without the check.
- A recording is set aside when it is read as one posture between recordings of the other. That is a guess that the reading is wrong, not proof.
- Up to 12 missing pictures in a recording are filled with the picture before. The local model counts a filled picture like a real one.
- The local model counts a change of posture when three pictures in a row show it inside one recording. A change that falls across the join of two recordings can be found late or missed.
- The local model cannot tell an empty stall from a horse, and never reports a roll.
- The horse finder setting expects one form of ONNX file and takes the best box whatever its class. It has not been tried with any public finder.
- A lie down in the morning summary can hold one recording that was not read; the message now says so.
- Several recorded files given to `--video` are read as one unbroken stretch, also when there were gaps between them.
- The morning message is the only check that messages reach your phone.
- With four stalls, every settings file holds a camera password, and the kept nights follow the `data_folder` line, not the horse.
- Each picture is filed under the 10 second mark it falls in, so the time shown can be up to 10 seconds before the picture was taken.
- The check for a frozen camera picture was set on the pictures of one camera.
- While the watch runs, the camera password can be seen in the computer's list of running programs.
- The scores on single pictures, the labeling counts and the earlier nights rest on our own records and cannot be checked from this kit. The fixed test set of 110 pictures was also used to choose between versions, so it is not an independent test.
- Files are still marked DRAFT.

## Licenses

Our code is under Apache 2.0 (`LICENSE`). The guides and results are under CC BY 4.0. The posture weights, the training checkpoint they were made from and the program that turns one into the other are under AGPL-3.0-only, in their own folder, because of how they were trained. The benchmark videos and checked answers are under CC BY 4.0; `benchmark/score.py` is code and is under Apache 2.0. `LICENSES.md` lists every license that applies and what this kit depends on but does not include.
