# Results so far

DRAFT. This file covers six nights. Three nights are given as times only; their horses are called Horse A, Horse B and Horse C, and no video or picture from those nights is part of this kit. Three more nights, of a horse named Chico, are the benchmark nights, and their pictures are in `../benchmark/`.

## What worked

- **Single pictures.** On a fixed test set of 110 labelled pictures that the model never trained on, the local posture model went from 90.9 percent correct to 99.1 percent over four versions.
- **The commercial video model on whole nights.** The model is currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in. Given one picture every 10 seconds, it found every lie down and every get up in the parts of three nights that a person had checked, each within a minute and most within 10 seconds (tables below). One of those get ups was not reported as an event; it was read from the posture at the start of the next recording.
- **Few alerts.** Replayed over those three nights and one more, the alert rules in this kit would have sent nothing. All four nights were ordinary, healthy nights.
- **A picture feed instead of video.** Taking one small picture every 10 seconds from the camera is light enough to run beside the rest of the barn software.

## What falls short

- **The local model on real overnight video.** It works well on single pictures but still falls short on real overnight video (for example a horse at the back wall, or a dog read as a horse). We are still working to improve it. The first scores on a real night are in the section on the first benchmark night below.
- **Finding the horse from above.** The posture model needs the horse cut out of the picture first. The freely available general purpose finders found the horse in none of the 780 pictures of the first benchmark night. Our research site's own finder does much better but is not in this kit (see `../LICENSES.md`), and it still lost a standing horse at the wall in 42 of 60 pictures of one stretch. Without any finder, one lie down is read as several, and that sets off alerts.
- **The commercial model makes one kind of mistake we know of: a standing horse in a blanket is read as lying.** We have seen it eight times, and one mistake of another kind once (the head down in the hay, below). None of the nine led to an alert.
  - Six of the eight times a horse standing still was read as lying for a whole 10 minute recording. Once on the night of Horse B, with the horse asleep on his feet and seen from behind. Three times on Dec 19 2026, when this kit sent the 13 benchmark videos to the provider four times: of the 52 readings, the 21:30 video was read as lying in two runs and correctly in two (and correctly on the live night), and the 00:50 video was read as lying flat in one run. And twice on Chico's live night of December 19 (21:50 and 22:20); that night is benchmark night three, and the scorer shows both videos as set aside. The alert rules set such a recording aside when the recordings before and after it show the horse standing, or, for the first recording of a night, when the next one starts with the horse standing; and they hold it back for one recording before it may send anything. Since Dec 21 2026 the kit also asks a second time about every recording read as lying from start to end (the second look, on unless you turn it off). In testing that day it caught the mistake on all four of Chico's recordings named here (21:30, 00:50, 21:50 and 22:20): 12 of 12 answers said he was not lying, and 12 of 12 answers on four recordings of true lying said lying. The recording of Horse B was not part of that test.
  - The other two times were on Dec 21 2026, when the kit as it is now read benchmark night three: the 22:20 video was read as lying from start to end and the second look caught it; the 22:30 video was read as lying from its start, with a get up at 22:33:30 that did not happen, and nothing caught that one. In the same run the 21:50 video, read wrongly on the live night, was read right.
  - The mistake of another kind: once, on Chico's live night of December 18 (20:09; benchmark night two, where it counts as an event that did not happen), he stood with his head down in the hay and the model reported a lie down, with a confidence of 0.98. The two recordings after it were not read, so nothing corrected it that night. The rules have no safeguard for this one: had he then been read getting up and lying down again within 30 minutes, an alert would have gone out.
  - Separately from that kind of mistake, one of the 52 readings placed a get up 10 seconds late.
- **Events at the end of a recording.** On the night of Horse C the get up fell 3 seconds before the end of a recording and was not reported as an event. The posture at the start of the next recording showed it. The rules now count it.
- **Gaps.** On the first live night, 6 of the 62 recordings that start between 19:50 and 06:00 were not read: a short network loss, and safeguards of our own that stopped the pictures when they did not need to. Those safeguards are changed.
- **A fixed crop is not a substitute for a horse finder.** We also tried giving the posture model a fixed rectangle around the stall floor in place of a finder: on the first benchmark night it found all four lie downs and get ups but still invented events and alerts. The result changed with a 40 pixel shift of the rectangle.
- **Small numbers.** Parts of three checked nights and one live night are not enough to say how often it is wrong. No sick horse was in any of them, so nothing here shows that colic would be caught.

## The three checked nights

The checked times come from a person going through the recording frame by frame. The model times are the commercial video model's, from one picture every 10 seconds.

### Horse A (the checked part of the night runs from 22:30:30 to 23:02:29)

| Event | Checked | Video model | Difference |
|---|---|---|---|
| Lie down | 22:33:59 | 22:34:04 | 5 seconds |
| Get up | 22:59:23 | 22:59:23 | 0 seconds |

Stayed on the chest throughout, no flat lying, no roll. Both agree.

### Horse B (the whole night, 20:00 to 07:00; checked to the minute, one event to the second)

| Event | Checked | Video model | Difference |
|---|---|---|---|
| Lie down | 21:39 | 21:38:33 | within the minute |
| Get up | 21:54 | 21:54:04 | within the minute |
| Lie down | 23:53:19 | 23:53:23 | 4 seconds |
| Get up | 00:18 | 00:17:53 | within the minute |

The video model also read the recording from 02:01 to 02:11 as lying. The horse was standing. This is the first of the mistakes described above.

### Horse C (the checked part of the night runs from 00:42:27 to 01:23:27)

| Event | Checked | Video model | Difference |
|---|---|---|---|
| Lie down | 00:46:25 | 00:46:16 | 9 seconds |
| Flat | 00:59:23 to 01:01:03 | 00:59:26 to 01:00:56 | 3 and 7 seconds |
| Flat | 01:04:43 to 01:10:21 | 01:04:46 to 01:10:06 | 3 and 15 seconds |
| Flat | 01:12:34 to 01:18:39 | 01:12:36 to 01:18:36 | 2 and 3 seconds |
| Flat | 01:19:44 to 01:20:13 | 01:19:46 to 01:20:16 | 2 and 3 seconds |
| Roll | 01:20:20 | 01:20:16 | 4 seconds |
| Get up | 01:20:23 | not reported; read from the next recording as 01:20:26 | 3 seconds |

A healthy night: four flat spells, one roll from lying, then up. No alert is wanted here, and the rules send none.

## The first benchmark night (Chico, December 17 to 18)

The answers for this night began as the commercial video model's own reading. I have confirmed every change against the pictures and corrected one time by 10 seconds (the flat stretch that begins at 01:18:50).

| Event | Checked time |
|---|---|
| Lie down | 21:49:00 |
| Flat | 22:10:30 to 22:12:00 |
| Flat | 22:22:00 to 22:24:00 |
| Get up | 22:26:10 |
| Lie down | 01:03:20 |
| Flat | 01:18:50 to 01:21:30 |
| Flat | 01:34:10 to 01:35:00 |
| Get up | 01:35:30 |

I confirmed the lie downs, get ups and flat stretches of this night against the pictures; one flat stretch was corrected by 10 seconds. The answers began as the commercial video model's own reading, so the first row leans in its favor: the check would not find a short event that the model missed entirely.

No person appears in any picture of this night: I looked through all 780 and confirmed it on Dec 19 2026.

| Reading | Events found (of 4) | Events that did not happen | Flat minutes read (7.7 checked) | Alerts the rules would send (right number: 0) |
|---|---|---|---|---|
| Commercial video model, live night | 4 | 0 | 7.5 | 0 |
| Commercial video model, kit as released (the same videos sent on Dec 21 2026; one run) | 4 | 0 | 7.3 | 0 |
| Local posture model after the research site's horse finder (finder not in this kit) | 4, within 30 seconds | 0 | 16.2 | 0 |
| Local posture model as it is in this kit (no horse finder) | 2 | 8 | 8.7 | 3 |

The second row is the programs in `../video-model/`, as they are in this kit, sending the same 13 videos to the provider on Dec 21 2026, with the second look on and the prompt as it is in the kit: all 13 read, every posture and event right, both videos that had been read wrongly before included (7.3 flat minutes read against 7.7 checked); five second looks, all in agreement; 18 requests, 1.48 US dollars, every upload deleted and confirmed gone. The row rests on one run.

**History of the second row.** For part of Dec 21 2026 the row held a run of that day with the second look off and without the prompt's sentence about the end of a flat stretch: 13 of 13 read right, 4 events found, 0 that did not happen, 7.8 flat minutes, 0 alerts, 1.09 US dollars (`history/video_model_kit_run_2026-12-21_second_look_off_answers.json`). Before that, until Dec 21 2026, the row held a run of Dec 19 2026, made with the programs as they were then and the prompt as it was before the blanket sentence: 4 events found, 0 events that did not happen, 7.5 flat minutes, 0 alerts, all 13 read, 1.02 US dollars, every upload deleted and confirmed gone. Its answers are in `history/video_model_kit_run_2026-12-19_answers.json`, and `python3 benchmark/score.py chico_2026-12-17 results/history/video_model_kit_run_2026-12-19_answers.json` scores them. In that run the 21:30 video was read as lying while the horse stands. The score shows no event that did not happen only because the rules set that video aside; without that rule the reading would add a 10 minute lie down and a get up at 21:40.

That run was the first of four on Dec 19 2026. All four found the four events (one get up 10 seconds off in one run) and none would have sent an alert. Flat minutes read were 7.5, 7.5, 7.7 and 7.3. For each of the 13 videos, the number of runs that gave the same postures and events: 4 of 4 for ten videos, 3 of 4 for two (00:50, read once as lying flat; 22:20, the get up placed 10 seconds later once), and 2 of 4 for one (21:30). The four runs cost 4.39 US dollars together.

The last row changed on Dec 21 2026. The local reader now counts a picture as not read when the posture model gives its answer a confidence below 0.5; before that change the same row read 2, 10, 10.2 and 4. Its three alerts are two "down, up and down again" and one "down three times within 15 minutes", a rule added the same day (until the second outside review of Dec 21 2026 the third lie down sent both messages, and the row read 4); the rule for a horse down more than 2 hours was taken out the same day and had sent nothing on this night.

`python3 benchmark/score.py chico_2026-12-17` prints the four rows of the table from the files in the kit.

## Benchmark nights two and three (Chico, December 18 and 19)

Added on Dec 21 2026. I confirmed every lie down, get up and flat stretch against the pictures that day, and looked through all 1,740 and 1,020 pictures: no person appears in any. The answers began as the commercial video model's reading of the live night, so its rows lean in its favor in the same way as on night one. The checked times are in each night's `checked.json`.

| Night | Reading | Events found | Events that did not happen | Flat minutes read | Alerts the rules would send (right number: 0) | Videos not read | Videos set aside as misread |
|---|---|---|---|---|---|---|---|
| Two, Dec 18 (6 events, 91.5 flat minutes, 29 videos) | Commercial video model, live night | 6 of 6 | 1 | 92.2 | 0 | 0 | 0 |
| | Commercial video model, kit as released | 6 of 6 | 0 | 90.7 | 0 | 0 | 0 |
| | Local posture model as it is in this kit | 4 of 6 | 16 | 146.2 | 7 | 0 | 0 |
| Three, Dec 19 (3 events, 26.2 flat minutes, 17 videos) | Commercial video model, live night | 3 of 3 | 0 | 26.0 | 0 | 0 | 2 |
| | Commercial video model, kit as released | 3 of 3 | 1 | 25.5 | 0 | 1 | 0 |
| | Local posture model as it is in this kit | 2 of 3 | 11 | 73.7 | 5 | 2 | 0 |
| All three nights (13 events, 125.3 flat minutes, 59 videos) | Commercial video model, live nights | 13 of 13 | 1 | 125.7 | 0 | 0 | 2 |
| | Commercial video model, kit as released | 13 of 13 | 1 | 123.5 | 0 | 1 | 0 |
| | Local posture model as it is in this kit | 8 of 13 | 35 | 228.5 | 15 | 2 | 0 |

What the owner's check changed. Night two: the lie down the video model reported at 20:09:20 did not happen (the horse stands with his head down in the hay) and was taken out; one flat start and six flat ends moved by 10 or 20 seconds. Night three: three flat ends moved by 10 seconds; in the 21:50 and 22:20 videos the horse stands, and the video model read both as lying from start to end.

Those three wrong readings are in the table: the one event that did not happen on night two, and the two videos set aside on night three. The rules set a video aside when it is read as one posture from start to end while the videos around it hold the other, so the two of night three added no event and no alert. Nothing in the rules catches the mistake of night two. No alert followed on that night.

The local model's alerts. Night two: six "down, up and down again" and one "flat more than 30 minutes". Night three: three "down, up and down again" and two "down three times within 15 minutes". None was called for.

The rows "kit as released" are the programs in `../video-model/` as they are in this kit, with the second look on, sending the videos of these two nights on Dec 21 2026: 77 requests (46 videos and 31 second looks), 6.44 US dollars, every upload deleted and confirmed gone. Night two was read right throughout, and the lie down that did not happen on the live night was not reported. On night three the kit run shows the blanket mistake twice more, in the half hour before he lies down at 22:34:00. The 22:20 video was first read as lying from start to end; the second look answered standing, so the kit did not count the video (the one video not read). The 22:30 video was read as lying from its start, with a get up at 22:33:30 that did not happen (the one event that did not happen), and then the true lie down at 22:34:00. The second look does not ask again about a video that holds an event, so nothing caught that one. No alert followed; the morning summary would show a lie down of 4 minutes that did not happen.

These two nights have one run of each reading. The local model with the research site's horse finder has not been run on them.

`python3 benchmark/score.py chico_2026-12-18` and `python3 benchmark/score.py chico_2026-12-19` print these rows.

## What you can check from this kit, and what you cannot

You can check: the four rows of the benchmark table, the rows of nights two and three, the cost of each kit run of Dec 21 2026 (`cost_usd_all_requests` in each `video_model_kit_run_answers.json`) and that every upload was recorded as deleted, the same for the two earlier runs and the run after the second outside review in `history/`, and the rules and safeguards that the self tests name. The rows for all three nights together are the three nights added up by hand; `score.py` prints one night at a time.

You cannot check from this kit, because the records are not in it: the three checked nights of Horses A, B and C (times only, above); the scores on single pictures and the test sets behind them; runs two to four of the four kit runs and their cost; the test of the sharper question of the second look (24 of 24, 1.81 US dollars; its answers were not kept in the kit); the trial of the added prompt sentence; the parts of the live nights of December 18 and 19 that are outside the benchmark stretches; the replay over earlier nights; and the comparison of horse finders. Those rest on our own records. Nights two and three of the benchmark were added on Dec 21 2026 so that more of this can be checked.

## Run the self tests

Run these from the top folder of the kit. Every program that decides something has a test with known answers:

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

`rules.py`, `night.py`, `autostart.py`, `serve.py` and `score.py` need only Python. `pictures.py`, `reader.py` and the last two checks of `ask.py` need the packages and ffmpeg of step 4 of the guide, so run those as `.venv/bin/python zoka-local/reader.py --selftest` and so on. The self tests cover the rules and safeguards they name. They do not cover a real camera, a real phone, a paid request to the provider, or the two `watch.py` programs as a whole.

## Known limitations

Plain words, one line each. The research page lists the ones an owner most needs to know. This list is here, and not in the main README, so that each is said once.

- No sick horse has been in any tested night. Nothing here shows that colic would be caught.
- The guide does not yet say where to download the kit: the public repository does not exist yet.
- Tested on one Mac with recorded video. Not yet run on a Jetson or another Linux computer, by anyone outside the project, or with four stalls for a night. On Linux there are no written steps for starting by itself, and the install lines assume `apt`.
- The guide leaves finding the camera's RTSP address to the camera maker's manual.
- The video model programs have never run a whole live night from a camera. After the second outside review they read benchmark night one against the provider once; the cases the changes are for (the spending limit reached, an upload that cannot be deleted) did not come up in that run and are covered by self tests only.
- The watch does one thing at a time. A slow answer from the provider delays what comes after it, and deleting an upload is not counted in the time allowed for a recording, so an alert can come later than the 12 or 22 minutes named in `../video-model/README.md`.
- The spending limit is the kit's own count. It keeps 15 US cents free for each request before sending it, because the cost is not known beforehand. The provider's bill is the real number.
- The second look compares only whether both answers say lying from start to end. It does not compare flat spells or rolls. When the spending limit or the clock stops it, or no answer comes, the first reading is used and marked as not confirmed.
- A recording held back to be checked against the next one is not checked when it is the last of the night, or when the next one could not be read: an alert that rests on it alone is then not sent, or is sent without the check.
- A recording is set aside when it is read as one posture between recordings of the other. That is a guess that the reading is wrong, not proof.
- Up to 12 missing pictures in a recording are filled with the picture before. The local model counts a filled picture like a real one.
- The local model counts a change of posture when three pictures in a row show it inside one recording. A change that falls across the join of two recordings can be found late or missed.
- The local model does not report rolls yet, and without a horse finder it cannot reliably tell whether a horse has left the stall.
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

## Cost of the commercial model

Between 5 and 11 US cents for each 10 minute recording. Three live nights of one horse cost 3.67, 4.40 and 4.43 US dollars for 56, 62 and 67 recordings read (about 6.6 cents each). The four kit runs of the benchmark videos cost 4.39 US dollars for 52 recordings (about 8.4 cents each). For 66 recordings, 20:00 to 07:00, that is 4 to 6 US dollars for one horse for one night. With the second look on, the kit's run of the three benchmark nights on Dec 21 2026 cost 7.92 US dollars for 59 recordings and 36 second looks (95 requests, about 8.3 cents each); the horse lies in most of those recordings, so a whole night has far fewer second looks for each recording. The whole of a live night cannot be added up from this kit, which holds only parts of each night.
