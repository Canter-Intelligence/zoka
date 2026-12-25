# Zoka setup guide: one stall

This guide shows you how to set up a camera in your horse's stall, get it running, and see your horse on your phone, so you do not have to wonder how the horse is doing when you cannot be in the barn. We also hope it will send you an alert if the horse lies down too long or starts to colic, though that is not proven yet (see "What you are getting").

When you have finished, you will have three things:

1. **A picture page** that shows a current picture of your horse and what the horse is doing.
2. **An icon on the home screen** of your phone or tablet: one tap shows your horse.
3. **Phone alerts** that work, and a summary every morning.

The guide is written for horse owners as well as engineers, so either can follow it. You do not need to have used a Terminal before: every line you type is shown in full, with what you should see after it. The example camera is a TP-Link Tapo; other makes are covered too. The small computer in your barn can be an NVIDIA Jetson Orin Nano, a mini PC such as a Beelink, or a Mac mini.

**What you are getting.** Zoka is an evolving monitoring tool. Like any monitoring tool, it is no substitute for regular welfare checks by people who know the horse, or for the insight and experience of a qualified veterinarian. Everything in this guide is free and runs on your own computer: no picture or video leaves your property. The local model is still early: use its alerts as a prompt to look, not something to depend on, and read its summary as a rough guide. It does not report rolls yet. There is also an optional paid upgrade, which has been more accurate in our tests but costs money and sends pictures off your property; it is described once, at the very end.

**What has been tested.** These steps were run on Macs, with a recorded video standing in for the camera. They have not yet been run on a Jetson or another Linux computer. The camera steps follow each maker's own help pages; we have not run this kit with a camera of every make. Lines that are not yet tested say so.

**How this guide shows a command.** A command is one line that you type into a window called the Terminal. Each one is shown on its own, in a grey box, complete and ready to copy. Type it (or copy and paste it) exactly as shown, then press the Return key. After each one, the guide shows what you should see.

**No camera yet?** You can install the software (step 4) and then try it with a recorded night of my horse Chico: see "No camera yet? Try it with a recorded night" near the end.

## Before you buy anything: power and connectivity

Settle this first. It took me longer than the software did.

The barn needs internet for messages to reach your phone. Many barns have none. Options include satellite internet such as Starlink, a cellular router, or an existing broadband line. Without internet, the watch and the picture page still work on the barn's own Wi-Fi, but nothing reaches your phone away from the barn.

A camera needs power and a network connection at the stall. There are three ways to get them there:

- **An outlet near the stall.** A Wi-Fi camera plugs into it and reaches the barn computer over Wi-Fi.
- **A network cable run to the stall.** A PoE camera ("power over Ethernet") takes both power and network from that one cable. The other end of the cable must then be plugged into a network switch that supplies PoE, or into a small PoE injector; an ordinary router socket gives the camera no power.
- **A wireless link from the barn computer to the stall.** The barn computer, or a small wireless access point beside it, sits close enough to give the camera its own Wi-Fi. The camera still needs power where it hangs.

Many barns have no outlet near the stalls. Adding outlets or running cable in a barn usually needs an electrical permit, and often a licensed electrician. The rules differ from place to place, so check with your state and county before you start. I worked through the rules of Oregon and of Clackamas County.

Look at your own stall before you choose a camera: where is the nearest outlet, and can the horse reach anything between it and the camera? Think of the next stall too: the horse there must not reach the cable either.

A barn is dusty, damp and full of bedding and hay, and a barn fire is the worst thing that can happen in one. Do not run the camera for months from an extension cord or a power strip lying in the aisle: an extension cord is for a trial, not for a permanent setup. Keep power adapters and spare loops of cable off the floor, away from bedding, hay and cobwebs, and out of reach of horses. If you are not sure, ask an electrician.

Keep the computer in a closed enclosure made for dusty, damp places (one with an IP rating, such as IP65), with some space around the computer inside. In winter that is all it needs. In summer, check that it does not run hot; a fanned or vented enclosure helps in a warm barn. A large electrical junction box with a clear door works well: it keeps out dust and damp, lets you see the lights without opening it, and, unlike a metal box, does not block Wi-Fi. In a sealed case, add a small fan and a thermometer so you can see it does not run hot.

## 1. What you need

| | |
|---|---|
| A camera | Any network camera that sees in the dark (infrared) and offers a standard "RTSP" video stream. Most wired models from TP-Link Tapo, Reolink, Amcrest, Hikvision and Dahua do. These do not: cloud-only cameras such as Ring and Blink; Tapo battery models; Reolink battery models, which need the maker's hub; and Amcrest Smart Home ("ASH") models. Makers change their models, so check the manual of the exact model for the word RTSP before you buy. We have run this kit's software with a recorded video only, not yet with each of these makes. |
| A place to mount it | High up, at least 8 feet, looking down, so the whole floor is in view: directly overhead for a dome camera, or in a high corner or high in the middle of a side wall for a bullet camera. The horse must not be able to reach it or its cable. Step 3 has mounting tips. |
| A small computer that stays on | Small is best, since it has to fit in a dry box in the barn. Examples: an NVIDIA Jetson Orin Nano, a mini PC such as a Beelink, or a Mac mini. A Raspberry Pi 5 may be enough for one stall, but we have not tried it. A laptop or desktop works too, but is harder to fit and protect. It sits on the same network as the camera. |
| A phone or tablet | For the picture page. A phone for alerts, if you want them. |

Use a computer you already have if you can. Nothing here needs a graphics card.

## 2. Set up the camera with its own app

Every camera comes with an app from its maker. Use that app first to get the camera onto your Wi-Fi or network and to see its picture. Zoka then reads the same camera over your own network. At the end of this step you will have written down four things:

- the camera's **IP address** (four numbers with dots, like `192.168.1.50`),
- the camera's **MAC address** (six pairs of letters and digits, like `A1:B2:C3:D4:E5:F6`),
- a camera **user name**, and
- a camera **password**.

### Worked example: a TP-Link Tapo camera

1. **Add the camera.** Download the Tapo app on your phone, make an account in it, and add the camera by following the app. When you can see the camera's live picture in the app, go on.
2. **Make a camera account.** This is a user name and password for the camera itself. Zoka uses these, not your Tapo app login.
   - On the Home page of the Tapo app, tap your camera's card. The Live View page opens.
   - Tap the gear icon in the top right corner. The **Device Settings** page opens.
   - Tap **Advanced Settings**, then tap **Camera Account**.
   - Read the notice and tap **Understand and Agree to Use**.
   - Enter a user name and a password of your own. Each must be 6 to 32 characters long. Use letters and digits only, and do not reuse the password of your Tapo app login. Write both down.
3. **Write down the camera's addresses.** Go back to the **Device Settings** page and tap **Device Info**. Write down the **IP address** (like `192.168.1.50`) and the **MAC address**.

Three things to know about a Tapo camera:

- Making the camera account is what lets Zoka read the camera. The maker's help pages name no other switch to turn on.
- By the maker's help pages, a Tapo camera cannot use Tapo Care (the maker's paid cloud plan), a memory card, and a stream to another program all at once: only two of the three. If your camera has a memory card in it and Tapo Care turned on, Zoka gets no picture. Take the memory card out, or turn one of the two off.
- Privacy Mode in the Tapo app stops the camera's picture. Zoka gets no picture while it is on.

### A tip that saves trouble later: give the camera a fixed address

A Wi-Fi router hands out IP addresses, and it can give the camera a different one after a power cut. Zoka then loses the camera. To prevent this, ask whoever runs the Wi-Fi router to give the camera a fixed address. On the router this is called **address reservation** or **DHCP reservation**, and it needs the camera's MAC address, which is why you wrote it down.

**Want complete privacy, with no pictures or video ever leaving your property?** After setting up the camera, you can block its internet in your router (look for "parental controls" or "block device"). Zoka keeps working on your Wi-Fi and still sends alerts (only the text of each alert goes out, through ntfy; turn alerts off if you want nothing at all to leave). But the Tapo app can no longer show the camera from away, the time printed on the camera's picture may drift, and the camera stops updating itself. Unblock it now and then to update.

### Other makes: the ending of the camera's address

Zoka reaches the camera at an address that begins with `rtsp://`, then the camera's IP address, then an ending that depends on the maker. You put this address into the settings in step 5.

| Maker | The camera's address | What to do first in the maker's app |
|---|---|---|
| TP-Link Tapo | `rtsp://IP:554/stream1` | Make the camera account (above). |
| Reolink | `rtsp://IP:554/Preview_01_main` | On most models this stream is turned off at first. In the Reolink app, tap the gear icon, then **More Features**, **Advanced Network Settings**, **Server Settings**, and turn on RTSP. Reolink also says not to use special characters in the password. (Some older Reolink cameras use the ending `h264Preview_01_main`.) |
| Dahua | `rtsp://IP:554/cam/realmonitor?channel=1&subtype=0` | Give the camera a user name and a password of your own. |
| Amcrest | See your camera's manual or Amcrest's support site for the RTSP address. | Give the camera a user name and a password of your own. |
| Hikvision | `rtsp://IP:554/Streaming/Channels/101` | Give the camera a user name and a password of your own. |

Put your camera's IP address where the table says `IP`. For a Tapo camera at `192.168.1.50` the address is `rtsp://192.168.1.50:554/stream1`.

If yours is not listed, search for your camera's model and "RTSP address". Whatever the make, give the camera a user name and a password of your own. Do not leave the password it came with.

## 3. Mount and aim the camera

**Mounting tips.**

- Have the camera's own app open on your phone while you are on the ladder, so you can see the picture as you adjust it. Get it right in one trip.
- Mount it high: at least 8 feet, and higher is better (ours are about 10 feet). This keeps it out of the horse's reach, and some local rules expect equipment up high, so check yours (see "Before you buy anything").
- A dome camera works well directly overhead. A bullet camera works well in a high corner or high in the middle of a side wall, pointing down.
- Before you tighten it, check that everything you may want to watch later is in the picture: the whole floor and the corners, the door, the feed tub, the water and the salt block. Adding them later means another trip up the ladder.
- Avoid places where birds perch or rodents run, such as the tops of beams they use. Point the camera away from bright lights, which can wash out the night picture.
- Keep both the camera and its whole cable out of the horse's reach, the whole way along. Attach a safety lanyard (catch cord) from the camera to a solid point, so if it ever comes loose it cannot fall into the stall.

**Check the view in the app's live picture before you come down.** You should see the whole stall floor and as far up the walls as you can. A horse standing against a wall should be in view from head to hooves, not only its legs. Things mounted on the walls, such as a salt block holder (usually about chest high), should be in view too. If the horse can stand somewhere you cannot see all of it, move the camera now.

## 4. Install the software (once)

You do this once, on the computer that will stay in the barn. It takes about 20 minutes, most of it waiting. The steps below are for a Mac; the lines for Linux are at the end of this step.

### 4a. Get the kit

Open [https://github.com/Canter-Intelligence/zoka](https://github.com/Canter-Intelligence/zoka) in a web browser on the barn computer. On that page press the green **Code** button and choose **Download ZIP**. The file `zoka-main.zip` arrives in your Downloads folder. Double click it to unzip it. You get a folder called `zoka-main`.

Move that folder into your home folder (the one with your name on it and a small house beside it in the Finder). Do not keep it in Desktop, Documents or Downloads: step 9 does not work from there.

### 4b. Open the Terminal in that folder

Press Command and Space together, type `Terminal`, and press Return (or open Finder, Applications, Utilities, and double click Terminal). A window opens where you type commands.

Type this in the Terminal window and press Return:

```
cd ~/zoka-main
```

Nothing is printed when it works; the line you type on now shows `zoka-main`. If it says `no such file or directory`, the folder is not in your home folder or has another name. In that case type `cd` and a space, drag the kit's folder from the Finder into the Terminal window, and press Return.

Every command in this guide is typed in a Terminal window that is in this folder. Whenever you open a new Terminal window, type `cd ~/zoka-main` and press Return first.

### 4c. Install Homebrew

Homebrew is a free tool that installs other free software on a Mac. If you already have it, go on to 4d.

1. Open https://brew.sh in the web browser.
2. Near the top of that page is one long line that begins with `/bin/bash`. Press the copy button beside it.
3. Click in the Terminal window, paste the line (hold Command and press V), and press Return.
4. It asks for your password. This is the password you use to log in to this Mac. Type it and press Return. Nothing shows on the screen as you type, not even dots; that is normal.
5. It lists what it will install and asks you to press RETURN to continue. Press Return. If your Mac does not have Apple's "Command Line Tools" yet, it installs them too; this can take several minutes.
6. Wait until it prints `Installation successful!`.
7. **Do not skip this part.** At the very end it prints a part headed `==> Next steps:` with lines to run, usually three. Copy each of those lines from your own Terminal window, one at a time, paste it and press Return. Without them, the next command answers `command not found: brew`.

Then type this in the Terminal window and press Return:

```
brew --version
```

You should see something like:

```
Homebrew 7.0.21
```

Any number is fine. If it says `command not found`, do the lines under `==> Next steps:` again (scroll up in the Terminal window to find them), or close the Terminal window, open a new one, and type `cd ~/zoka-main` and press Return.

### 4d. Install Python and ffmpeg

Python runs the kit. ffmpeg reads the camera. Type this in the Terminal window and press Return:

```
brew install python@3.13 ffmpeg
```

It prints many lines for a few minutes. If it asks whether to proceed, type `y` and press Return. It worked if it ends without the word `Error` and you get the line you type on back.

Then check Python. Type this in the Terminal window and press Return:

```
python3.13 --version
```

You should see something like:

```
Python 3.13.12
```

The last number may differ. If it says `command not found`, go back to the `brew install` line above.

![The Terminal window after the line python3.13 --version](img/terminal-python-version.png)

The kit asks for Python 3.13 by name on purpose. The newest Python is too new for one of the packages, and the plain `python3` of a Mac is an older one from Apple.

### 4e. Install the kit's packages

Type this in the Terminal window and press Return:

```
python3.13 -m venv .venv
```

Nothing is printed when it works. It makes a hidden folder called `.venv` inside `zoka-main` that holds the kit's own copy of Python.

Type this in the Terminal window and press Return:

```
.venv/bin/python -m pip install -r zoka-local/requirements.txt
```

It prints many lines. The last two lines may start with `[notice]` and say a new release of pip is available: that is normal, and you can ignore it, including the `To update, run` line. Just above them you should see `Successfully installed` followed by a list of names (numpy, onnxruntime, pillow and others). That means it worked.

The ending looks something like this (the numbers after the names may differ):

```
Successfully installed flatbuffers-26.12.11 numpy-2.5.5 onnxruntime-1.32.0 packaging-26.4 pillow-13.0.0 protobuf-7.37.1

[notice] A new release of pip is available: 26.0 -> 26.3.1
[notice] To update, run: /Users/you/zoka-main/.venv/bin/python -m pip install --upgrade pip
```

![The Terminal window at the end of the package install](img/terminal-pip-install.png)

If you see `No matching distribution found for onnxruntime`, see "When something is wrong".

### 4f. Check that the software works

Type this in the Terminal window and press Return:

```
cp zoka-local/settings.example.json zoka-local/settings.json
```

Nothing is printed when it works. It makes your own settings file from the example. (Do this once only: typing it again later would wipe the settings you have filled in.)

Type this in the Terminal window and press Return:

```
.venv/bin/python zoka-local/watch.py --check
```

You should see:

```
settings read; posture model loaded; NO horse finder: the whole picture goes to the posture model, which is much weaker
camera address NOT set (camera_address in settings.json)
hours: all day, every day (a new day begins at 07:00)
phone alerts: not set; messages are only printed
```

![The Terminal window after the check](img/terminal-check.png)

It worked if the first line says `settings read; posture model loaded`. The software is installed correctly. `NO horse finder` and `camera address NOT set` are expected. They are not errors. You fill in the camera in the next step. `NO horse finder` stays: this kit has no horse finder yet, and you leave the `horse_finder_model` line of the settings empty.

### On Linux (not yet tested by us)

Skip 4c and 4d. Open a terminal, `cd` to the kit's folder, and type each of these lines, pressing Return after each:

```
sudo apt install python3 python3-venv ffmpeg
```

```
python3 --version
```

It should answer with something like `Python 3.13.1`. Any number from 3.10 to 3.14 is fine. If it says `command not found` or a lower number, go back to the install line.

```
python3 -m venv .venv
```

```
.venv/bin/python -m pip install -r zoka-local/requirements.txt
```

Then do 4f.

## 5. Point Zoka at your camera

The settings are in one small text file, `zoka-local/settings.json`. You change three lines in it, using what you wrote down in step 2.

(No camera yet? Read "See the recorded night on the picture page" near the end first: it gives you a line to use as the camera's address.)

**Open the file.** Type this in the Terminal window and press Return:

```
open -e zoka-local/settings.json
```

The file opens in a program called TextEdit. (If it says the file does not exist, do the `cp` line of step 4f first.)

**Before you type anything, turn off curly quotes.** In the TextEdit menu at the top of the screen, choose **Edit**, then **Substitutions**, and look at **Smart Quotes**. If it has a tick beside it, click it once so the tick goes away. Otherwise TextEdit changes the straight quote marks `"` into curly ones as you type. If `--check` says the settings cannot be read, a curly quote is the usual cause.

**The rule for every line you change:** the line has the form `"name": "value",`. Change only the words between the second pair of quote marks. Keep every quote mark and every comma where it is.

**The camera's address.** Find this line:

```
  "camera_address": "rtsp://CAMERA_ADDRESS:554/stream",
```

Put your camera's address in its place: `rtsp://`, then the IP address from step 2, then the ending for your camera's maker from the table in step 2. For a Tapo camera at `192.168.1.50` the line becomes:

```
  "camera_address": "rtsp://192.168.1.50:554/stream1",
```

**The camera's user name and password.** Find these two lines:

```
  "camera_user": "",
  "camera_password": "",
```

Put the user name and the password of the camera account from step 2 between the empty quote marks. These are the ones you made for the camera itself, not the login of the maker's app. For example, with the made up user name `barncam` and password `Hay4Winter2026` (use the ones you chose in step 2), the lines become:

```
  "camera_user": "barncam",
  "camera_password": "Hay4Winter2026",
```

(Make up your own; do not use this example.) This file stays on your computer. Do not share it or post it.

**The other lines.**

| Line | What to put |
|---|---|
| `horse` | Your horse's name, in place of `Your horse`. It is used in messages and on the picture page. |
| `horse_id` | Leave it as `horse1`. |
| `night_start`, `night_end` | Leave both as `07:00`. See "The hours of the watch" below. |
| `ntfy_topic` | Leave empty for now. Step 10. |

Leave every other line as it is.

**Save the file.** In TextEdit press Command and S, then close the TextEdit window. Then go back to the Terminal window.

**Check it.** Type this in the Terminal window and press Return:

```
.venv/bin/python zoka-local/watch.py --check
```

You should see:

```
settings read; posture model loaded; NO horse finder: the whole picture goes to the posture model, which is much weaker
camera: one picture saved as test.jpg beside the settings; open it and check that the whole stall floor is in view
hours: all day, every day (a new day begins at 07:00)
phone alerts: not set; messages are only printed
```

It worked if the second line says `one picture saved as test.jpg`. To look at that picture, type this in the Terminal window and press Return:

```
open zoka-local/test.jpg
```

It should show your stall, the same view as in the camera's app (step 3).

If it did not work:

- `settings.json cannot be used as it is`: a quote mark or a comma went missing, or a quote mark became curly. The message names the line to look at. Open the file again, fix that line, save, and check again.
- `camera: NO picture`: the address, the user name or the password is not right yet. Look up the IP address in the camera's app again (it may have changed; see the tip in step 2), check the ending for your maker, and check that you used the camera account and not the app login.

### The hours of the watch

Zoka watches all day, every day, unless you tell it otherwise. That is what the same time on both of these lines means:

```
  "night_start": "07:00",
  "night_end": "07:00",
```

With the same time on both lines, a new day begins at that time (07:00), and the summary of the last 24 hours is written then.

If your horse goes out for turnout or riding during the day, the local model may read the empty stall as a horse and send alerts that are not real. If that happens, set the hours to when the horse is in the stall. For a horse that is in from 8 in the evening to 7 in the morning, the lines become:

```
  "night_start": "20:00",
  "night_end": "07:00",
```

Use the 24 hour clock (`20:00` is 8 in the evening), as the computer shows it. Each time must be on a 10 minute mark (`20:00`, `20:10`, not `20:07`), because the watch reads in 10 minute pieces. The summary is then written shortly after `night_end`. After you change the hours, save the file and start the watch again (step 6).

## 6. Start the watch

On a Mac, type this in the Terminal window and press Return:

```
caffeinate -i .venv/bin/python zoka-local/watch.py
```

(`caffeinate -i` keeps the Mac from going to sleep while the watch runs. On a Jetson or another Linux computer, leave it out: the whole line is `.venv/bin/python zoka-local/watch.py`.)

You should see:

```
watching Your horse with local posture model (no horse finder); hours: all day, every day (a new day begins at 07:00). Stop with Ctrl-C.
```

with your horse's name in place of `Your horse`. Then nothing more is printed, also not when it reads. That is right: it is working. Every 10 minutes it reads the pictures it has kept, and the picture page of step 7 shows what it read.

![The Terminal window with the watch running](img/terminal-watch-running.png)

It keeps running until you stop it. To stop it, click in its window, hold the Control key and press C. **Leave this window open.**

If it stops at once with a message, the message says what is missing; "When something is wrong" lists them.

Good to know:

- The watch keeps the last 24 hours of pictures and deletes older ones. It never records sound. If the computer's disk is nearly full, the watch says so in a message.
- While the watch runs, the camera address with its password can be seen in the computer's list of running programs by anyone else who has an account on that computer. Use a computer that only you log in to.

## 7. Open the picture page and see your horse

### 7a. Start the picture page in a second window

Click anywhere on the Terminal window so it is in front, then hold down the Command key and press N. A new, empty Terminal window opens. It starts in your home folder, so first type this in the new window and press Return:

```
cd ~/zoka-main
```

Then type this in the new window and press Return:

```
.venv/bin/python horse-page/serve.py
```

If the Mac asks whether Python may accept incoming network connections, choose **Allow**. Without that, your phone or tablet cannot open the page.

You should see:

```
NO LOGIN: anyone on the same network as this computer can open this page and see the pictures. On a shared barn Wi-Fi that is everyone on it. To keep it to yourself, see the top of serve.py or step 8 of the guide.
horses on the page: Your horse
horse page: http://192.168.1.20:8010/   (one horse: add #horse1 to the address). Stop with Ctrl-C.
```

![The second Terminal window with the picture page running](img/terminal-picture-page.png)

The second line shows your horse's name in place of `Your horse`. **Leave this window open too.**

`NO LOGIN` means that the page has no password: anyone on the same Wi-Fi as the barn computer can open it. Step 8 shows how to keep it to yourself.

### 7b. Open the page on your phone or tablet

The last line holds an address like `http://192.168.1.20:8010/`. Yours will have different numbers. Open that address in the web browser on your phone or tablet, on the same Wi-Fi as the barn computer. Type it exactly, with the `http://` at the front and the `:8010/` at the end.

You should see a card with a current picture of your stall, your horse's name, and a line that says what the horse is doing. Tap the card and the picture fills the screen.

![The picture page on a phone: the card, and the picture after a tap](img/picture-page-phone.png)

This picture was made with the recorded video of Chico that comes with the kit, so it carries the words "TEST, recorded video". With your own camera those words are not there, and the picture shows your stall.

What the card says:

- **Not read yet**: for the first 10 to 20 minutes after the watch starts. The picture is already current.
- **Standing** or **Lying down**: with the time of the picture and the time up to which it has been read.
- **A sentence in red under the name**: the picture or the reading is old. "When something is wrong" lists what each one means.
- **Not watching now**: only if you have set hours (step 5) and it is outside them. That is expected: the picture is live all day, and the watch reads the horse only inside the hours.

Your horse is on the page without any more set up: the page takes the name from the settings you filled in. `../horse-page/README.md` has more about the page.

The page works while your phone is on the same Wi-Fi as the barn computer. To see it when you are away from the barn, you need a private network app; see step 8.

### 7c. Put an icon on your home screen

With an icon on the home screen, one tap shows your horse. First open the page address in the browser and tap your horse's card, so that the picture fills the screen. Then:

**iPhone (Safari).**

1. Tap the Share button (a square with an arrow pointing up). If you do not see it, tap the Page Menu button (three dots) first, then tap **Share**.
2. Scroll down the list of options, then tap **Add to Home Screen**. (If it is not in the list, scroll to the bottom, tap **Edit Actions**, and add it.)
3. The phone shows the name the icon will get (your horse's name). Leave it as it is, leave the switch **Open as Web App** as it is, and tap **Add**.

<img src="img/phone-add-to-home.png" alt="The Add to Home Screen sheet on an iPhone, with the name, the page address and the Add button" width="320">

This is what step 3 looks like on an iPhone. Here the name is Zoka and the address is the example from step 7a; yours will show your own.

**iPad (Safari).**

1. Tap the Share button (a square with an arrow pointing up).
2. Tap **View More**, then tap **Add to Home Screen**.
3. Leave the name as it is and tap **Add**.

**Android phone or tablet (Chrome).**

1. To the right of the address bar, tap **More** (three dots).
2. Tap **Install and create shortcut**, then **Create shortcut**. (Older versions of Chrome show **Add to Home screen** here instead; tap that.)
3. Leave the name as it is and tap **Add**.

An icon with the name from the last step is now on the home screen. In this picture it is the grey icon called Zoka, next to the ntfy app of step 10:

<img src="img/phone-home-icon.png" alt="The new icon on the home screen of a phone, next to the ntfy app" width="260">

Tap it: it opens the current picture of your horse, as on the right in the picture of step 7b. Your phone chooses what the icon looks like.

The icon opens the same address as before, so it works only where the page does: on the barn Wi-Fi, or anywhere if you use a private network app (step 8).

## 8. Keep the picture page to yourself

The page has no login. Anyone on the same network as the barn computer can open it and see the pictures, your horse's name and your notes. On a barn Wi-Fi shared with boarders, staff or guests, that is all of them. Nobody outside that network can; this kit does not open anything to the internet. To keep the page to yourself, do one of these:

- Run it only on a network that is yours alone (your own router, or a separate network for the camera and the barn computer), not on a shared or guest Wi-Fi.
- If you use a private network app such as Tailscale or WireGuard, start the page with `--address` and the address the barn computer has in that app at the end of the line. The page then answers only to your own devices, and you can also open it when you are away. If that address were `100.64.0.5`, the whole line would be:

```
.venv/bin/python horse-page/serve.py --address 100.64.0.5
```

- Start the page so that it answers only on the barn computer itself. The whole line is:

```
.venv/bin/python horse-page/serve.py --address 127.0.0.1
```

- Leave the picture page out. The watch and the phone messages work without it.

To change how the page runs, click in its Terminal window, hold the Control key and press C, and type the new line.

The same goes for the camera: this kit sends no picture or video anywhere, but many cameras can send pictures to their maker's own app or cloud service. This kit can neither see nor stop that. If you do not want it, turn it off in the camera's own settings, in the maker's app (cloud recording, cloud backup and motion alerts).

## 9. Have it start by itself

As set up in steps 6 and 7, the watch stops when you close its window, when the computer restarts, and after a power cut. On a Mac, one line makes the watch and the picture page start by themselves every time you log in, and start again if they ever stop.

**First stop the two programs of steps 6 and 7.** Click in each of the two Terminal windows, hold the Control key and press C. Each answers `stopped`. Otherwise two watches would run at once.

Then choose the line that matches what you chose for the picture page in step 8. The page starts the way you say here and no other way; nothing is chosen for you.

For a page that everyone on the same network may open (it has no login), type this in the Terminal window and press Return:

```
.venv/bin/python shared/autostart.py on --page all
```

If you gave the page an address in step 8, give the same address here in place of `all`. For a page that answers only on the barn computer itself, the whole line is:

```
.venv/bin/python shared/autostart.py on --page 127.0.0.1
```

If you left the page out, the whole line is:

```
.venv/bin/python shared/autostart.py on --page none
```

You should see a line that begins with `PICTURE PAGE:` and says who the page answers to, and then:

```
Done. The watch and the picture page are running now, and will start by themselves every time you log in on this Mac.
Close the terminal windows of steps 6 and 7 if they are still open: you do not need them any more.
Check with:  .venv/bin/python shared/autostart.py status
```

After that you can close both Terminal windows.

To see what is running, and who the page answers to, type this in the Terminal window and press Return:

```
.venv/bin/python shared/autostart.py status
```

To undo it, so that nothing starts by itself any more, type this in the Terminal window and press Return:

```
.venv/bin/python shared/autostart.py off
```

After you change `zoka-local/settings.json`, the watch must read the new settings. Type this in the Terminal window and press Return (without a `--page` choice it keeps the one you made before):

```
.venv/bin/python shared/autostart.py on
```

This starts the watch when someone logs in, not before. After a power cut the Mac has to turn on again and be logged in. If the Mac asks for a password after every restart, nothing is watching until you have typed it. The same holds for reaching the Mac from elsewhere: on a Mac, a private network app such as Tailscale does not start until someone logs in, so after a restart you cannot get to the computer from away until then.

What you can do about that:

- **On a Mac used only as the barn computer, turn on automatic login** (System Settings, Users & Groups). This needs FileVault turned off. What you give up: with FileVault off, anyone who carries the computer away can read what is on it, including the camera password in `settings.json` and the kept pictures. Do it only on a Mac that holds nothing else. Also set the Mac to start up after a power failure, if System Settings offers that for your model.
- **Use a small battery backup (a UPS)**, so that a short power cut does not restart the computer at all.
- **A Jetson or another Linux computer is the better choice for a barn**, because it starts without a password. The Linux lines of this guide are not yet tested.

**If you have no morning message by 8 AM, the watch is not running, or its messages are not getting through.** That is the check that does not depend on anything in the barn working. It needs the phone messages of step 10.

We have tested this on one Mac in two ways. A watch stopped by hand was running again within a minute. After a restart of the Mac, the watch and the picture page started by themselves once the password was typed at the login screen. A real power cut, and a Mac with automatic login, are not yet tested. On Linux, use a systemd service; we have not yet written or tested steps for that.

## 10. Messages on your phone

Zoka can send a short text message to your phone: a summary every morning, and an alert when a rule is met. It uses a free notification service called ntfy (https://ntfy.sh). No account is needed. Only the text of a message goes through the ntfy service; no picture does.

### 10a. Install the ntfy app

On an iPhone, get the app called **ntfy** from the App Store. On an Android phone, get it from Google Play. Open it. If the phone asks whether ntfy may send you notifications, allow it.

### 10b. Pick a topic name that is hard to guess

A topic is the name of your own message channel. There is no password: anyone who knows the name can read your messages, and can send you false ones. So the name itself is the password. Make it long, and make it something nobody could guess: a few unrelated words and numbers run together, for example:

```
barn_lantern_7392_willow_kettle_58
```

Do not use this example, and do not use your horse's name or your barn's name. Use only letters, digits and the underscore `_`, with no spaces, and at most 64 characters. Write the name down.

### 10c. Subscribe to the topic in the app

1. In the ntfy app, tap the **+** button.
2. In the field **Topic name**, type your topic name exactly.
3. Tap **Subscribe**.

A long name is easy to mistype on a phone. It helps to send the name to your phone, for example in a note or a message to yourself, and paste it into the field.

### 10d. Put the topic name in the settings

Type this in the Terminal window and press Return:

```
open -e zoka-local/settings.json
```

Find this line:

```
  "ntfy_topic": "",
```

Put your topic name between the empty quote marks. With the example name the line becomes:

```
  "ntfy_topic": "barn_lantern_7392_willow_kettle_58",
```

Save the file (hold Command and press S) and close the TextEdit window.

### 10e. Send yourself a test message

Type this in the Terminal window and press Return:

```
.venv/bin/python zoka-local/watch.py --test-message
```

You should see:

```
The test message was sent. It should appear on your phone within a few seconds. If it does not, the topic name in the ntfy app and the one in settings.json are not the same.
```

On your phone, a notification appears with the title **TEST from Zoka** and the words "This is a test message from your barn computer. If you can read it on your phone, phone alerts work."

<img src="img/phone-test-alert.png" alt="The test message in the ntfy app on a phone" width="320">

This is the test message in the ntfy app on a phone. The picture below shows the same message on the ntfy web page at the size of a phone.

![The test message as ntfy shows it](img/ntfy-test-message.png)

If it does not arrive:

- The Terminal says `No test message was sent`: the `ntfy_topic` line is still empty, or the file was not saved. Do 10d again.
- The Terminal says `could NOT be sent`: the barn computer has no internet at the moment.
- The Terminal says it was sent but the phone shows nothing: the two topic names differ. Compare them letter by letter. Also check that the phone allows notifications from ntfy.

### 10f. Start the watch again

The watch reads the settings when it starts, so it must be started again to use the topic. (If a recorded video is still on the `camera_address` line, messages that begin with TEST will now come to your phone. They mean nothing.)

- If the watch runs in a Terminal window (step 6): click in that window, hold the Control key and press C, then type the line of step 6 again.
- If the watch starts by itself (step 9), type this in the Terminal window and press Return:

```
.venv/bin/python shared/autostart.py on
```

To see that the topic is in use, type the `--check` line of step 5 again. Its last line now says `phone alerts: topic set`.

### What you will get

A summary every morning, and an alert when a rule is met. The summary comes shortly after `night_end` (07:00, unless you changed it). **If you have no morning message by 8 AM, the watch is not running, or its messages are not getting through:** go and look at the computer. (8 AM is for a `night_end` of 07:00. The message itself always names the hour: one hour after your `night_end`.)

Three things to know about messages:

- **They are not instant.** The watch reads in 10 minute pieces, so an alert reaches you up to about 12 minutes after the thing it is about, and sometimes 10 minutes later than that.
- **They need the internet.** A message that cannot be sent is kept and tried again every few minutes for 24 hours; when it arrives late it begins with the word DELAYED and the time it was written. During a power cut or an internet failure at the barn nothing can reach you, including the warning about the failure. That is what the morning message is for.
- **Check the first morning.** After the first night, check that the morning summary arrived on your phone. If messages stop getting through later, the missing morning message is how you find out.

| Alert | When |
|---|---|
| Flat | Lying flat more than 30 minutes in a row |
| Down, up and down again | Down, up and down again within 30 minutes |
| Down three times | The third lie down within 15 minutes, with a get up between each. It comes in place of the "down, up and down again" message for that lie down: one message, not two |
| The watch cannot write its files | The disk is full, or a folder cannot be written. The watch goes on, but the picture page or the record may be out of date |
| The watch is down | Nothing could be read for about 40 minutes: no pictures, a camera frozen on one picture, or pictures the model could not read |

An alert means "go and look": it could be something of concern that needs your attention. With the local model as it is today, expect false alerts, mostly "down, up and down again".

## When something is wrong

| What you see | What to try |
|---|---|
| `command not found: brew` | Step 4c: run the lines under `==> Next steps:`, or open a new Terminal window. |
| `no such file or directory` after a command | The Terminal window is not in the kit's folder. Type `cd ~/zoka-main` and press Return, then the command again. |
| `ffmpeg is not installed` | Step 4d. |
| `the page could not be started` and `Address already in use` | The picture page is already running, in another Terminal window or from step 9. You do not need to start it again. |
| `No matching distribution found for onnxruntime`, or `This kit needs Python 3.10 to 3.14` | The environment was made with a Python that is too new or too old. Type `python3.13 -m venv --clear .venv` and press Return, and then the pip line of step 4e again. |
| `settings.json is missing` | The `cp` line in step 4f. |
| `settings.json cannot be used as it is` | A quote mark or a comma was lost while editing, or a quote mark became curly (step 5). The message names the line. If you cannot find it, start again from the `cp` line in step 4f. |
| `camera address NOT set` | In step 4 this is expected. After step 5 it means the `camera_address` line still holds the example. Step 5. |
| `camera: NO picture` | The address, the user name or the password of the camera is not right. Step 5. |
| The picture page shows "Example horses" | The watch has no `zoka-local/settings.json` yet. The `cp` line in step 4f. |
| The card on the picture page says "No picture from the watch yet" in red | The watch is not running, or it started less than a minute ago. Step 6. |
| The card on the picture page says "Not watching now" | You have set hours, and it is outside them. Step 5, "The hours of the watch". |
| The card on the picture page says "Not read yet" | The watch started less than 20 minutes ago. Step 7. |
| The card says in red that nothing has been read since the watch began | The watch is running but cannot read the pictures. Look at the Terminal window of the watch, or `Library/Logs/zoka-watch.log` in your home folder. |
| The card on the picture page says "No new picture for ... minutes" in red | The camera or the watch has stopped. Look at the Terminal window of the watch; run the `--check` line of step 5 again. If the camera's IP address has changed, see the tip in step 2. |
| Alerts in the daytime while the horse is out | The local model may read an empty stall as a horse. Set the hours to when the horse is in the stall. Step 5, "The hours of the watch". |
| No morning message by 8 AM | The watch is not running, or its messages are not getting through. Is the computer on and logged in? Is the internet up at the barn? Then step 9: the `status` line, and the `on` line again. |
| A message "the watch cannot write its files" | The disk of the barn computer is full, or a folder cannot be written. Free some space; the watch goes on by itself. |
| The summary says few windows were read | Most often the camera stream is dropping; a network cable is steadier than Wi-Fi. It can also mean pictures the model could not read (a dark or blocked view). The Terminal window of the watch, or `Library/Logs/zoka-watch.log` in your home folder, says which. |
| `night_start must be on a 10 minute mark` | Step 5: use times such as `20:00` or `20:10`. |
| A message that begins with TEST | A video file is on the `camera_address` line ("No camera yet?" near the end), or it is the test message of step 10. For a real watch, put the camera's address there. |
| A message that begins with DELAYED | It could not be sent when it was written, because the internet was down at the barn. |
| The phone or tablet cannot open the picture page | It must be on the same Wi-Fi as the computer, and the Mac must have been told to **Allow** incoming connections for Python (step 7a). Seeing the page from elsewhere needs a private network of your own choosing (step 8); this kit does not open anything to the internet. |

## What this does not do

- It does not replace walking through the barn.
- It does not know what is normal for your horse.
- The local model does not report rolls yet, and without a horse finder it cannot reliably tell whether a horse has left the stall.
- It sees one picture every 10 seconds. Something that begins and ends between two pictures is not seen.
- As of this writing, it has not been proven to catch colic: every night it has been tested on was a healthy night.

## 11. Scale to four horses in four stalls

Live with one stall for a few nights first. Then one barn computer can watch four stalls. Each stall needs its own camera (steps 2 and 3), because the software reads one horse in one picture. Here is what changes, with an example for a barn with four horses called Juniper, Biscuit, Pilot and Wren.

**1. Stop what is running.** If the watch starts by itself (step 9), type this in the Terminal window and press Return:

```
.venv/bin/python shared/autostart.py off
```

If it runs in Terminal windows, stop each with Control and C.

**2. Make one settings file for each stall.** Type each of these four lines in the Terminal window, pressing Return after each:

```
cp zoka-local/settings.json zoka-local/stall1.json
```

```
cp zoka-local/settings.json zoka-local/stall2.json
```

```
cp zoka-local/settings.json zoka-local/stall3.json
```

```
cp zoka-local/settings.json zoka-local/stall4.json
```

**3. Change four lines in each file**, so that no two files share them. Open each file the way you opened the settings in step 5, for example `open -e zoka-local/stall2.json`, and check again that Smart Quotes is turned off. For stall 2, with the horse Biscuit and a camera at `192.168.1.52`, the four lines are:

```
  "horse": "Biscuit",
  "horse_id": "horse2",
  "camera_address": "rtsp://192.168.1.52:554/stream1",
  "data_folder": "run-stall2",
```

Stall 1 gets `horse1` and `run-stall1`, stall 3 gets `horse3` and `run-stall3`, stall 4 gets `horse4` and `run-stall4`, each with its own horse's name and its own camera's address. Give each camera a password of its own, and put that camera's user name and password in its own file. These files hold camera passwords: keep them on the computer and out of anything you share.

**4. Move the first settings file away,** or its horse shows on the picture page as a fifth card. Type this in the Terminal window and press Return:

```
mv zoka-local/settings.json zoka-local/settings-one-stall.txt
```

**5. Start four watches, one Terminal window for each** (Command and N opens a new window; type `cd ~/zoka-main` in each first). The line for stall 1 on a Mac is:

```
caffeinate -i .venv/bin/python zoka-local/watch.py --settings zoka-local/stall1.json
```

The lines for the other three end in `stall2.json`, `stall3.json` and `stall4.json`.

**6. Start the picture page once,** as in step 7. It finds the four settings files by itself and shows four cards.

Starting by itself (step 9) starts one watch only, so with four stalls the four windows stay open. [`four-stalls.md`](four-stalls.md) has the details: one phone topic or four, what to do when a horse changes stall, and the network for four cameras.

## What comes next

Zoka is a modular open source project, and it is meant to grow. The parts you have just set up (the camera, the pictures every 10 seconds, the rules, the picture page and the messages) are meant to stay, and later work is meant to plug into them. That could mean tracking new patterns, for example visits to the salt block or a person coming into the stall, or training the local model for new things. None of that is in the kit, none of it has a date, and we do not promise that any of it will be released. The "Next steps" section of the [research page](../research-page/index.html) says what we are working toward.

## No camera yet? Try it with a recorded night

You can try the software before you buy or mount a camera. A recorded video of my horse Chico, which comes with the kit, takes the camera's place. Do step 4 first.

### Read a recorded night at once

Type this in the Terminal window and press Return (it is one long line):

```
.venv/bin/python zoka-local/watch.py --video benchmark/chico_2026-12-17/windows/chico_2026-12-17_2*.mp4 --start "2026-12-17 21:30:00"
```

It reads 70 minutes of a real night of Chico as if it came from your camera. After a few seconds you should see lines that begin with `MESSAGE (not sent, replay)`, then about 45 lines in curly brackets (the record of the night; you do not need to read it), and at the very end:

```
 "windows_read": 7,
 "windows": 7
}
```

It worked if the last lines say `"windows_read": 7` and `"windows": 7`.

The `MESSAGE (not sent, replay)` lines are what the local model would have sent to a phone. They say `Your horse` if you have not put a name in the settings yet. Chico was fine that night. He lay down once, from 21:49 to 22:26. The local model reports several short lie downs instead of one, and messages like "down 3 times within 15 minutes, go and look now". That is the local model misreading the video, and it shows why its alerts are a prompt to look, not something to depend on. The checked answers for this night are in the `benchmark` folder.

This keeps its pictures and answers in a folder of its own, `zoka-local/run-trial/`. You can delete that folder whenever you like. The real watch uses a different folder, `zoka-local/run/`, which does not exist until the real watch starts.

### See the recorded night on the picture page

You can also run the watch and the picture page with the video in place of the camera. Do steps 5, 6 and 7 with one difference: in step 5, leave the user name and the password empty, and put this on the `camera_address` line. Copy it exactly; you do not change anything in it:

```
  "camera_address": "../benchmark/chico_2026-12-17/windows/chico_2026-12-17_21-30-00.mp4",
```

The check of step 5 then prints one more line than step 5 shows: `camera: TEST. A recorded video is standing in for the camera; messages and the horse page will be marked as a test`. Start the watch (step 6); it prints a first line that begins with `TEST:`, and its second line also says `(TEST: a recorded video, not a camera)`. Then start the picture page (step 7). On your phone you should see a black and white picture of Chico in his stall and, in a red label, the words **TEST, recorded video: Not read yet**. After 10 to 20 minutes the words change to **TEST, recorded video: Standing**, because Chico stands in this part of the video.

The picture in step 7b shows what this looks like.

Things to know about such a trial:

- It works at any time of day, whatever hours are set.
- The label on the card is red because it is marked TEST. That is not a fault.
- The card shows the name on the `horse` line of your settings, above the picture of Chico.
- The date and time in the corner of the picture are from the night the video was recorded. The time on the card is the time now.
- The kit plays the video again and again as if it were a live camera, so the picture page shows a moving picture and the readings repeat.
- So that a trial can never be taken for a real watch, the kit marks it everywhere: every message begins with the word TEST, and the horse's card on the picture page says TEST. Messages that arrive during a trial mean nothing.
- The trial keeps its pictures and answers in a folder of its own (`zoka-local/run-recorded-video/`), apart from the real watch. You can delete that folder.
- Step 9 (starting by itself) refuses to run while a video file is on the `camera_address` line.
- Sound in a video is never read or kept.

A video of your own horse works the same way: put its full path between the quote marks. To get the full path of a file on a Mac, type nothing in the Terminal window and drag the file into it: the path appears, and you can copy it from there. Or hold the Option key, right click the file in the Finder, and choose **Copy ... as Pathname**. If the path in the Terminal shows a `\` before a space, leave the `\` out between the quote marks.

When your camera is mounted, put its address on the same line (step 5) and start the watch again. The real watch starts clean: nothing from the trial is carried over.

## Optional: the paid upgrade

Everything above is free and stays on your property. `../video-model/` is a different way to read the same pictures: it sends them to a commercial video model. You do not need it.

It read our checked nights closely, with one known kind of mistake: a standing horse in a blanket is sometimes read as lying (9 times that we know of; none led to an alert; the kit now asks a second time about a recording read as lying from start to end). It costs about 4 to 6 US dollars for one horse for one night, a little more on a night with much lying down, and one small picture every 10 seconds leaves your property. It needs internet at the barn, and a slow provider or a slow connection can delay its alerts. When its spending limit stops a night, the summary says that few windows were read. You need your own account and your own key with the provider, which is currently OpenAI. It does not start by itself after a restart. It keeps hours of its own (20:00 to 07:00 unless you change them), because every 10 minutes it reads costs money. You run one or the other on a camera, not both.

Read `../video-model/README.md` before you decide.
