# Watch your own horse at night: one stall

This guide is for a horse owner, not an engineer. It takes you from nothing to a computer in your barn that keeps a
picture of your horse every 10 seconds through the night, tells you in the morning when the horse lay down and got
up, and shows you a current picture on your phone with one tap.

**Be clear about what you are getting.** This is a research tool, not a substitute for barn checks or a
veterinarian. The free local model still falls short on real overnight video and is being improved: on our test
night it would have sent three alerts when nothing was wrong (the numbers are in `../zoka-local/README.md`). Until
that is fixed, treat the local path as a way to see your horse and to read the morning summary, and do not rely on
its alerts. The optional upgrade in step 10 reads nights far better, costs money, and sends pictures off your
property.

**What has been tested.** These steps were run on a Mac, with a recorded video standing in for the camera. They have
not yet been run on a Jetson or another Linux computer, or by someone outside the project. Lines that are not yet
tested say so.

## Before you buy anything: power and connectivity

Settle this first. It took the author longer than the software did.

The barn needs internet for messages to reach your phone and for the optional upgrade. Many barns have none. Options
include satellite internet such as Starlink, a cellular router, or an existing broadband line. Without internet, the
watch and the picture page still work on the barn's own Wi-Fi, but nothing reaches your phone away from the barn.

A camera needs power and a network connection at the stall. There are three ways to get them there:

- **An outlet near the stall.** A Wi-Fi camera plugs into it and reaches the barn computer over Wi-Fi.
- **A network cable run to the stall.** A PoE camera ("power over Ethernet") takes both power and network from that
  one cable.
- **A wireless link from the barn computer to the stall.** The barn computer, or a small wireless access point
  beside it, sits close enough to give the camera its own Wi-Fi. The camera still needs power where it hangs.

Many barns have no outlet near the stalls. Adding outlets or running cable in a barn usually needs an electrical
permit, and often a licensed electrician. The rules differ from place to place, so check with your state and county
before you start. The author worked through the rules of Oregon and of Clackamas County.

Look at your own stall before you choose a camera: where is the nearest outlet, and can the horse reach anything
between it and the camera?

## 1. What you need

| | |
|---|---|
| A camera | Any network camera that sees in the dark (infrared) and offers an "RTSP stream". Most wired security cameras do; many small battery or doorbell cameras do not. Check the maker's manual for the word RTSP before you buy. |
| A place to mount it | High in a corner of the stall, looking down, so the whole floor is in view. The horse must not be able to reach it or its cable. |
| A small computer that stays on | A Mac or a Linux computer made in the last few years. It sits on the same network as the camera. |
| A phone | For the picture page, and for alerts if you want them. |

Use a computer you already have if you can. Nothing here needs a graphics card.

## 2. Get the kit and install the free software (once)

**Get the kit.** [TO BE FILLED IN WHEN THE REPOSITORY EXISTS: the address of the GitHub page.] On that page press
the green **Code** button, choose **Download ZIP**, and unzip the file. Move the unzipped folder into your home folder (the one with your name). Do not keep it in Desktop, Documents or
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
camera's address would go, and leave the user name and the password empty. For the recorded night that comes with
the kit, the line is:

```
  "camera_address": "../benchmark/chico_2026-12-17/windows/chico_2026-12-17_21-30-00.mp4",
```

A video of your own horse works the same way: put its full path between the quote marks. To get the full path of a
file on a Mac, type nothing in the Terminal window and drag the file into it: the path appears, and you can copy it
from there. Or hold the Option key, right click the file in the Finder, and choose **Copy ... as Pathname**. If the
path in the Terminal shows a `\` before a space, leave the `\` out between the quote marks. Sound in the video is
never read or kept.

The kit plays the video again and again as if it were a live camera, so the picture page shows a moving picture
and the readings repeat. Messages that arrive during such a trial mean nothing.

The watch reads only between `night_start` and `night_end`. To see it read during the day, set those two lines for
now to hours that include the present time, for example `13:00` and `17:00` in the afternoon. The first reading
appears 10 to 20 minutes after the watch starts.

When your camera is mounted, put its address on the same line, set the hours back, and start the watch again.

## 5. Mount the camera and find its address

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
| `night_start`, `night_end` | When to watch, on the computer's clock. `20:00` and `07:00` to begin with. |
| `ntfy_topic` | Leave empty for now. Step 9. |

Leave the other lines as they are. Save the file. Then check:

```
.venv/bin/python zoka-local/watch.py --check
```

If a quote mark or a comma went missing, the check stops and says which line to look at. Otherwise it takes one
picture from the camera and saves it as `zoka-local/test.jpg`. Open it. You should see the whole stall floor. If the
horse can stand somewhere you cannot see, move the camera now. If it says `NO picture`, the address, the user name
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

If the Mac asks whether Python may accept incoming network connections, choose **Allow**. Without that, your phone
cannot open the page.

It prints an address. Open it on your phone while the phone is on the same Wi-Fi. Your horse is already on the
page: the page takes the name from the settings you filled in, and there is nothing else to set up. Tap your horse
and add that page to your phone's home screen; from then on, one tap shows the current picture.
`../horse-page/README.md` has the details.

**Before the start hour** the page shows a current picture and the words "Not read yet". That is expected: the
picture is live all day, and the watch reads the horse only between `night_start` and `night_end`. The first reading
appears 10 to 20 minutes after the start hour.

Leave both windows open. The watch keeps the last 24 hours of pictures and deletes older ones. It never records
sound.

## 8. Have it start by itself

As set up in step 7, the watch stops when you close its window, when the computer restarts, and after a power cut.
On a Mac, one line makes the watch and the picture page start by themselves every time you log in, and start again
if they ever stop:

```
.venv/bin/python shared/autostart.py on
```

After that you can close both terminal windows of step 7. To see whether both are running, type the same line with
`status` in place of `on`. To undo it, type `off`. After you change `zoka-local/settings.json`, type the `on` line
again so the watch reads the new settings.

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

**If you have no morning message by 8 AM, the watch is not running.** That is the check that does not depend on
anything in the barn working. It needs the phone messages of step 9.

We have tested this on one Mac in two ways. A watch stopped by hand was running again within a minute. After a
restart of the Mac, the watch and the picture page started by themselves once the password was typed at the login
screen. A real power cut, and a Mac with automatic login, are not yet tested.
On Linux, use a systemd service; we have not yet written or tested steps for that.

## 9. Messages on your phone (optional)

1. Install the free ntfy app on your phone (https://ntfy.sh). No account is needed.
2. Think of a long topic name that nobody could guess, for example a few unrelated words and numbers run together.
   Anyone who knows the name can read your messages, so treat it like a password.
3. In the app, subscribe to that topic. Put the same name between the quote marks of the `ntfy_topic` line in `zoka-local/settings.json`. Stop the watch
   with Ctrl-C and start it again.

You will get a morning summary every day, and an alert when a rule is met. The summary comes shortly after
`night_end`. **If you have no morning message by 8 AM, the watch is not running:** go and look at the computer.

| Alert | When |
|---|---|
| Down | Down more than 2 hours in a row |
| Flat | Lying flat more than 30 minutes in a row |
| Down and up twice | Down, up and down again within 30 minutes |
| The watch is down | Nothing could be read for about 40 minutes |

An alert means "go and look", nothing more. With the local model as it is today, expect false alerts, mostly "down
and up twice". Only the text of a message goes through the ntfy service; no picture does.

## 10. The optional upgrade

`../video-model/` reads the same pictures with a commercial video model. It read our checked
nights closely, with one known kind of mistake: a blanketed horse standing still for 10 minutes is sometimes read as lying
(4 times that we know of; none led to an alert). It costs roughly 4 US dollars for one horse for one night, and one small
picture every 10 seconds leaves your property. You need your own account and your own key with the provider, which is
currently OpenAI. Read
`../video-model/README.md` before you decide. You run one or the other on a camera, not both.

## When something is wrong

| What you see | What to try |
|---|---|
| `ffmpeg is not installed` | Step 2. |
| `No matching distribution found for onnxruntime`, or `This kit needs Python 3.10 to 3.14` | The environment was made with a Python that is too new. Type `python3.13 -m venv --clear .venv` and then the pip line of step 2 again. |
| `settings.json is missing` | The `cp` line in step 3. |
| `settings.json cannot be used as it is` | A quote mark or a comma was lost while editing. The message names the line. If you cannot find it, start again from the `cp` line in step 3. |
| The picture page shows "Example horses" | The watch has no `zoka-local/settings.json` yet. The `cp` line in step 3. |
| The card on the picture page says "Not read yet" | It is before the start hour, or the watch started less than 20 minutes ago. Step 7. |
| The card on the picture page says "No new picture for ... minutes" in red | The camera or the watch has stopped. Look at the terminal window of the watch; run the `--check` line of step 6 again. |
| No morning message by 8 AM | The watch is not running. Is the computer on and logged in? Then step 8: the `status` line, and the `on` line again. |
| The summary says few windows were read | The camera stream is dropping. A network cable is steadier than Wi-Fi. |
| The phone cannot open the picture page | The phone must be on the same Wi-Fi as the computer. Seeing the page from elsewhere needs a private network of your own choosing; this kit does not open anything to the internet. |

## What this does not do

- It does not replace walking through the barn.
- It does not know what is normal for your horse.
- It sees one picture every 10 seconds. Something that begins and ends between two pictures is not seen.
- It has never been shown to catch colic. Every night it has been tested on was a healthy night.
