# Benchmark: real nights of one horse

One horse, Chico, in his own stall, seen from a camera high in a corner. He wears a blanket. The pictures are in
black and white because the camera works by infrared light at night; the first video of night two (20:00) and part
of one of night three (20:10) are in color, taken before the stall light went out. There is no sound, and no person appears in
any picture: the horse's owner looked through all 3,540 pictures of the three nights and confirmed it (the `people` line in
each `checked.json` gives the date).

Use it to answer one question about any way of reading a night: does it find what the horse did, at the right times,
without inventing things?

## What is here

| | |
|---|---|
| `chico_2026-12-17/windows/` | 13 short videos. Each holds 10 minutes of the night as 60 pictures, one every 10 seconds, 768 by 432 pixels, with the clock printed top left. They hold the same pictures the commercial video model was given; the files' metadata has been removed. |
| `chico_2026-12-17/checked.json` | The answers: each lie down and get up, and each stretch of flat lying. Read its `status` line: it says who confirmed them and how. |
| `chico_2026-12-17/video_model_answers.json` | What the commercial video model (currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in) answered for each video on the live night, and what each request cost. |
| `chico_2026-12-17/video_model_kit_run_answers.json` | What the same model answered when the programs in `../video-model/`, as they are in this kit, sent the same 13 videos on Dec 21 2026: each answer, each cost, whether the upload was deleted, and whether a second look agreed. Two earlier runs that held this place are in `../results/history/`. |
| `chico_2026-12-17/local_model_answers.json` | What the local posture model read when our research site's own horse finder cut the horse out first. That finder is not in this kit. |
| `chico_2026-12-17/local_model_no_finder_answers.json` | What `zoka-local` reads as you get it, with no horse finder. Made again on Dec 21 2026, when the reader began to count a picture read with a confidence below 0.5 as not read. |
| `chico_2026-12-18/`, `chico_2026-12-19/` | Nights two and three, added on Dec 21 2026: `windows/` (29 and 17 videos, made the same way), `checked.json`, `video_model_answers.json` (the live night), `video_model_kit_run_answers.json` (the kit as released, sent on Dec 21 2026) and `local_model_no_finder_answers.json`. These two nights have no reading with the site's horse finder. |
| `score.py` | Scores any answers file against the checked answers. |

**Night one, December 17.** Two stretches, each holding one lie down from start to finish:
21:30 to 22:40 on December 17 (seven videos; down 21:49:00, up 22:26:10) and 00:50 to 01:50 on December 18 (six
videos; down 01:03:20, up 01:35:30). Four short flat spells, 7.7 minutes in all. No rolls. In the rest of the night
that was read no other lie down was seen; it is left out to keep the download small. "The rest that was read" is 56
(the 13 here among them, so 43 outside these stretches) of the 62 videos that start between 19:50 and 06:00 (the last of those ends at 06:10); the other 6 were not read, so
a lie down inside them would not be known.

**Night two, December 18.** Four stretches, 29 videos, three lie downs:
20:00 to 20:10 (one video, the horse stands throughout); 21:30 to 22:40 (down 21:38:20, up 22:33:00);
23:10 to 00:40 (down 23:20:20, up 00:36:10); 03:40 to 05:40 on December 19 (down 03:47:20, up 05:31:10).
Eighteen flat spells, 91.5 minutes in all. No rolls. The 20:00 video is here because the commercial video model
read a lie down in it at 20:09:20 that did not happen: the horse stands with his head down in the hay. It is kept so
that the wrong reading counts in the scores.

**Night three, December 19.** Two stretches, 17 videos:
19:50 to 20:20 (the horse is already lying at 19:50; up 20:14:30) and 21:40 to 00:00 (down 22:34:00, up 23:53:00).
Six flat spells, 26.2 minutes in all. No rolls. In the 21:50 and 22:20 videos the horse stands at the wall in his
blanket; the commercial video model read both as lying from start to end.

For nights two and three the videos are the stretches around each lie down that the commercial video model reported
on the live night. The rest of those nights is not in the kit, so a lie down that the model missed entirely outside
these stretches would not be known.

**All three nights are ordinary, healthy nights: the right number of alerts is none.**

**What "end" means for flat lying.** The end of a flat stretch is the time of the last flat picture, and that picture
counts for its 10 seconds: a stretch from 22:10:30 to 22:12:00 is 10 pictures, 100 seconds. The `notes` in each
`checked.json` name the pictures the horse's owner called marginal.

## Score it

```
python3 benchmark/score.py --selftest
python3 benchmark/score.py chico_2026-12-17
python3 benchmark/score.py chico_2026-12-18
python3 benchmark/score.py chico_2026-12-19
```

Results on night one (December 17):

| Reading | Events found (of 4) | Seconds off | Events that did not happen | Flat minutes read (7.7 checked) | Alerts (right number: 0) | Videos not read (of 13) | Videos set aside as misread |
|---|---|---|---|---|---|---|---|
| Commercial video model, live night | 4 | 0, 0, 0, 0 | 0 | 7.5 | 0 | 0 | 0 |
| Commercial video model, kit as released | 4 | 0, 0, 0, 0 | 0 | 7.3 | 0 | 0 | 0 |
| Local posture model after the site's horse finder | 4 | 0, 10, 0, 30 | 0 | 16.2 | 0 | 1 | 0 |
| Local posture model, no horse finder | 2 | 0, 0 | 8 | 8.7 | 3 | 0 | 0 |

Results on night two (December 18; 6 events, 91.5 flat minutes checked, 29 videos):

| Reading | Events found (of 6) | Seconds off | Events that did not happen | Flat minutes read (91.5 checked) | Alerts (right number: 0) | Videos not read (of 29) | Videos set aside as misread |
|---|---|---|---|---|---|---|---|
| Commercial video model, live night | 6 | 0, 0, 0, 0, 0, 0 | 1 | 92.2 | 0 | 0 | 0 |
| Commercial video model, kit as released | 6 | 0, 0, 0, 0, 0, 0 | 0 | 90.7 | 0 | 0 | 0 |
| Local posture model, no horse finder | 4 | 10, 40, 0, 0 | 16 | 146.2 | 7 | 0 | 0 |

Results on night three (December 19; 3 events, 26.2 flat minutes checked, 17 videos):

| Reading | Events found (of 3) | Seconds off | Events that did not happen | Flat minutes read (26.2 checked) | Alerts (right number: 0) | Videos not read (of 17) | Videos set aside as misread |
|---|---|---|---|---|---|---|---|
| Commercial video model, live night | 3 | 0, 0, 0 | 0 | 26.0 | 0 | 0 | 2 |
| Commercial video model, kit as released | 3 | 10, 0, 0 | 1 | 25.5 | 0 | 1 | 0 |
| Local posture model, no horse finder | 2 | 20, 10 | 11 | 73.7 | 5 | 2 | 0 |

The three nights together (13 events, 125.3 flat minutes checked, 59 videos). `score.py` scores one night at a time; these rows are the three nights added up, the flat minutes from the seconds and not from the rounded rows:

| Reading | Events found (of 13) | Events that did not happen | Flat minutes read (125.3 checked) | Alerts (right number: 0) | Videos not read (of 59) | Videos set aside as misread |
|---|---|---|---|---|---|---|
| Commercial video model, live nights | 13 | 1 | 125.7 | 0 | 0 | 2 |
| Commercial video model, kit as released | 13 | 1 | 123.5 | 0 | 1 | 0 |
| Local posture model, no horse finder | 8 | 35 | 228.5 | 15 | 2 | 0 |

**The wrong readings of the commercial video model on the live nights, all three of them in these tables.**
On night two it reported a lie down at 20:09:20 while the horse stands with his head down in the hay: the one "event
that did not happen". No alert followed, and the rules have no safeguard for this kind of mistake.
On night three it read the 21:50 and the 22:20 video as lying from start to end while the horse stands in his
blanket: the two "videos set aside as misread". The rules do not count a video read as one posture from start to end
when the videos around it hold the other posture, so these two added no event and no alert; without that rule each
would add a lie down and a get up that did not happen. On night one no video of either video model row was set aside.

"Videos set aside as misread" is counted from the reading alone (`score.py` prints it). Set aside means the rules
discarded a reading as unlikely: one posture from start to end, with no event, between videos that hold the other.
It is not proof that the reading was wrong, because a horse can change posture between the last picture of one
video and the first of the next. For the two videos of night three the checked answers settle it: the horse stands.

The local model's alerts are counted as messages. The third lie down within 15 minutes sends one message; until the
second outside review of Dec 21 2026 it sent two, and the local rows then read 4, 7 and 7 alerts, 18 in all.

**How the answers were checked.** The checked answers of every night began as the video model's own reading. The
horse's owner then looked at the pictures around every change. Night one: the four events confirmed, one flat stretch
corrected by 10 seconds. Night two: six events confirmed, one lie down taken out, one flat start and six flat ends
corrected by 10 or 20 seconds. Night three: three events confirmed, three flat ends corrected by 10 seconds.
A check that starts from one reader's answers leans toward that reader: it would not find a short event that the
video model missed entirely. Read the video model's rows with that in mind.

**The rows "kit as released".** The same model, sent the same 59 videos on Dec 21 2026 by the programs in
`../video-model/` as they are in this kit: the second look on, and the prompt as it is in the kit. 95 requests
(59 videos and 36 second looks), 7.92 US dollars (1.48, 4.25 and 2.19 for the three nights), every upload deleted.
On nights one and two every posture and event was right (the flat minutes a little under the checked ones), and the lie down that did not happen on the live night two
(20:09:20) was not reported. Of the 36 second looks, 35 agreed with a true reading of lying and one disagreed with a
wrong one.

On night three the kit run shows the blanket mistake twice more, in the half hour before he lies down at 22:34:00. The 22:20 video was first read as lying from start to end; the second look answered standing, so the kit did not count the video (the one video not read). The 22:30 video was read as lying from its start, with a get up at 22:33:30 that did not happen (the one event that did not happen), and then the true lie down at 22:34:00. The second look does not ask again about a video that holds an event, so nothing caught that one. No alert followed; the morning summary would show a lie down of 4 minutes that did not happen.

The row of night one was held before by two earlier runs, kept in `../results/history/` and scored the same way:
a run of Dec 19 2026 with the programs as they were then (4 events found, 0 that did not happen, 7.5 flat minutes,
0 alerts; it read the 21:30 video as lying and the rules set it aside), and a run of Dec 21 2026 with the second
look off and without the prompt's sentence about the end of a flat stretch (4, 0, 7.8, 0).

**How many runs the scores rest on.** Each row of each night rests on one run, and the same videos can get different answers from one run to the next. The earlier version of the programs was run four
times on the same videos, and those runs did not all agree (`../results/README.md` gives the count for each video).

## Score your own

Write a file like `video_model_answers.json`: for each video its start time and an answer in the form the prompt in
`../video-model/prompt.txt` asks for (or `null` if you could not read it). Then:

```
python3 benchmark/score.py chico_2026-12-17 my_answers.json
```

An event counts as found when you report the same kind of event within 60 seconds of the checked time.

## Limits

- One horse, one stall, one camera, three nights in one week, and 590 minutes of those nights. A method that does well here may do badly elsewhere.
- One picture every 10 seconds. The checked times are no finer than that.
- A healthy horse. Nothing here shows that colic would be caught.

## Terms

The videos and the checked answers are published by the horse's owner.
License: see `../LICENSES.md`.
