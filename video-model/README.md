# Optional upgrade: a commercial video model reads the night

This is not the main path. The main path is local and free (`guides/one-stall.md`). Use this only if you accept two things: it costs money, and small pictures of your stall leave your property and go to a commercial provider.

We use it ourselves while the local model is being improved, because it read our checked nights closely, with one known kind of mistake: a blanketed horse standing still through a whole 10 minute recording is sometimes read
as lying. We have seen that eight times, one of them for only the first minutes of a recording. Once more, a standing horse with his head down in the hay was read as lying down. None of the nine led to an alert (see `results/`).

## How it works

1. Every 10 seconds the small computer in the barn keeps one small picture from the camera (768 by 432 pixels). No sound is ever recorded or sent, by the night watch or by the command for one video by hand.
2. Every 10 minutes the 60 pictures are joined into a short video with the clock time printed in the top left corner of each picture.
3. The video is uploaded to the provider with the prompt in `prompt.txt`. Each request stands alone: the model is told the start time of the recording and nothing else.
4. The answer comes back as JSON: the posture at the start and at the end, every lie down, get up and roll with its time, and every stretch of flat lying.
5. The uploaded video is deleted at the provider as soon as the answer has come back, and the delete is checked. If the delete cannot be confirmed, for the first request, a retry or the second look, the watch says so in its window and on your phone, writes the file's id to `undeleted_uploads.json` in the watch's run folder (`video-model/run/`), and tries again before every later recording, on later nights too. If the upload itself ends without an answer, the watch looks for the file at the provider by its name, through every page of the provider's list of files, and deletes it. The watch does not try again between the last recording of one night and the first of the next.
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

Between 5 and 11 US cents for each 10 minute request, and about 20 seconds to get each answer. Our three live nights of one horse cost 3.67, 4.40 and 4.43 US dollars (56, 62 and 67 requests answered; about 6.6 cents each). When this kit sent the 13 benchmark videos four times, the 52 requests cost 4.39 US dollars, about 8.4 cents each. For the hours in the example settings, 20:00 to 07:00, that is 66 requests: **plan for 4 to 6 US dollars for one horse for one night**, plus about 50 US cents for each hour the horse lies down, because the second look (below) asks about those recordings twice. Prices are the provider's and can change; the ones `ask.py` counts with are written at the top of that file with the day we read them. The cost of a request is worked out from the token counts the provider reports; if the provider charges for something those counts leave out, your bill can be higher than the kit's count.

**The spending limit.** `spend_limit_usd_per_night` in the settings (10 dollars unless you change it) is for one horse and one night.

- Before every request, the retry after a failure included, the kit adds up what the night has cost and stops if one more request could pass the limit. It counts 15 cents for the request it is about to send, because it cannot know the cost beforehand. So the night stops a little under the limit, never over it by the kit's own count.
- A request that was sent and got no answer (a timeout, a lost connection, a crash of this computer) is counted as 15 cents, because the provider may have charged for it.
- A limit that is not a plain number, or is below 0.15 or above 100, is refused when the watch starts, with the reason.
- When the limit stops the night you get one message, and the horse is not watched for the rest of that night. When it stops only the second look of a recording, you get the same message, and that recording's first reading is kept and marked as not confirmed.
- Every request is written down in a record of its own before it is sent, so a recording that is sent again after the watch was stopped and started is counted twice, as it was charged twice.

This limit is the kit's own count on your own computer. It is not a guarantee about your bill. Set a limit in the provider's account pages as well; step 1 of "Set it up" says which kind.

## The alert rules

`../shared/rules.py` holds them, with a test you can run: `python3 shared/rules.py --selftest`. The local path uses the same rules.

| Alert | When |
|---|---|
| Flat | Lying flat more than 30 minutes in a row |
| Roll | A roll straight from standing; or the third roll in one lie down; or a roll followed by staying down 10 minutes or more |
| Down, up and down again | Down, up and down again within 30 minutes |
| Down three times | The third lie down within 15 minutes, with a get up between each. It is sent in place of the "down, up and down again" message for that lie down: one message, not two |

Everything else (an ordinary lie down, an ordinary roll and up again) goes into a morning summary and wakes nobody.

Alerts are worked out when a 10 minute recording has been read, so an alert reaches you about 11 to 12 minutes after the thing it is about, and one recording later when the wait described below applies. A slow provider or connection adds to that: one recording is given up to 7 minutes for its requests, and deleting the upload comes on top.

Four safeguards are built in, the first two from mistakes we saw:

- **A get up at the very end of a recording** can fall between two requests and appear in neither answer. When one recording ends with the horse lying and the next starts with the horse standing, the rules count a get up at the join.
- **One whole recording read as the wrong posture.** Once, a horse standing asleep in a blanket, seen from behind, was read as lying for one whole 10 minute recording, with standing right before and right after. A horse cannot change posture exactly at both joins, so such a recording is set aside and shown in the morning summary to be checked. The first recording of a night has nothing before it, so when it is read as lying throughout and the next one starts standing, it is set aside on that alone; that case came up when this kit sent the benchmark videos to the provider (the 21:30 video).
- **The wait of one recording.** A recording read as lying from start to end with no event in it, with standing (or nothing) before it, sends nothing until the next recording has been read. A recording that holds a roll, a lie down or a get up is never held back and never set aside. At the end of the night there is no next recording, so an alert that rests on a held last recording alone is not sent. Without that wait, the wrong reading above could send an alert 10 minutes before the rules found out it was wrong. The price: an alert that rests on such a recording comes 10 minutes later.
- **An answer that says nothing is not a reading.** An empty or broken answer, an answer with a time that is not a clock time, and an answer that says the horse could not be seen from start to end all count as a recording that was not read. After about 40 minutes without a reading you get the "watch is down" message.

**The second look (on unless you turn it off).** A recording read as lying from start to end with no lie down in it is sent once more with a sharper question about legs, height and head. It counts only if both answers say lying; if the second answer says something else, the recording counts as not read. Only that is compared: the two answers may differ on flat spells or rolls. If the second question cannot be sent (the spending limit, or no time left before the next recording) or gets no answer, the first reading is used and its note says UNCONFIRMED. It costs one more request for every such recording, so a horse that lies for two hours adds about a dollar to the night. It has passed its self test against a stand in. What was tested against the provider, exactly: on Dec 21 2026 the sharper question alone, not the watch with both questions, was put to the provider 24 times: three times for each of the four recordings of Chico that had been read wrongly as lying before (the horse stands), and three times for each of four recordings in which the horse really lies from start to end. All 24 answers were right: standing 12 of 12, lying 12 of 12, for 1.81 US dollars. So in that test the sharper question gave the right answer for all four recordings with the blanket mistake. The answers of that test are not in this kit. The full watch with both questions has run only on the three benchmark nights: the same day it read all 59 benchmark videos: 36 second looks, of which 35 agreed with a true reading of lying and one disagreed with a wrong one. It asks again only about a recording with no event in it, so it did not catch a recording read as lying at its start with a get up that did not happen (night three, 22:30). That is one horse and one stall, so it is a first result and not a proof. To turn it off, set `"second_look": false` in the settings.

## What it does not do

- It reads one picture every 10 seconds. Something that starts and ends between two pictures is not seen.
- It does not know your horse. It applies the same limits to every horse.
- It stops when the internet connection or the provider is down. It sends one "watch is down" message when no recording has been read for about 40 minutes. That message needs the internet too: if the connection itself is down it is kept and sent, marked as delayed, when the connection is back. The check that does not depend on the barn is the morning message: none by 8 AM means go and look.
- It does not start by itself. Your key is never written to a file, so after a power cut or a restart nobody is watching until you start it again by hand.
- It does not check who is in the pictures. If a person walks into the stall during the night, that person is in the pictures that are sent.
- It does not hide the camera password from other people who use the same computer: while the watch runs, the camera address with its password can be seen in the computer's list of running programs. Run it on a computer only you log in to.
- It is an evolving monitoring tool. Like any monitoring tool, it is no substitute for regular welfare checks by people who know the horse, or for the insight and experience of a qualified veterinarian.

## Set it up

Do steps 1 to 5 of `../guides/one-stall.md` first; the camera and the settings are the same.

1. Open an account with the provider (OpenAI), add a payment method, and make an API key. Set a spending limit in the provider's own account pages as well, and read what it does: by the provider's own help page, a spend limit or alert there only sends a notice and requests go on, unless you also turn on **Enforce a hard limit**; and even then spending can pass the limit slightly. Paying in advance with automatic top up turned off is the other way to put a ceiling on it.
2. `cp video-model/settings.example.json video-model/settings.json` and fill in the same camera lines as in the guide. `timezone_words` is told to the model with the start time, for example `US Pacific time`. Leave the `provider` and `model` lines as they are unless you mean to use another model (see "Another video model" below).
3. Put your `ntfy_topic` in this settings file too (step 10 of the guide); with the line left empty, alerts are only printed in the window. The watch reads the settings when it starts, so do this before you start it in step 6.
4. Run one watch on a camera, not both. If the local watch starts by itself (step 9 of the guide), turn that off first with `.venv/bin/python shared/autostart.py off`. That also stops the picture page; if you want the page, start it by hand in a window of its own, as in step 7 of the guide.
5. In the terminal window you will run it from, type `read -s OPENAI_API_KEY; export OPENAI_API_KEY` and press Return, then paste your key and press Return again. Nothing is shown while you paste. Done this way the key is in that window only and is not kept in the terminal's history. (If you type `export OPENAI_API_KEY=` followed by the key instead, the terminal keeps that line, key included, in its history file.) The key is never written to a file by this kit and never printed. Do not put it in `settings.json`.
6. `.venv/bin/python video-model/watch.py --check` (it prints the provider, the model and the address your videos and key will go to), then `.venv/bin/python video-model/watch.py`. On a Mac, type `caffeinate -i` and a space in front of that line, so the computer does not go to sleep.

Give this settings file the same `horse_id` as the local one, or delete `zoka-local/settings.json`: with two different ids the picture page shows two cards for one horse.

To send one video by hand: `.venv/bin/python video-model/ask.py VIDEO.mp4 --start "2026-01-10 21:30:00"`. It sends the first 10 minutes of the video, prepared exactly as the night watch prepares the camera's pictures: one picture every 10 seconds, 768 by 432 pixels, the clock printed on each, no sound, and nothing else of the file. A video shorter than 10 minutes is refused. Before it sends, it prints what will be sent and where. What is sent by hand on one day counts toward one spending limit of its own, the same number as for a night; the records are in `video-model/run-by-hand/`. An upload that could not be deleted is tried again the next time you run the command.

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
| `prompt.txt` | The prompt. It is the one we run, plus one sentence about a standing horse in a blanket, added on Dec 20 2026, and one that says the end of a flat stretch is the last frame that shows it, added on Dec 21 2026 (see "How this folder was tested"). Only the start time and the time zone words are filled in. |
| `prompt_second_look.txt` | The sharper question of the second look. |
| `ask.py` | Sends one 10 minute video: checks the spending limit, writes the request down, uploads, asks, deletes the upload and checks that it is gone. The requests use only the Python standard library. |
| `watch.py` | The night: pictures, a video every 10 minutes, `ask.py`, the alert rules, the morning summary, the horse page. The window videos it keeps on your computer are deleted after 24 hours, like the pictures. |
| `settings.example.json` | Copy to `settings.json`. It names the provider and the model; the programs read both from there. |

## How this folder was tested

These programs are a clean rewrite of the ones we run, which are tied to our own computers.

**Without the provider.** `python3 video-model/ask.py --selftest` plays the provider's calls with a stand in on your own computer: the upload, the request, the delete and its check, the spending limit (for the second look too), a lost answer, an upload that cannot be deleted on any try, the provider's list of files in pages, records that are never written over, and the second look.

**Against the provider itself, four times, on Dec 19 2026.** That day's version of `watch.py` sent the 13 benchmark videos to the provider four times. All 52 requests were answered, each run cost between 1.02 and 1.14 US dollars, and every upload was deleted and confirmed gone. Every run found the four lie downs and get ups. Three of the 52 answers were wrong in the same way: the horse stands at the wall in his blanket and the answer is lying (the 21:30 video in two runs, the 00:50 video, as lying flat, in one). One more answer placed a get up 10 seconds late. No alert followed. The first run was the benchmark's kit row until Dec 21 2026; its answers are now in `../results/history/`. The answers of the other three runs are not in this kit, so the counts for them cannot be checked from the kit.

**Once more after the changes of Dec 21 2026.** That day the sending, the spending limit and the handling of answers were changed after an outside review. The changed `watch.py` then sent the 13 videos of night one to the provider once, with the second look off: all 13 were answered, and every posture and event was right, both problem videos included; the four events were found at the checked times, 7.8 flat minutes were read against 7.7 checked, no alert followed, every upload was deleted and confirmed gone, and it cost 1.09 US dollars. Its answers are in `../results/history/`.

**All three benchmark nights, as the kit is now, on Dec 21 2026.** With the second look on and one more sentence in the prompt (the end of a flat stretch is the last frame that shows it), `watch.py` sent all 59 benchmark videos: 95 requests with the 36 second looks, 7.92 US dollars, every upload deleted and confirmed gone. All 13 lie downs and get ups were found, 12 at the checked time and one 10 seconds off; 123.5 flat minutes were read against 125.3 checked; no alert followed. On nights one and two every posture and event was right; the flat minutes read were a little under the checked ones (7.3 against 7.7, and 90.7 against 91.5). On night three the kit run shows the blanket mistake twice more, in the half hour before he lies down at 22:34:00. The 22:20 video was first read as lying from start to end; the second look answered standing, so the kit did not count the video (the one video not read). The 22:30 video was read as lying from its start, with a get up at 22:33:30 that did not happen (the one event that did not happen), and then the true lie down at 22:34:00. The second look does not ask again about a video that holds an event, so nothing caught that one. No alert followed; the morning summary would show a lie down of 4 minutes that did not happen. Of the 36 second looks, 35 agreed with a true reading of lying and one disagreed with a wrong one. The answers are in `../benchmark/` and are scored there as the rows "Commercial video model, kit as released".

**Not yet tested.** A whole night from a real camera has never gone through this clean copy. The runs above read recorded videos. The changes made after the second outside review of Dec 21 2026 (the spending limit and the second look, uploads that could not be deleted, records that are never written over) have passed the self test against the stand in. One paid run followed: the 13 videos of night one, 18 requests with 5 second looks (all 5 agreed), 1.47 US dollars in the kit's count with a cost reported for every request, every upload deleted and confirmed gone, all four events found at the checked times, 7.5 flat minutes read against 7.7 checked, no alert. Its answers are in `../results/history/`. The cases the changes are for (the limit reached, an upload that cannot be deleted) did not come up in that run. Expect that something may need fixing.

**The sentence about a blanket in the prompt.** After those runs one sentence was added to `prompt.txt`: a standing
horse in a blanket, seen from above and behind, can look like a lying horse, so judge by the height of the back and
head against the stall wall and by whether legs are visible. It was tested on 10 requests and helped on one of the
two problem videos: 21:30 was read right 4 times of 4 (2 of 4 before), 00:50 was read right 3 times of 4 (3 of 4
before), and a video with real lying was still read right, 2 of 2. Ten requests are too few to be sure of the gain.
The benchmark answers were all read before the sentence was added. The answers of this trial are not in this kit.

**Readings vary from run to run.** The provider's API accepts neither a seed nor a temperature for this model (both
are refused), so the same video can get a different answer the next time. The rules are built to absorb the kind we have seen: a
recording read as lying with standing around it is set aside, and it is held back for one recording before it may send
anything. They do not absorb everything: one answer that reports a roll that did not happen, inside a recording that
also holds a real lie down, could still send an alert.
