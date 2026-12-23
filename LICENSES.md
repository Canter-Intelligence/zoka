# Licenses

Copyright 2026 Canter Intelligence LLC

DRAFT. Each line is to be checked against its source before release.

## What is in this kit

| Part | License | Note |
|---|---|---|
| Our code (`zoka-local/` except `weights/`, `shared/`, `video-model/`, `horse-page/`, `benchmark/score.py`) | Apache License 2.0 | Full text in `LICENSE`. |
| Guides, results and the research write up, with the four pictures and the one short video on the research page | Creative Commons Attribution 4.0 (CC BY 4.0) | The pictures in `guides/img/` are drawings of a Terminal window that hold the kit's real output, two phone views of the picture page showing benchmark night one, one view of a test message on the web page of ntfy, and three cut down phone screenshots (the Add to Home Screen sheet of an iPhone, the icon on a home screen, and the test message in the ntfy app); the designs of the ntfy page and app belong to the ntfy project, and the designs of the iPhone screens to Apple. Three of the four pictures are from benchmark night one. The fourth (`research-page/img/chico-rolling.jpg`) is one picture of the same horse, Chico, from the same stall camera in October 2026; it is the only picture in this kit from outside the benchmark nights. The video (`research-page/img/chico-getting-up.mp4`, with its still picture `chico-getting-up.jpg`) is 16 seconds of the same horse, Chico, from the same stall camera on October 30 2026, without sound; it is the only video in this kit from outside the benchmark nights. All of them are published by the horse's owner; no person is in view. |
| Everything in `zoka-local/weights/`: the posture model weights (`zoka_posture.onnx`), the training checkpoint they were made from (`zoka_posture_checkpoint.pt`), and `export_onnx.py` | GNU Affero General Public License, version 3 only (AGPL-3.0-only) | Trained with the Ultralytics YOLO software, which is AGPL-3.0. Ultralytics states that models trained with it carry the same license. Anyone who builds these weights into a product or a network service must meet the AGPL-3.0 terms or buy a license from Ultralytics. Kept in their own folder for that reason, with the full text in `zoka-local/weights/LICENSE`. The ONNX file runs without the Ultralytics software. The checkpoint is the form in which the weights are changed (trained further), so it is published with them as the preferred form for modification. `export_onnx.py`, which turns the checkpoint into the ONNX file, is under the same license as the rest of the folder; it calls the Ultralytics software and the `onnx` package. |
| Benchmark video and checked answers (`benchmark/`, except `score.py`) | Creative Commons Attribution 4.0 (CC BY 4.0) | Pictures of one horse with no person in view and no sound, published by the horse's owner. |

## What this kit depends on but does not include

| Software or service | License or terms | Why it is not included |
|---|---|---|
| ONNX Runtime (runs the posture weights) | MIT | Installed by you; named in `zoka-local/requirements.txt`. |
| NumPy | BSD 3-Clause | Installed by you; named in `zoka-local/requirements.txt`. |
| Pillow | MIT-CMU (the HPND license) | Installed by you; named in `zoka-local/requirements.txt`. |
| Ultralytics YOLO | AGPL-3.0 | Not needed to run the watch. Needed only for `export_onnx.py` and to open or train further from the checkpoint. |
| ONNX (the `onnx` Python package) | Apache 2.0 | Not needed to run the watch. Needed only for `export_onnx.py`. |
| PyTorch | BSD 3-Clause | Not needed to run the watch. Needed only to open the checkpoint; it comes with the Ultralytics software. |
| NVIDIA JetPack, CUDA and TensorRT (Jetson computers) | NVIDIA proprietary licenses | Not needed by this kit as it stands. May be used, may not be redistributed by us. |
| FFmpeg | LGPL 2.1 or later, or GPL, depending on how it was built | Installed by you. The build you install decides the license. |
| Python | Python Software Foundation License | Installed by you. `video-model/` and `horse-page/` use nothing beyond Python itself and the two shared programs. |
| OpenAI GPT-6.3 Astra (optional upgrade only) | A paid commercial service under the provider's terms of use | This kit holds only our prompt, settings and programs. The optional upgrade does not work without it: you need your own account and you pay the provider for every request, and your pictures go to the provider. |
| ntfy (phone messages) | The ntfy software is Apache 2.0 and GPL 2.0; the public ntfy.sh service has its own terms | Optional. No account is needed. Only the text of a message goes through it. |

## What is deliberately left out

- The horse finder (detector) used at our research site. It was also trained with Ultralytics software and on a public dataset whose terms we have not finished checking. Version 1 of this kit ships without it; the check of those terms is a later item. Without a horse finder the local path is much weaker; `zoka-local/README.md` gives the numbers.
- Any model weights from NVIDIA's model catalog. Their license does not allow us to pass them on.
- All video, pictures and recordings from the research site, except the benchmark nights of one horse and the one October picture and the one October video on the research page named above.
- The pictures the posture model was trained on.
