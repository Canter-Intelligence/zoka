# Zoka setup guide: one stall

This guide is written for horse owners as well as engineers, so either can follow it. It takes you from nothing to a small computer in your barn (such as an NVIDIA Jetson Orin Nano or a Beelink mini PC) that keeps a picture of your horse every 10 seconds, shows you a current picture on your phone or tablet with one tap, and writes a summary of the hours you choose to watch.

**What you are getting.** Zoka is an evolving monitoring tool. Like any monitoring tool, it is no substitute for regular welfare checks by people who know the horse, or for the insight and experience of a qualified veterinarian. The local model is still early: use its alerts as a prompt to look, not something to depend on, and read its summary as a rough guide. It does not report rolls yet. The optional upgrade in step 10 has been more accurate in our tests, but it costs money and sends pictures off your property.

**What has been tested.** These steps were run on a Mac, with a recorded video standing in for the camera. They have
not yet been run on a Jetson or another Linux computer, or by someone outside the project. Lines that are not yet
tested say so.

## Before you buy anything: power and connectivity

Settle this first. It took me longer than the software did.

The barn needs internet for messages to reach your phone and for the optional upgrade. Many barns have none. Options
include satellite internet such as Starlink, a cellular router, or an existing broadband line. Without internet, the
watch and the picture page still work on the barn's own Wi-Fi, but nothing reaches your phone away from the barn.

A camera needs power and a network connection at the stall. There are three ways to get them there:

- **An outlet near the stall.** A Wi-Fi camera plugs into it and reaches the barn computer over Wi-Fi.
- **A network cable run to the stall.** A PoE camera ("power over Ethernet") takes both power and network from that
  one cable. The other end of the cable must then be plugged into a network switch that supplies PoE, or into a small
  PoE injector; an ordinary router socket gives the camera no power.
- **A wireless link from the barn computer to the stall.** The barn computer, or a small wireless access point
  beside it, sits close enough to give the camera its own Wi-Fi. The camera still needs power where it hangs.

Many barns have no outlet near the stalls. Adding outlets or running cable in a barn usually needs an electrical
permit, and often a licensed electrician. The rules differ from place to place, so check with your state and county
before you start. I worked through the rules of Oregon and of Clackamas County.

Look at your own stall before you choose a camera: where is the nearest outlet, and can the horse reach anything
between it and the camera? Think of the next stall too: the horse there must not reach the cable either.

A barn is dusty, damp and full of bedding and hay, and a barn fire is the worst thing that can happen in one. Do not
run the camera for months from an extension cord or a power strip lying in the aisle: an extension cord is for a
trial, not for a permanent setup. Keep power adapters and spare loops of cable off the floor, away from bedding, hay
and cobwebs, and out of reach of horses. If you are not sure, ask an electrician.

Keep the computer in a closed enclosure made for dusty, damp places (one with an IP rating, such as IP65), with some
space around the computer inside. In winter that is all it needs. In summer, check that it does not run hot; a
fanned or vented enclosure helps in a warm barn. A large electrical junction box with a clear door works well: it
keeps out dust and damp, lets you see the lights without opening it, and, unlike a metal box, does not block Wi-Fi.
In a sealed case, add a small fan and a thermometer so you can see it does not run hot.

## 1. What you need

| | |
|---|---|
| A camera | Any network camera that sees in the dark (infrared) and offers a standard "RTSP" video stream. Most wired models from TP-Link Tapo, Reolink, Amcrest, Hikvision and Dahua do. These do not: cloud-only cameras such as Ring and Blink; Tapo battery models; Reolink battery models, which need the maker's hub; and Amcrest Smart Home ("ASH") models. Makers change their models, so check the manual of the exact model for the word RTSP before you buy. We have run this kit's software with a recorded video only, not yet with each of these makes. |
| A place to mount it | High up, at least 8 feet, looking down, so the whole floor is in view: directly overhead for a dome camera, or in a high corner or high in the middle of a side wall for a bullet camera. The horse must not be able to reach it or its cable. Step 5 has mounting tips. |
| A small computer that stays on | Small is best, since it has to fit in a dry box in the barn. Examples: an NVIDIA Jetson Orin Nano, a mini PC such as a Beelink, or a Mac mini. A Raspberry Pi 5 may be enough for one stall, but we have not tried it. A laptop or desktop works too, but is harder to fit and protect. It sits on the same network as the camera. |
| A phone or tablet | For the picture page. A phone for alerts, if you want them. |

Use a computer you already have if you can. Nothing here needs a graphics card.

## 2. Get the kit and install the free software (once)

**Get the kit.** Open [https://github.com/Canter-Intelligence/zoka](https://github.com/Canter-Intelligence/zoka). On that page press
the green **Code** button, choose **Download ZIP**, and unzip the file. You get a folder called `zoka-main`. Move that folder into your home folder (the one with your name). Do not keep it in Desktop, Documents or
Downloads: step 8 does not work from there.

**Open a terminal in that folder.** On a Mac, open the Terminal app. Type `cd` and a space, drag the kit's folder
from the Finder into the Terminal window, and press Return. Every line in this guide is typed in a terminal that was
opened this way.

**Install.** On a Mac, if you do not have Homebrew, install it from https://brew.sh first. Then:

```
brew install python@3.13 ffmpeg
python3.13 -m venv .venv
.venv/bin/python -m pip install -r zoka-local/requirements.txt
```

The kit asks for Python 3.13 by name on purpose. The newest Python is too new for one of the packages, and the
plain `python3` of your computer may be that newest one.

On Linux (not yet tested by us), the same three lines are:

```
sudo apt install python3 python3-venv ffmpeg
python3 -m venv .venv
.venv/bin/python -m pip install -r zoka-local/requirements.txt
```

There, `python3 --version` must answer 3.10, 3.11, 3.12, 3.13 or 3.14.

## 3. Try it on a recorded night

```
cp zoka-local/settings.example.json zoka-local/settings.json
.venv/bin/python zoka-local/watch.py --check
.venv/bin/python zoka-local/watch.py --video benchmark/chico_2026-12-17/windows/chico_2026-12-17_2*.mp4 --start "2026-12-17 21:30:00"
```

The last line reads 70 minutes of a real night of our test horse as if it came from your camera. You should see
lines that begin with `MESSAGE (not sent, replay)` and then a summary that ends with `"windows_read": 7` and
`"windows": 7`. The horse in that video lay down once, from 21:49 to 22:26. The local model will report several
short lie downs instead of one. That is the shortfall described above, and now you have seen it yourself.

If this step works, the software is installed correctly.

The trial keeps its pictures and answers in a folder of its own, `zoka-local/run-trial/`. You can delete that folder
whenever you like. The real watch uses a different folder, `zoka-local/run/`, which does not exist until the real
watch starts.

## 4. Try the whole kit without a camera (optional)

You can run all of it, the watch, the picture page and the messages, before you buy or mount a camera. A video file
takes the camera's place.

Do steps 6 and 7 below with one difference: on the `camera_address` line, put the path of a video file where the
camera's address would go, and leave the user name and the password empty.

To try it with the sample night of my horse Chico that comes with the kit, copy this line exactly. You do not change anything in it:

```
  "camera_address": "../benchmark/chico_2026-12-17/windows/chico_2026-12-17_21-30-00.mp4",
```

When you set up your own camera in step 6, this line holds your camera's address instead.

A video of your own horse works the same way: put its full path between the quote marks. To get the full path of a
file on a Mac, type nothing in the Terminal window and drag the file into it: the path appears, and you can copy it
from there. Or hold the Option key, right click the file in the Finder, and choose **Copy ... as Pathname**. If the
path in the Terminal shows a `\` before a space, leave the `\` out between the quote marks. Sound in the video is
never read or kept.

The kit plays the video again and again as if it were a live camera, so the picture page shows a moving picture
and the readings repeat. So that such a trial can never be taken for a real watch, the kit marks it everywhere:
every message begins with the word TEST, the horse's card on the picture page says TEST, and the trial keeps its
pictures and answers in a folder of its own (`zoka-local/run-recorded-video/`), apart from the real watch. Messages
that arrive during such a trial mean nothing. Step 8 (starting by itself) refuses to run while a video file is on
the `camera_address` line.

The watch reads only between `night_start` and `night_end`. To see it read during the day, set those two lines for
now to hours that include the present time, for example `13:00` and `17:00` in the afternoon. The first reading
appears 10 to 20 minutes after the watch starts.

When your camera is mounted, put its address on the same line, set the hours back, and start the watch again. The
real watch starts clean: nothing from the trial is carried over. You can delete `zoka-local/run-recorded-video/`.

## 5. Mount the camera and find its address

**Mounting tips.**

- Have the camera's own app open on your phone while you are on the ladder, so you can see the picture as you adjust it. Get it right in one trip.
- Mount it high: at least 8 feet, and higher is better (ours are about 10 feet). This keeps it out of the horse's reach, and some local rules expect equipment up high, so check yours (see "Before you buy anything").
- A dome camera works well directly overhead. A bullet camera works well in a high corner or high in the middle of a side wall, pointing down.
- Before you tighten it, check that everything you may want to watch later is in the picture: the whole floor and the corners, the door, the feed tub, the water and the salt block. Adding them later means another trip up the ladder.
- Avoid places where birds perch or rodents run, such as the tops of beams they use. Point the camera away from bright lights, which can wash out the night picture.
- Keep both the camera and its whole cable out of the horse's reach, the whole way along. Attach a safety lanyard (catch cord) from the camera to a solid point, so if it ever comes loose it cannot fall into the stall.

Follow the camera maker's instructions to put it on your network and to give it a user name and a password of your
own. Do not leave the password it came with. In the maker's manual, find the RTSP address. It looks something like
`rtsp://192.0.2.20:554/stream1`; the last part differs from maker to maker.

## 6. Fill in the settings

Open `zoka-local/settings.json` in a plain text editor. On a Mac this line opens it in TextEdit:

```
open -e zoka-local/settings.json
```

**Before you change anything:** every line has the form `"name": "value",`. Change only the words between the
second pair of quote marks. Keep every quote mark and every comma where it is.

| Line | What to put |
|---|---|
| `horse` | Your horse's name. It is used in messages and on the picture page. |
| `horse_id` | Leave it as `horse1`. |
| `camera_address` | The RTSP address, without user name and password. |
| `camera_user`, `camera_password` | The camera's user name and password. This file stays on your computer. Do not share it or post it. |
| `night_start`, `night_end` | When to watch, on the computer's clock. `20:00` and `07:00` to begin with. Each must be on a 10 minute mark (`20:00`, `20:10`, not `20:07`), because the night is read in 10 minute pieces. |
| `ntfy_topic` | Leave empty for now. Step 9. |

Leave the other lines as they are. Save the file. Then check:

```
.venv/bin/python zoka-local/watch.py --check
```

If a quote mark or a comma went missing, the check stops and says which line to look at. Otherwise it takes one
picture from the camera and saves it as `zoka-local/test.jpg`. Open it. You should see the whole stall floor and as far up the walls as you can. A horse standing against a wall should be in view from head to hooves, not only its legs. Things mounted on the walls, such as a salt block holder (usually about chest high), should be in view too. If the horse can stand somewhere you cannot see all of it, move the camera now. If it says `NO picture`, the address, the user name
or the password is not right yet.

## 7. Start the watch and open the picture page

In one terminal window:

```
.venv/bin/python zoka-local/watch.py
```

On a Mac, type `caffeinate -i` and a space in front of that line, so the computer does not go to sleep.

In a second terminal window:

```
.venv/bin/python horse-page/serve.py
```

If the Mac asks whether Python may accept incoming network connections, choose **Allow**. Without that, your phone or tablet
cannot open the page.

**Who can see the picture page.** The page has no login. Anyone on the same network as the barn computer can open
it and see the pictures, your horse's name and your notes. On a barn Wi-Fi shared with boarders, staff or guests,
that is all of them. Nobody outside that network can; this kit does not open anything to the internet. To keep the
page to yourself, do one of these:

- Run it only on a network that is yours alone (your own router, or a separate network for the camera and the barn
  computer), not on a shared or guest Wi-Fi.
- If you use a private network app such as Tailscale or WireGuard, add `--address` and the address the barn computer
  has in that app to the end of the `serve.py` line. The page then answers only to your own devices, and you can
  also open it when you are away.
- Add `--address 127.0.0.1` to the end of the line. The page then answers only on the barn computer itself.
- Leave the second window out. The watch and the phone messages work without the page.

The same goes for the camera: this kit sends no picture or video anywhere, but many cameras can send pictures to their
maker's own app or cloud service. This kit can neither see nor stop that. If you do not want it, turn it off in the camera's own settings, in the maker's app (cloud recording, cloud backup and motion alerts).

It prints an address. Open it on your phone or tablet while it is on the same Wi-Fi. Your horse is already on the
page: the page takes the name from the settings you filled in, and there is nothing else to set up. Tap your horse
and add that page to the home screen of your phone or tablet; from then on, one tap shows the current picture.
`../horse-page/README.md` has the details.

**Before the start hour** the page shows a current picture and the words "Not watching now". That is expected: the
picture is live all day, and the watch reads the horse only between `night_start` and `night_end`. From the start
hour the card says "Not read yet", and the first reading appears 10 to 20 minutes later. If nothing has been read 25
minutes after the start hour, the card says so in red.

Leave both windows open. The watch keeps the last 24 hours of pictures and deletes older ones. It never records
sound. If the computer's disk is nearly full, the watch says so in a message.

One more thing to know about the camera password: while the watch runs, the camera address with its password can be
seen in the computer's list of running programs by anyone else who has an account on that computer. Use a computer
that only you log in to.

## 8. Have it start by itself

As set up in step 7, the watch stops when you close its window, when the computer restarts, and after a power cut.
On a Mac, one line makes the watch and the picture page start by themselves every time you log in, and start again
if they ever stop.

First stop the two programs of step 7: click into each of the two terminal windows and press Ctrl-C. Otherwise two
watches would run at once. Then type the line that matches what you chose for the picture page in step 7. The page
starts the way you say here and no other way; nothing is chosen for you.

```
.venv/bin/python shared/autostart.py on --page all
```

That is for a page that everyone on the same network may open (it has no login). If you gave the page an address in
step 7, give the same address here in place of `all`, for example `--page 127.0.0.1`. If you left the page out, type
`--page none`: then only the watch starts by itself.

After that you can close both terminal windows of step 7. To see what is running, and who the page answers to, type
`.venv/bin/python shared/autostart.py status`. To undo it, type the line with `off` in place of `on --page all`.
After you change `zoka-local/settings.json`, type `.venv/bin/python shared/autostart.py on` so the watch reads the
new settings; without a `--page` choice it keeps the one you made before.

This starts the watch when someone logs in, not before. After a power cut the Mac has to turn on again and be
logged in. If the Mac asks for a password after every restart, nothing is watching until you have typed it. The same holds
for reaching the Mac from elsewhere: on a Mac, a private network app such as Tailscale does not start until someone
logs in, so after a restart you cannot get to the computer from away until then.

What you can do about that:

- **On a Mac used only as the barn computer, turn on automatic login** (System Settings, Users & Groups). This needs
  FileVault turned off. What you give up: with FileVault off, anyone who carries the computer away can read what is
  on it, including the camera password in `settings.json` and the kept pictures. Do it only on a Mac that holds
  nothing else. Also set the Mac to start up after a power failure, if System Settings offers that for your model.
- **Use a small battery backup (a UPS)**, so that a short power cut does not restart the computer at all.
- **A Jetson or another Linux computer is the better choice for a barn**, because it starts without a password. The
  Linux lines of this guide are not yet tested.

**If you have no morning message by 8 AM, the watch is not running, or its messages are not getting through.** That
is the check that does not depend on anything in the barn working. It needs the phone messages of step 9.

We have tested this on one Mac in two ways. A watch stopped by hand was running again within a minute. After a
restart of the Mac, the watch and the picture page started by themselves once the password was typed at the login
screen. A real power cut, and a Mac with automatic login, are not yet tested.
On Linux, use a systemd service; we have not yet written or tested steps for that.

## 9. Messages on your phone (optional)

1. Install the free ntfy app on your phone (https://ntfy.sh). No account is needed.
2. Think of a long topic name that nobody could guess, for example a few unrelated words and numbers run together.
   Anyone who knows the name can read your messages, so treat it like a password.
3. In the app, subscribe to that topic. Put the same name between the quote marks of the `ntfy_topic` line in `zoka-local/settings.json`. Stop the watch
   with Ctrl-C and start it again. If the watch starts by itself (step 8), there is no window to press Ctrl-C in:
   type `.venv/bin/python shared/autostart.py on` again.

You will get a morning summary every day, and an alert when a rule is met. The summary comes shortly after
`night_end`. **If you have no morning message by 8 AM, the watch is not running, or its messages are not getting
through:** go and look at the computer. (8 AM is for a night that ends at 07:00. The message itself always names the
hour: one hour after your `night_end`.)

Three things to know about messages:

- **They are not instant.** The night is read in 10 minute pieces, so an alert reaches you up to about 12 minutes
  after the thing it is about, and sometimes 10 minutes later than that. With the optional upgrade, a slow provider
  or a slow connection can add to that.
- **They need the internet.** A message that cannot be sent is kept and tried again every few minutes for 24 hours;
  when it arrives late it begins with the word DELAYED and the time it was written. During a power cut or an
  internet failure at the barn nothing can reach you, including the warning about the failure. That is what the
  morning message is for.
- **Try it once.** After the first night, check that the morning summary arrived on your phone. That is the only
  check of delivery there is: if messages stop getting through later, the missing morning message is how you find out.

| Alert | When |
|---|---|
| Flat | Lying flat more than 30 minutes in a row |
| Down, up and down again | Down, up and down again within 30 minutes |
| Down three times | The third lie down within 15 minutes, with a get up between each. It comes in place of the "down, up and down again" message for that lie down: one message, not two |
| The watch cannot write its files | The disk is full, or a folder cannot be written. The watch goes on, but the picture page or the night's record may be out of date |
| The watch is down | Nothing could be read for about 40 minutes: no pictures, a camera frozen on one picture, or pictures the model could not read |

An alert means "go and look": it could be something of concern that needs your attention. With the local model as it is today, expect false alerts, mostly "down,
up and down again". Only the text of a message goes through the ntfy service; no picture does.

## 10. The optional upgrade

`../video-model/` reads the same pictures with a commercial video model. It read our checked
nights closely, with one known kind of mistake: a standing horse in a blanket is sometimes read as lying
(9 times that we know of; none led to an alert; the kit now asks a second time about a recording read as lying from start to end). It costs about 4 to 6 US dollars for one horse for one night, a little more on a night with much lying down, and one small
picture every 10 seconds leaves your property. You need your own account and your own key with the provider, which is
currently OpenAI. It does not start by itself after a restart. Read
`../video-model/README.md` before you decide. You run one or the other on a camera, not both.

## When something is wrong

| What you see | What to try |
|---|---|
| `ffmpeg is not installed` | Step 2. |
| `No matching distribution found for onnxruntime`, or `This kit needs Python 3.10 to 3.14` | The environment was made with a Python that is too new. Type `python3.13 -m venv --clear .venv` and then the pip line of step 2 again. |
| `settings.json is missing` | The `cp` line in step 3. |
| `settings.json cannot be used as it is` | A quote mark or a comma was lost while editing. The message names the line. If you cannot find it, start again from the `cp` line in step 3. |
| The picture page shows "Example horses" | The watch has no `zoka-local/settings.json` yet. The `cp` line in step 3. |
| The card on the picture page says "Not watching now" | It is outside the hours of the watch. Step 7. |
| The card on the picture page says "Not read yet" | The watch started less than 20 minutes ago. Step 7. |
| The card says in red that nothing has been read since the watch began | The watch is running but cannot read the pictures. Look at the terminal window of the watch, or `Library/Logs/zoka-watch.log` in your home folder. |
| The card on the picture page says "No new picture for ... minutes" in red | The camera or the watch has stopped. Look at the terminal window of the watch; run the `--check` line of step 6 again. |
| No morning message by 8 AM | The watch is not running, or its messages are not getting through. Is the computer on and logged in? Is the internet up at the barn? Then step 8: the `status` line, and the `on` line again. |
| A message "the watch cannot write its files" | The disk of the barn computer is full, or a folder cannot be written. Free some space; the watch goes on by itself. |
| The summary says few windows were read | Most often the camera stream is dropping; a network cable is steadier than Wi-Fi. It can also mean pictures the model could not read (a dark or blocked view), or, with the optional upgrade, that the spending limit stopped the night. The terminal window of the watch, or `Library/Logs/zoka-watch.log` in your home folder, says which. |
| `night_start must be on a 10 minute mark` | Step 6: use times such as `20:00` or `20:10`. |
| A message that begins with TEST | A video file is on the `camera_address` line (step 4). Put the camera's address there. |
| A message that begins with DELAYED | It could not be sent when it was written, because the internet was down at the barn. |
| The phone or tablet cannot open the picture page | It must be on the same Wi-Fi as the computer. Seeing the page from elsewhere needs a private network of your own choosing; this kit does not open anything to the internet. |

## What this does not do

- It does not replace walking through the barn.
- It does not know what is normal for your horse.
- The local model does not report rolls yet, and without a horse finder it cannot reliably tell whether a horse has left the stall.
- It sees one picture every 10 seconds. Something that begins and ends between two pictures is not seen.
- As of this writing, it has not been proven to catch colic: every night it has been tested on was a healthy night.
