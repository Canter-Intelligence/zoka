#!/usr/bin/env python3
"""export_onnx.py: how the weight files in this folder were made. You do not need to run this to use Zoka.

Copyright 2026 Canter Intelligence LLC. License: AGPL-3.0-only, like everything in this folder (see LICENSE here).
It calls the Ultralytics software, which is AGPL-3.0.

It turns a training checkpoint into an ONNX file that holds the network and nothing else. A training checkpoint
is a Python pickle: it can hold the folder paths of the computer it was trained on and it needs the training
software to open. The ONNX file needs only ONNX Runtime.

  python3 export_onnx.py CHECKPOINT.pt OUT.onnx --kind posture|detector

Needs (on the exporting computer only): ultralytics, onnx. After the export the file is opened again and every
metadata entry is removed except the class names and the picture size.
"""
import argparse, json, os, shutil, sys, tempfile
from pathlib import Path

os.environ.setdefault("YOLO_AUTOINSTALL", "false")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint"); ap.add_argument("out"); ap.add_argument("--kind", required=True, choices=["posture", "detector"])
    a = ap.parse_args()
    import onnx
    from ultralytics import YOLO
    tmp = Path(tempfile.mkdtemp())
    try:
        src = tmp / "model.pt"; shutil.copy(a.checkpoint, src)          # the export writes beside its input
        m = YOLO(str(src))
        size = 224 if a.kind == "posture" else 640
        kw = dict(format="onnx", imgsz=size, opset=17, simplify=False, dynamic=False, device="cpu")
        if a.kind == "detector": kw["nms"] = True                       # boxes come out already filtered: x1, y1, x2, y2, score, class
        made = Path(m.export(**kw))
        g = onnx.load(str(made))
        names = {int(k): v for k, v in m.names.items()}
        del g.metadata_props[:]
        g.doc_string = ""; g.producer_name = "zoka"; g.producer_version = ""; g.graph.doc_string = ""; g.graph.name = "zoka_" + a.kind
        for n in g.graph.node: n.doc_string = ""
        for k, v in (("names", json.dumps(names)), ("imgsz", str(size)), ("kind", a.kind)):
            p = g.metadata_props.add(); p.key, p.value = k, v
        onnx.checker.check_model(g)
        onnx.save(g, a.out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("wrote", a.out, os.path.getsize(a.out), "bytes; names", names)


if __name__ == "__main__":
    sys.exit(main())
