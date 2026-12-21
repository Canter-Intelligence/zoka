# Licenses

Copyright 2026 Canter Intelligence LLC

DRAFT. Each line is to be checked against its source before release.

## What is in this kit

| Part | License | Note |
|---|---|---|
| Our code (`zoka-local/` except `weights/`, `shared/`, `video-model/`, `horse-page/`, `benchmark/score.py`) | Apache License 2.0 | Full text in `LICENSE`. |
| Guides, results and the research write up | Creative Commons Attribution 4.0 (CC BY 4.0) | |
| Posture model weights (`zoka-local/weights/`) | GNU Affero General Public License 3.0 (AGPL-3.0) | Trained with the Ultralytics YOLO software, which is AGPL-3.0. Ultralytics states that models trained with it carry the same license. Anyone who builds these weights into a product or a network service must meet the AGPL-3.0 terms or buy a license from Ultralytics. Kept in their own folder for that reason, with the full text in `zoka-local/weights/LICENSE`. The file is in ONNX form and runs without the Ultralytics software. `zoka-local/weights/export_onnx.py`, which made it, calls the Ultralytics software and is for people who train their own model. |
| Benchmark video and checked answers (`benchmark/`, except `score.py`) | Creative Commons Attribution 4.0 (CC BY 4.0) | Pictures of one horse with no person in view and no sound, published by the horse's owner. |

## What this kit depends on but does not include

| Software or service | License or terms | Why it is not included |
|---|---|---|
| ONNX Runtime (runs the posture weights) | MIT | Installed by you; named in `zoka-local/requirements.txt`. |
| NumPy | BSD 3-Clause | Installed by you; named in `zoka-local/requirements.txt`. |
| Pillow | MIT-CMU (the HPND license) | Installed by you; named in `zoka-local/requirements.txt`. |
| Ultralytics YOLO | AGPL-3.0 | Not needed to run anything in this kit. Needed only for `export_onnx.py`. |
| NVIDIA JetPack, CUDA and TensorRT (Jetson computers) | NVIDIA proprietary licenses | Not needed by this kit as it stands. May be used, may not be redistributed by us. |
| FFmpeg | LGPL 2.1 or later, or GPL, depending on how it was built | Installed by you. The build you install decides the license. |
| Python | Python Software Foundation License | Installed by you. `video-model/` and `horse-page/` use nothing beyond Python itself and the two shared programs. |
| OpenAI GPT-6.3 Astra (optional upgrade only) | A paid commercial service under the provider's terms of use | This kit holds only our prompt and settings. You need your own account, and your pictures go to the provider. |
| ntfy (phone messages) | The ntfy software is Apache 2.0 and GPL 2.0; the public ntfy.sh service has its own terms | Optional. No account is needed. Only the text of a message goes through it. |

## What is deliberately left out

- The horse finder (detector) used at our research site. It was also trained with Ultralytics software and on a public dataset whose terms we have not finished checking. Version 1 of this kit ships without it; the check of those terms is a later item. Without a horse finder the local path is much weaker; `zoka-local/README.md` gives the numbers.
- Any model weights from NVIDIA's model catalog. Their license does not allow us to pass them on.
- All video, pictures and recordings from the research site, except the benchmark nights of one horse.
- The pictures the posture model was trained on.
