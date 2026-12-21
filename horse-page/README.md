# The horse page

A small page with a card for each stall and one tap to a current picture of any horse. It is one HTML file, one
settings file and a small server. No account, no login, nothing sent anywhere.

## What it shows

- A card for each horse the night watch has settings for: name, stall, the newest picture, whether the night watch last read the
  horse standing or lying down, and the time of the picture.
- If the newest picture is more than 3 minutes old the card says so in red. A quiet card must never be mistaken for a
  camera that has stopped.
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
   `status/<id>.json` into this folder about every 20 seconds.
3. Run `serve.py` as the guide shows. It prints the address to open.

Until a watch has a `settings.json`, the page shows three made up example horses under the heading "Example horses".
They come from `settings.json` in this folder, which also holds the page title and after how many minutes a picture
counts as old.

Two optional lines in a watch's `settings.json` add words to that horse's card: `"stall": "Stall 2",` and
`"note": "Blanketed at night",`.

`python3 serve.py --selftest` checks, on made up files, that the right horses are listed and that no camera line
reaches the page.

## What it is not

It is not a barn management program and it keeps no history. It shows what the camera sees now and what the watch
last read. It is a research tool, not a substitute for barn checks or a veterinarian.
