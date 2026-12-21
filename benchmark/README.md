# Benchmark: real nights of one horse

One horse, Chico, in his own stall, seen from a camera high in a corner. He wears a blanket. The pictures are in
black and white because the camera works by infrared light at night. There is no sound, and no person appears in
any picture: the horse's owner looked through all 780 pictures and confirmed it on Dec 19 2026 (the `people` line in
`checked.json`).

Use it to answer one question about any way of reading a night: does it find what the horse did, at the right times,
without inventing things?

## What is here

| | |
|---|---|
| `chico_2026-12-17/windows/` | 13 short videos. Each holds 10 minutes of the night as 60 pictures, one every 10 seconds, 768 by 432 pixels, with the clock printed top left. They hold the same pictures the commercial video model was given; the files' metadata has been removed. |
| `chico_2026-12-17/checked.json` | The answers: each lie down and get up, and each stretch of flat lying. Read its `status` line: it says who confirmed them and how. |
| `chico_2026-12-17/video_model_answers.json` | What the commercial video model (currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in) answered for each video on the live night, and what each request cost. |
| `chico_2026-12-17/video_model_kit_run_answers.json` | What the same model answered when the programs in `../video-model/` sent the same 13 videos again on Dec 19 2026, with each cost and whether the upload was deleted. |
| `chico_2026-12-17/local_model_answers.json` | What the local posture model read when our research site's own horse finder cut the horse out first. That finder is not in this kit. |
| `chico_2026-12-17/local_model_no_finder_answers.json` | What `zoka-local` reads as you get it, with no horse finder. Made again on Dec 21 2026, when the reader began to count a picture read with a confidence below 0.5 as not read. |
| `score.py` | Scores any answers file against the checked answers. |

The night has two stretches, each holding one lie down from start to finish:
21:30 to 22:40 on December 17 (seven videos; down 21:49:00, up 22:26:10) and 00:50 to 01:50 on December 18 (six
videos; down 01:03:20, up 01:35:30). Four short flat spells, 7.7 minutes in all. No rolls. An ordinary, healthy
night: the right number of alerts is none. In the rest of the night that was read no other lie down was seen; it is
left out to keep the download small. "The rest that was read" is 56 of the 62 videos that start between 19:50 and
06:00 (the last of those ends at 06:10); the other 6 were not read, so a lie down inside them would not be known.

Nights two and three of the same horse (the live nights of December 18 and 19) are being prepared. They are added
when the horse's owner has checked them.

## Score it

```
python3 benchmark/score.py --selftest
python3 benchmark/score.py chico_2026-12-17
```

Results on this night:

| Reading | Events found (of 4) | Seconds off | Events that did not happen | Flat minutes read (7.7 checked) | Alerts (right number: 0) | Videos not read (of 13) |
|---|---|---|---|---|---|---|
| Commercial video model, live night | 4 | 0, 0, 0, 0 | 0 | 7.5 | 0 | 0 |
| Commercial video model, run by this kit | 4 | 0, 0, 0, 0 | 0 | 7.5 | 0 | 0 |
| Local posture model after the site's horse finder | 4 | 0, 10, 0, 30 | 0 | 16.2 | 0 | 1 |
| Local posture model, no horse finder | 2 | 0, 0 | 8 | 8.7 | 4 | 0 |

**How the answers were checked.** The checked answers began as the video model's own reading. The horse's owner then
looked at the pictures around every change, confirmed the four events, and corrected one flat stretch by 10 seconds.
A check that starts from one reader's answers leans toward that reader: it would not find a short event that the
video model missed entirely. Read the first row with that in mind.

**The second row.** The same model, the same 13 videos, sent again by this kit: 1.02 US dollars, every upload deleted.
It read the 21:30 video as lying while the horse stands at the wall in his blanket. The rules set that video aside,
which is why the row shows no event that did not happen. On the live night the same video was read correctly.

**How many runs the scores rest on.** The live night row rests on one run and each local model row on one run; the
kit row is the first of four runs of the same videos, which did not all agree (`../results/README.md` gives the count
for each video).

## Score your own

Write a file like `video_model_answers.json`: for each video its start time and an answer in the form the prompt in
`../video-model/prompt.txt` asks for (or `null` if you could not read it). Then:

```
python3 benchmark/score.py chico_2026-12-17 my_answers.json
```

An event counts as found when you report the same kind of event within 60 seconds of the checked time.

## Limits

- One horse, one stall, one camera, one night so far, and 130 minutes of that night. A method that does well here may do badly elsewhere.
- One picture every 10 seconds. The checked times are no finer than that.
- A healthy horse. Nothing here shows that colic would be caught.

## Terms

The videos and the checked answers are published by the horse's owner.
License: see `../LICENSES.md`.
