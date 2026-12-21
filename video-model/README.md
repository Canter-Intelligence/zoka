# Optional upgrade: a commercial video model reads the night

This is not the main path. The main path is local and free (`guides/one-stall.md`). Use this only if you accept two things: it costs money, and small pictures of your stall leave your property and go to a commercial provider.

We use it ourselves while the local model is being improved, because it read our checked nights closely, with one known kind of mistake: a blanketed horse standing still through a whole 10 minute recording is sometimes read
as lying. No such reading led to an alert (see `results/`).

## How it works

1. Every 10 seconds the small computer in the barn keeps one small picture from the camera (768 by 432 pixels). No sound is ever recorded or sent.
2. Every 10 minutes the 60 pictures are joined into a short video with the clock time printed in the top left corner of each picture.
3. The video is uploaded to the provider with the prompt in `prompt.txt`. Each request stands alone: the model is told the start time of the recording and nothing else.
4. The answer comes back as JSON: the posture at the start and at the end, every lie down, get up and roll with its time, and every stretch of flat lying.
5. The uploaded video is deleted at the provider as soon as the answer is saved, and the delete is checked.
6. `../shared/rules.py` reads the answers of the night so far and decides whether anything is worth an alert on your phone.

## The settings that passed our tests

| Setting | Value |
|---|---|
| Provider and model | OpenAI GPT-6.3 Astra. In the settings: `"provider": "openai"`, `"model": "gpt-6.3-astra"` |
| How the video is given | Uploaded as a file, read by the provider's video reading tool on its servers |
| Length of one request | 10 minutes of stall time |
| Pictures | 60 for each request, one every 10 seconds |
| Picture size | 768 by 432 pixels |
| Clock | Printed on every picture, top left, date and time to the second |
| Sound | None. The video has no sound track. |
| Memory between requests | None. Every request is fresh. |
| Prompt | `prompt.txt`, unchanged for every request |

## What it cost us

About 5 to 8 US cents for each 10 minute request, and about 20 seconds to get each answer. One horse, one night from 19:50 to 06:00, came to 3.67 US dollars for 56 requests. Prices are the provider's and can change; the ones `ask.py` counts with are written at the top of that file with the month we read them. `spend_limit_usd_per_night` in the settings stops the night when it is reached (10 dollars unless you change it) and tells you once.

## The alert rules

`../shared/rules.py` holds them, with a test you can run: `python3 shared/rules.py --selftest`. The local path uses the same rules.

| Alert | When |
|---|---|
| Down | Down more than 2 hours in a row |
| Flat | Lying flat more than 30 minutes in a row |
| Roll | A roll straight from standing; or the third roll in one lie down; or a roll followed by staying down 10 minutes or more |
| Down and up twice | Down, up and down again within 30 minutes |

Everything else (an ordinary lie down, an ordinary roll and up again) goes into a morning summary and wakes nobody.

Two safeguards are built in, both from mistakes we saw:

- **A get up at the very end of a recording** can fall between two requests and appear in neither answer. When one recording ends with the horse lying and the next starts with the horse standing, the rules count a get up at the join.
- **One whole recording read as the wrong posture.** Once, a horse standing asleep in a blanket, seen from behind, was read as lying for one whole 10 minute recording, with standing right before and right after. A horse cannot change posture exactly at both joins, so such a recording is set aside and shown in the morning summary to be checked. It cannot cause an alert. The first recording of a night has nothing before it, so when it is read as lying throughout and the next one starts standing, it is set aside on that alone; that case came up when this kit sent the benchmark videos to the provider (the 21:30 video).

## What it does not do

- It reads one picture every 10 seconds. Something that starts and ends between two pictures is not seen.
- It does not know your horse. It applies the same limits to every horse.
- It stops when the internet connection or the provider is down. Ours sends one "down" message when no recording has been read for about half an hour.
- It is a research tool, not a substitute for barn checks or a veterinarian.

## Set it up

Do steps 1 to 6 of `../guides/one-stall.md` first; the camera and the settings are the same.

1. Open an account with the provider (OpenAI), add a payment method, and make an API key. Set a monthly spending limit in the provider's own account pages as well.
2. `cp video-model/settings.example.json video-model/settings.json` and fill in the same camera lines as in the guide. `timezone_words` is told to the model with the start time, for example `US Pacific time`. Leave the `provider` and `model` lines as they are unless you mean to use another model (see "Another video model" below).
3. In the terminal window you will run it from, type `export OPENAI_API_KEY=` followed by your key. The key stays in that window. It is never written to a file by this kit and never printed. Do not put it in `settings.json`.
4. `.venv/bin/python video-model/watch.py --check` (it prints the provider and the model it will use), then `.venv/bin/python video-model/watch.py`.

To send one video by hand: `.venv/bin/python video-model/ask.py VIDEO.mp4 --start "2026-01-10 21:30:00"`.

## Another video model

The provider and the model are two lines in `settings.json`, and the programs read them from there.

- **Another model of the same provider:** change `"model"`. Add its prices to `PRICES` at the top of `ask.py`; without
  them the cost of each request is counted as unknown (15 US cents toward the spending limit).
- **Another provider:** add it to `PROVIDERS` at the top of `ask.py` with the address of its API and the name of the
  environment variable for its key. If it does not take the same three calls (upload a file, ask with the video
  reading tool, delete the file), the function `ask()` is the one place to rewrite. The prompt, the rules and
  `watch.py` do not change.

Only OpenAI GPT-6.3 Astra has been tested. Everything on this page about cost, mistakes and settings is about that
model; another model has to be scored on the benchmark before its alerts mean anything.

## The files

| File | What it does |
|---|---|
| `prompt.txt` | The prompt. It is the one we run, plus one sentence about a standing horse in a blanket, added on Dec 20 2026 (see "How this folder was tested"). Only the start time and the time zone words are filled in. |
| `ask.py` | Uploads one 10 minute video, asks, saves the answer and the cost, deletes the upload and checks that it is gone. Python standard library only. |
| `watch.py` | The night: pictures, a video every 10 minutes, `ask.py`, the alert rules, the spending limit, the morning summary, the horse page. |
| `settings.example.json` | Copy to `settings.json`. It names the provider and the model; the programs read both from there. |

## How this folder was tested

These programs are a clean rewrite of the ones we run, which are tied to our own computers. They have been tested
without the provider: `python3 video-model/ask.py --selftest` plays the provider's three calls with a stand in on your
own computer, and the whole night program was run on the benchmark videos against a stand in that gave back the
stored answers. That run gave the same lie downs, get ups and flat stretches as the stored answers, and the same
cost, and deleted every upload.

**They have been run against the provider itself four times.** On Dec 19 2026 this folder's `watch.py` sent the 13
benchmark videos to the provider four times. All 52 requests were answered, each run cost between 1.02 and 1.14 US
dollars, and every upload was deleted and confirmed gone. Every run found the four lie downs and get ups. Three of
the 52 answers were wrong, all in the same way: the horse stands at the wall in his blanket and the answer is lying
(the 21:30 video in two runs, the 00:50 video, as lying flat, in one). No alert followed. The first run is in
`../benchmark/` and is scored there as its own row.

**The sentence about a blanket in the prompt.** After those runs one sentence was added to `prompt.txt`: a standing
horse in a blanket, seen from above and behind, can look like a lying horse, so judge by the height of the back and
head against the stall wall and by whether legs are visible. It was tested on 10 requests and helped on one of the
two problem videos: 21:30 was read right 4 times of 4 (2 of 4 before), 00:50 was read right 3 times of 4 (3 of 4
before), and a video with real lying was still read right, 2 of 2. Ten requests are too few to be sure of the gain.
The benchmark answers were all read before the sentence was added.

**Readings vary from run to run.** The provider's API accepts neither a seed nor a temperature for this model (both
are refused), so the same video can get a different answer the next time. The rules are built to absorb the kind we have seen: a
recording read as lying with standing around it is set aside and cannot send an alert. They do not absorb everything:
one answer that reports a roll that did not happen could still send an alert.

Those runs replayed recorded videos. A whole night from a real camera has not yet gone through this clean copy, so
expect that something small may need fixing.
