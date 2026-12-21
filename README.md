# Zoka: watch your own horse at night

DRAFT, not published.

Zoka is an open research project. It is for any horse owner who wants to know what their horse did overnight: when it lay down, how long it stayed down, whether it lay flat, whether it rolled, and when it got up. It needs one camera, one small computer and free software. No picture leaves your property unless you choose the optional upgrade described below. If you turn on phone messages, the text of each message goes through the ntfy notification service.

Zoka is named for Zoe and Beka, who caught a colic episode in Roman Candle, the author's horse, in time for the vet to come out and for him to reach the veterinary school. Without them he would most likely have died. Most colic is still caught by someone happening to look. The aim of this project is to notice the same signs when nobody is looking. Colic started it; the larger aim is a nightly record of each horse's rest and safety that any owner can read.

## Where the project stands

The local Zoka model works well on single pictures but still falls short on real overnight video (for example a horse at the back wall, or a dog read as a horse). We are still working to improve it.

In the meantime, our own monitoring uses a commercial video model, which read our checked nights closely, with one known kind of mistake: a standing horse in a blanket is sometimes read as lying. We have seen that seven times: four times on live nights, and in 3 of 52 readings when this kit sent the 13 benchmark videos four times. None led to an alert. The kit now asks a second time about any recording read as lying from start to end (the second look, on unless you turn it off); in testing that caught the mistake on all four of Chico's recordings where it had happened, 24 of 24 answers right. `results/README.md` lists each one.

Our goal remains a complete, end to end open source solution, and this project will return to it.

It is an evolving monitoring tool. Like any monitoring tool, it is no substitute for barn checks or a veterinarian.

## What is in this kit

| Folder | What it is | Status |
|---|---|---|
| `guides/one-stall.md` | Start here. One camera, one small computer, free software, a picture of your horse on your phone. Plain words, no engineering background needed. | Tested on a Mac with a recorded video in place of the camera. Not yet tested on a Jetson or by an outside reader. |
| `guides/four-stalls.md` | What changes for four stalls on one computer. | Written, not yet tested. |
| `zoka-local/` | The local software: the night watch and the posture reader. No cloud and no account with anyone. | Runs. Falls short on real nights; the numbers are in its README. |
| `zoka-local/weights/` | The posture model weights. They have their own license, see `LICENSES.md`. | Here. This kit holds no horse finder. |
| `video-model/` | The optional upgrade: the prompt, the settings and the programs for the commercial video model. | Run once against the provider on the 13 benchmark videos on Dec 21 2026, after the changes that followed an outside review: all 13 read right, the four events found, no alert (the second look was off in that run). The second look was tested apart the same day: 24 of 24 answers right. An earlier version was run four times on Dec 19 2026: all four runs found the four events, 3 of the 52 readings were wrong about the posture, 1 placed a get up 10 seconds late, no alert. Never run for a whole live night. |
| `shared/` | What both ways of watching share: the pictures, the alert rules, the night loop, the phone messages. | Here, each with a self test. |
| `horse-page/` | A small page that shows a current picture of each horse with one tap, and a card for each stall. It takes the horses from the night watch's settings, and shows made up example horses until there are any. | Here. |
| `benchmark/` | Parts of three real nights of one horse, Chico (59 videos, 590 minutes): the video, the checked answers, a scoring program, and how the local model and the commercial model each score. | Three nights. Events and flat times confirmed by the horse's owner, who also confirmed that no person is in any picture. |
| `results/` | What worked, what falls short, and the checked times from four nights. | Here. |
| `research-page/` | The research write up. | Draft. |

## The main path and the optional upgrade

**The main path is local and free.** The small computer in your barn keeps one picture from the camera every 10 seconds. The software reads the pictures there, shows you the newest one on your phone, and writes a morning summary. No picture leaves your property. Its alerts cannot be relied on yet, and its morning summary is a rough guide only: on our three benchmark nights the local model, as it is in this kit, found 8 of the 13 lie downs and get ups, read 35 that did not happen, and would have sent 18 alerts when nothing was wrong. The picture page has no login: anyone on the same network can open it (step 7 of the guide says how to keep it private).

**The optional upgrade costs money and sends pictures out.** One small picture every 10 seconds is sent to a commercial video model (currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in), which reads each 10 minutes and answers with what the horse did. In our tests this cost between 5 and 11 US cents for each 10 minutes, which is about 4 to 6 US dollars for one horse for one night, plus about 50 US cents for each hour the horse lies down (the second look asks about those recordings twice). How it scored on the first benchmark night, and the caution that goes with that score, are in `benchmark/README.md`. You need your own account with the provider. Read `video-model/README.md` before you decide.

## What an alert means

An alert means "go and look", nothing more. The rules in this kit alert on few things: a horse flat for more than 30 minutes, rolling in a way that is not an ordinary roll, down, up and down again within 30 minutes, or down three times within 15 minutes. How long a horse is down is not an alert by itself; it is in the morning summary. Alerts are worked out every 10 minutes, so one reaches you up to about 12 minutes after the thing it is about, sometimes 10 minutes later. They were set on a small number of nights at one barn. They will miss things, and they will sometimes be wrong. Keep doing your barn checks, and call your veterinarian when you are worried.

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

The first five and the last two need only Python. `zoka-local/reader.py` needs the packages of step 3 of the guide, so run it as `.venv/bin/python zoka-local/reader.py --selftest`.

## Licenses

Our code is under Apache 2.0 (`LICENSE`). The guides and results are under CC BY 4.0. The posture weights are under AGPL-3.0, in their own folder, because of how they were trained. `LICENSES.md` lists every license that applies and what this kit depends on but does not include.
