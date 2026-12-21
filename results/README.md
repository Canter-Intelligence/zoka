# Results so far

DRAFT. Three nights are given as times only; their horses are called Horse A, Horse B and Horse C, and no video or picture from those nights is part of this kit. The fourth night, of a horse named Chico, is the benchmark night, and its pictures are in `../benchmark/`.

## What worked

- **Single pictures.** On a fixed test set of 110 labelled pictures that the model never trained on, the local posture model went from 90.9 percent correct to 99.1 percent over four versions.
- **The commercial video model on whole nights.** The model is currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in. Given one picture every 10 seconds, it found every lie down and every get up in the parts of three nights that a person had checked, each within a minute and most within 10 seconds (tables below).
- **Few alerts.** Replayed over those three nights and one more, the alert rules in this kit would have sent nothing. All four nights were ordinary, healthy nights.
- **A picture feed instead of video.** Taking one small picture every 10 seconds from the camera is light enough to run beside the rest of the barn software.

## What falls short

- **The local model on real overnight video.** It works well on single pictures but still falls short on real overnight video (for example a horse at the back wall, or a dog read as a horse). We are still working to improve it. The first scores on a real night are in the section on the benchmark night below.
- **Finding the horse from above.** The posture model needs the horse cut out of the picture first. The freely available general purpose finders found the horse in none of the 780 pictures of the benchmark night. Our research site's own finder does much better but is not in this kit (see `../LICENSES.md`), and it still lost a standing horse at the wall in 42 of 60 pictures of one stretch. Without any finder, one lie down is read as several, and that sets off alerts.
- **The commercial model makes one kind of mistake we know of: a blanketed horse standing still is read as lying for a whole 10 minute recording.** We have seen it four times. On the night of Horse B, once, with the horse asleep on his feet and seen from behind. And on Dec 19 2026, when this kit sent the 13 benchmark videos to the provider four times, in 3 of the 52 readings: the 21:30 video was read as lying in two runs and correctly in two (and correctly on the live night), and the 00:50 video was read as lying flat in one run. In all of them Chico stands at the wall in his blanket. None led to an alert. The alert rules set such a recording aside when the recordings before and after it show the horse standing, or, for the first recording of a night, when the next one starts with the horse standing.
- **Events at the end of a recording.** On the night of Horse C the get up fell 3 seconds before the end of a recording and was not reported as an event. The posture at the start of the next recording showed it. The rules now count it.
- **Gaps.** On the first live night, 6 of 62 recordings were not read: a short network loss, and safeguards of our own that stopped the pictures when they did not need to. Those safeguards are changed.
- **A fixed crop is not a substitute for a horse finder.** We also tried giving the posture model a fixed rectangle around the stall floor in place of a finder: on the benchmark night it found all four lie downs and get ups but still invented events and alerts. The result changed with a 40 pixel shift of the rectangle.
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

## The benchmark night (Chico, December 17 to 18)

The answers for this night began as the commercial video model's own reading. The horse's owner has confirmed every change against the pictures and corrected one time by 10 seconds (the flat stretch that begins at 01:18:50).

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

The lie downs, get ups and flat stretches of this night were confirmed by the horse's owner against the pictures; one flat stretch was corrected by 10 seconds. The answers began as the commercial video model's own reading, so the first row leans in its favor: the check would not find a short event that the model missed entirely.

No person appears in any benchmark picture: the horse's owner looked through all 780 and confirmed it on Dec 19 2026.

| Reading | Events found (of 4) | Events that did not happen | Flat minutes read (7.7 checked) | Alerts the rules would send (right number: 0) |
|---|---|---|---|---|
| Commercial video model, live night | 4 | 0 | 7.5 | 0 |
| Commercial video model, run by this kit (the same videos sent again on Dec 19 2026; the first of four runs) | 4 | 0 | 7.5 | 0 |
| Local posture model after the research site's horse finder (finder not in this kit) | 4, within 30 seconds | 0 | 16.2 | 0 |
| Local posture model as it is in this kit (no horse finder) | 2 | 10 | 10.2 | 4 |

The second row is the programs in `../video-model/` sending the same 13 videos to the provider: all 13 read, 1.02 US dollars, every upload deleted and confirmed gone. In that run the 21:30 video was read as lying while the horse stands. The score shows no event that did not happen only because the rules set that video aside; without that rule the reading would add a 10 minute lie down and a get up at 21:40.

The row is one run of four. All four found the four events (one get up 10 seconds off in one run) and none would have sent an alert. Flat minutes read were 7.5, 7.5, 7.7 and 7.3. For each of the 13 videos, the number of runs that gave the same postures and events: 4 of 4 for ten videos, 3 of 4 for two (00:50, read once as lying flat; 22:20, the get up placed 10 seconds later once), and 2 of 4 for one (21:30). The four runs cost 4.39 US dollars together.

`python3 benchmark/score.py chico_2026-12-17` prints these numbers from the files in the kit.

## Cost of the commercial model

About 5 to 8 US cents for each 10 minute recording. The first live night for one horse cost 3.67 US dollars for 56 recordings.
