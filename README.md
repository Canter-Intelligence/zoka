# Zoka: An open camera monitoring system for horses

DRAFT, not published.

Colic is one of the leading causes of death in horses, and catching it often still comes down to luck: someone happening to glance at the right stall at the right moment and recognizing that something is off. Zoka is an open source posture model from Canter Intelligence built to change that. By watching a horse at night and whenever the owner cannot be there in person, the toolkit around it is built to learn what normal looks like for that individual animal, with the potential to flag early shifts in behavior before they become an emergency.

The project is named for Zoe and Beka, who caught a colic episode in my horse, Roman Candle, in time to get the vet out and get him to the veterinary teaching hospital at Oregon State University. Without them, he almost certainly would have died. That day made one thing clear: catching the earliest signs is everything. Zoka is designed to be a tireless extra set of eyes on the stall, never replacing barn staff or a final night check, just adding a quiet layer of protection that can catch what a passing owner, rider, or barn hand might miss.

## What Zoka is

A camera looks down into the stall, and a small computer in the barn keeps one picture every 10 seconds. From those pictures come the things an owner wants to know: when the horse lay down, how long it stayed down, whether it lay flat, whether it rolled, and when it got up. You can see a current picture of your horse on your phone with one tap, at any hour, and you get a morning summary.

We are sharing what we built and what we learned, including what did not work, as an open project. The camera, computer, model, and alert rules are separate pieces, so each can be swapped out as hardware and models improve. It is built to work with any camera that provides a standard RTSP video stream; we have not yet tried each make. You only need to buy the hardware. There is no software to purchase and no subscription, and a paid video model is strictly optional.

## Where it stands

The local Zoka model reads still frames well, but still falls short on real overnight video. On an autumn test set of 185 research pictures, each already cut down to the horse, the model in the kit told standing from lying correctly on 180. Because it judges each picture on its own, the moments in between (lying down, getting up, or rolling) are hard for it to catch, and a horse standing at the back wall or a dog in the stall can be misread. We are still working to improve it.

In the meantime, our own monitoring uses a commercial video model, which read our checked nights closely, though none of those nights held a sick horse. Our goal remains a complete, end to end open source solution that never needs to leave the barn, and this project will return to it.

The kit has been tested on one Mac with recorded video, on parts of a few nights of healthy horses at one barn. What worked, what falls short and every known limitation are in [`results/README.md`](results/README.md); the scores you can check yourself are in [`benchmark/README.md`](benchmark/README.md).

It is an evolving monitoring tool. Like any monitoring tool, it is no substitute for barn checks or a veterinarian.

## What is in the kit

| Folder | What it is |
|---|---|
| [`guides/one-stall.md`](guides/one-stall.md) | Start here. One camera, a small computer, and free software, in plain words. |
| [`guides/four-stalls.md`](guides/four-stalls.md) | What changes for four stalls on one computer. Written, not yet tested. |
| [`zoka-local/`](zoka-local/README.md) | The local software and the posture model. No cloud and no account. |
| [`video-model/`](video-model/README.md) | The optional upgrade: the prompt, settings and programs we use with a commercial video model. |
| [`shared/`](shared/) | What both ways of watching share: the pictures, the alert rules, the night loop, the phone messages. |
| [`horse-page/`](horse-page/README.md) | The one tap viewer: a small page that shows each horse with one tap. |
| [`benchmark/`](benchmark/README.md) | Parts of three real nights of one horse, Chico: 59 videos and 13 lie downs and get ups, with the checked answers, a scoring program, and the scores of both models. |
| [`results/`](results/README.md) | What nine months of building produced, including what did not work. |
| [`research-page/`](research-page/index.html) | The research write up. |

## Two ways to watch

**The local path is free, and no picture leaves your property.** The computer in your barn reads the pictures, shows you the horse and writes a morning summary. Its alerts are not yet reliable enough to depend on: on the three benchmark nights the local model, as released, found 8 of the 13 lie downs and get ups, read 35 that did not happen, and would have sent 15 alerts when nothing was wrong. It never reports a roll. If you turn on phone messages, the text of each message goes through the ntfy notification service. The viewer page has no login; the guide explains how to keep it private.

**The optional upgrade costs money and sends pictures out.** One small picture every 10 seconds goes to a commercial video model (currently OpenAI GPT-6.3 Astra; the kit is written so another video model can be swapped in), which reads each 10 minutes and answers with what the horse did. On the three benchmark nights it found all 13 lie downs and get ups. It costs about 4 to 6 US dollars per horse per night, plus about 50 US cents per hour the horse lies down, and you need your own account with the provider. Pictures are deleted from the provider after each answer. Read [`video-model/README.md`](video-model/README.md) before you decide.

With either one, an alert means "go and look", nothing more. The rules, and how long an alert takes to reach you, are in [`video-model/README.md`](video-model/README.md).

## Links

- Set it up: [`guides/one-stall.md`](guides/one-stall.md)
- Results, known limitations, and how to run the self tests: [`results/README.md`](results/README.md)
- The benchmark and how to score it: [`benchmark/README.md`](benchmark/README.md)
- Licenses: our code is under Apache 2.0, the guides, results and benchmark under CC BY 4.0, and the posture weights under AGPL-3.0-only. [`LICENSES.md`](LICENSES.md) lists every license that applies and what the kit depends on.

Chico and Roman Candle are my horses.
