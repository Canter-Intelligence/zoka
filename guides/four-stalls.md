# Four stalls on one computer

Do `one-stall.md` first, for one horse, and live with it for a few nights. This guide only says what changes.

**Not yet tested.** We have run one stall with this kit's software. Four at once is the same program started four
times, and it is light enough (reading one picture takes a few hundredths of a second on a recent Mac), but we have
not yet run it for a night. This guide will say so when we have.

## What changes

**Four cameras, one for each stall.** One camera cannot watch two stalls: the software reads one horse in one
picture.

**Four settings files.** In `zoka-local/`, make one for each stall:

```
cp zoka-local/settings.json zoka-local/stall1.json
cp zoka-local/settings.json zoka-local/stall2.json
cp zoka-local/settings.json zoka-local/stall3.json
cp zoka-local/settings.json zoka-local/stall4.json
```

In each file change four lines so that no two files share them:

| Line | Example for stall 2 |
|---|---|
| `horse` | The name of the horse in that stall |
| `horse_id` | `horse2` |
| `camera_address` | That stall's camera |
| `data_folder` | `run-stall2` |

The names `stall1.json` to `stall4.json` hold camera passwords. Keep them on the computer and out of anything you
share. Give each camera a password of its own, and put that camera's user name and password in its own file.

No two files may share a `horse_id`: the picture page shows only the first horse with an id and says in its window
that it left the other off.

**Four watches.** One terminal window for each:

```
.venv/bin/python zoka-local/watch.py --settings zoka-local/stall1.json
.venv/bin/python zoka-local/watch.py --settings zoka-local/stall2.json
.venv/bin/python zoka-local/watch.py --settings zoka-local/stall3.json
.venv/bin/python zoka-local/watch.py --settings zoka-local/stall4.json
```

On a Mac, type `caffeinate -i` and a space in front of each line, so the computer does not go to sleep. If you set
up step 8 of the one stall guide (starting by itself), turn it off first with `.venv/bin/python shared/autostart.py
off`: it starts one watch from `zoka-local/settings.json`, which would run beside these four. Then move
`zoka-local/settings.json` out of that folder or delete it, or its horse shows on the picture page as a fifth card.

**One picture page.** Start `horse-page/serve.py` once. It finds the four settings files by itself and shows the
four horses; there is nothing to list by hand.

**One phone topic or four.** With the same `ntfy_topic` in all four files, every message arrives in one place and
names the horse. Use different topics if different people look after different horses.

## When a horse changes stall

The watch follows the camera, not the horse. When a horse moves, change `horse` in that stall's settings file and
restart that watch, or the morning summary will carry the wrong name. The kept nights stay in that stall's
`data_folder`: they are the stall's history, not the horse's.

## If you use the optional upgrade

The cost is for each horse: four horses are four times about 4 to 6 US dollars a night. The spending limit in each
settings file is also for each horse.

## The network

Four cameras on Wi-Fi often drop pictures. Network cable to each camera is steadier, and a switch that powers the
cameras through the cable (PoE) saves four power supplies.
