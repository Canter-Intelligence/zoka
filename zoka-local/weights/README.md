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
| Version | Trained on November 19 2026; live at our research site from November 21 2026 into December. On our autumn test set of 185 cut out pictures it correctly identified standing or lying on 180 (the version before it, of November 6, on 184). |
| SHA-256 of `zoka_posture.onnx` | `4ba823056436a27663b7a857add23655995ec319379b86786e8702b6338301d3` |
| SHA-256 of `zoka_posture_checkpoint.pt` | `18012b61fcf294527c679847a98e7fc00749be50687c1152c2ec13cbf027f36e` |

## What it can and cannot do

- It reads one cut out picture of a horse. It does not find the horse in the stall. A horse finder has to do that
  first, and **this kit does not hold one** (see `../README.md`).
- It has only seen the stalls of one barn. Expect it to be worse in yours.
- It often changes between "on the chest" and "flat" from one picture to the next while the horse has not moved.
- It is a research model, not a medical device.

## The checkpoint, and how the ONNX file was made

`zoka_posture_checkpoint.pt` is the training checkpoint the ONNX file was made from. You do not need it to run the
watch. It is here because it is the form in which the model is changed: to train it further on your own pictures you
start from this file, with the Ultralytics software. That makes it the preferred form for modification, and it is
under the same license as the ONNX file, AGPL-3.0-only.

The checkpoint is the original with its stored training settings cleaned: the folder paths of the training computer,
the location of the training pictures, the name of the training run and the address of our private code repository
were rewritten or removed. The network itself is untouched. The training pictures are not part of this kit.

**A checkpoint is a Python pickle file: opening one runs code.** Open this one only if its SHA-256 matches the line
above, and never open a `.pt` file from a source you do not trust. The ONNX file is plain data and has no such risk.

`export_onnx.py` turns a checkpoint into the ONNX file. It needs the Ultralytics software and the `onnx` package, so
it is for people who train their own model, not for using this one. It is under AGPL-3.0-only like the rest of this
folder. The export keeps only the class names, the picture size and the kind of model.

We checked the cleaned checkpoint against the ONNX file on Dec 21 2026, on 2,340 pictures made from the 780 pictures
of benchmark night one (each whole picture as the kit reads it, and two parts cut out of it): the same answer on
every one, and no difference in any of the three numbers beyond the fifth decimal place. An earlier check of the
export, on 688 cut out pictures of that night, gave the same result.
