# The horse page

A small page with a card for each stall and one tap to a current picture of any horse. It is one HTML file, one
settings file and a small server. No account, no login, nothing sent anywhere.

**No login means anyone on the same network can open it.** On a barn Wi-Fi shared with boarders, staff or guests,
all of them can see the pictures, the names and the notes. "Who can see it" below says how to keep it to yourself.

## What it shows

- A card for each horse the night watch has settings for: name, stall, the newest picture, whether the night watch last read the
  horse standing or lying down, and the time of the picture.
- If the newest picture is more than 3 minutes old the card says so in red and shows no posture. A quiet card must
  never be mistaken for a camera that has stopped.
- If the picture is new but nothing has been read for 25 minutes, the card says so in red and shows no posture: an
  old reading is never shown as what the horse is doing now.
- The local watch reads all day unless you set hours. If you have set hours, then outside them the card says "Not watching now". From the start it says "Not read yet" until
  the first reading; if nothing has been read 25 minutes after the watch began, it says so in red.
- If your phone loses the barn computer, or gets no answer from it within 10 seconds, a red bar across the top says since when, and everything below it is greyed
  as old, also when one horse fills the screen.
- When a recorded video stands in for the camera ("No camera yet?" near the end of the guide), the card says TEST.
- Tap a card and that horse's picture fills the screen.

## One tap

Every horse has its own address: the page address followed by `#` and the horse's id, for example
`http://192.0.2.10:8010/#horse1`. Open that address once on your phone, add it to the home screen, and from then on one
tap on that icon opens the current picture of that horse.

## Set it up

1. Fill in the night watch's own `settings.json` (`../zoka-local/settings.json`, or the one in `../video-model/`). The
   page takes the horse's name and `horse_id` from there by itself; nothing has to be matched by hand, and the camera
   address, user name and password in that file are never handed to the page.
2. Start the night watch (`zoka-local/watch.py` or `video-model/watch.py`). It writes `pictures/<id>.jpg` and
   `status/<id>.json` into this folder about every 20 seconds. The server works out from the status what each card
   says, with the barn computer's own clock, so a phone in another time zone shows the same.
3. Run `serve.py` as the guide shows. It prints the address to open.

Until a watch has a `settings.json`, the page shows three made up example horses under the heading "Example horses".
They come from `settings.json` in this folder, which also holds the page title and after how many minutes a picture
counts as old.

Two optional lines in a watch's `settings.json` add words to that horse's card: `"stall": "Stall 2",` and
`"note": "Blanketed at night",`.

`python3 serve.py --selftest` checks, on made up files, that the right horses are listed, that no camera line
reaches the page, what a card says when a picture or a reading is old, and that nothing but the page and the pictures
can be fetched.

## Who can see it

The page has no login and is not encrypted. Anyone on the same network as the barn computer can open it. To keep it
to yourself, do one of these:

- Run it only on a network that is yours alone: your own router, or a separate network for the camera and the barn
  computer. Do not run it on a shared or guest Wi-Fi.
- Start it with the address the barn computer has in a private network app such as Tailscale or WireGuard, by
  typing `--address` and that address after the `serve.py` line of the guide.
  The page then answers only there, to your own devices, and also when you are away from the barn.
- Start it with `--address 127.0.0.1`. The page then answers only on the barn computer itself.
- Do not start it. The watch and the phone messages work without the page.

The page hands out the pictures and what the cards say, and nothing else from the computer. This kit does not open
anything to the internet. Your camera is a separate matter: many cameras can send pictures to their maker's own app
or cloud service, and this kit can neither see nor stop that. Look in the camera's own settings.

## What it is not

It is not a barn management program and it keeps no history. It shows what the camera sees now and what the watch
last read. It is an evolving monitoring tool. Like any monitoring tool, it is no substitute for regular welfare checks by people who know the horse, or for the insight and experience of a qualified veterinarian.
