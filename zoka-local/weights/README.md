# Posture model weights

Copyright 2026 Canter Intelligence LLC. Licensed under the GNU Affero General Public License, version 3 only (AGPL-3.0-only).

`zoka_posture.onnx` is the Zoka posture model: a small picture classifier that looks at one picture of a horse seen
from above and answers standing, lying on the chest (sternal) or lying flat.

**These weights are under the GNU Affero General Public License 3.0 (AGPL-3.0).** The full text is in `LICENSE` in
this folder. Everything else in this kit is under other licenses (see `../../LICENSES.md`); this folder is kept apart
for that reason.

Why AGPL-3.0: the model was trained with the Ultralytics YOLO software, which is AGPL-3.0, starting from that
project's published ImageNet weights. Ultralytics states that models trained with its software carry the same license.
If you build these weights into a product or a network service you must meet the AGPL-3.0 terms, or buy a license from
Ultralytics.

| | |
|---|---|
| Kind | YOLOv8s classification model, three classes |
| Classes | 0 `lying_flat`, 1 `lying_sternal`, 2 `standing` |
| Input | One picture, 224 by 224 pixels, RGB, values 0 to 1. The horse is cut out first with 8 percent of room around it, the short side is scaled to 224, and the centre is kept. `../reader.py` does this. |
| Output | Three numbers that add up to 1 |
| Format | ONNX, opset 17. Runs with ONNX Runtime; the Ultralytics software is not needed to use it. |
| Trained on | Pictures of horses in stalls at one barn, seen from above, day and night. The pictures are not part of this kit. |
| Version | The one our research site ran in December 2026 |
| SHA-256 | `4ba823056436a27663b7a857add23655995ec319379b86786e8702b6338301d3` |

## What it can and cannot do

- It reads one cut out picture of a horse. It does not find the horse in the stall. A horse finder has to do that
  first, and **this kit does not hold one** (see `../README.md`).
- It has only seen the stalls of one barn. Expect it to be worse in yours.
- It often changes between "on the chest" and "flat" from one picture to the next while the horse has not moved.
- It is a research model, not a medical device.

## How the file was made

`export_onnx.py` turns a training checkpoint into this file. It needs the Ultralytics software, so it is for people
who train their own model, not for using this one. The export keeps only the class names, the picture size and the
kind of model; the training computer's folder names that a checkpoint carries are left out.

We checked the export against the checkpoint it came from on 688 cut out pictures of the benchmark night: the same
answer on every one, and no difference in confidence to four decimal places.
