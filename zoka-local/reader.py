#!/usr/bin/env python3
"""reader.py: from one picture of a stall to one word: standing, lying_sternal, lying_flat or not_found.

Two steps, both run on your own computer with ONNX Runtime (no cloud, no account):
  1. a horse finder draws a box around the horse (a detector file that knows the view from above);
  2. the posture model looks at that box and says standing, lying on the chest (sternal) or lying flat.

  python3 reader.py PICTURE.jpg --posture weights/zoka_posture.onnx --finder PATH_TO_FINDER.onnx

Without --finder the posture model is given the whole picture. That is much weaker; see README.md.
Needs: onnxruntime, numpy, pillow.
"""
import json, sys
import numpy as np
from PIL import Image

PAD = 0.08            # the box is widened by 8 percent on each side before the posture model sees it
FINDER_MIN = 0.30     # a box below this score is not counted as a horse


def _session(path):
    import onnxruntime as ort
    s = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    meta = s.get_modelmeta().custom_metadata_map
    names = {int(k): v for k, v in json.loads(meta.get("names", "{}")).items()}
    return s, names, int(meta.get("imgsz", "0") or 0)


class Reader:
    def __init__(self, posture_path, finder_path=None):
        self.posture, self.names, self.size = _session(posture_path)
        self.size = self.size or 224
        self.finder = self.fsize = None
        if finder_path:
            self.finder, _, self.fsize = _session(finder_path)
            self.fsize = self.fsize or 640

    def find(self, im):
        """The best horse box in the picture as (x1, y1, x2, y2, score), or None."""
        s = self.fsize; w, h = im.size; r = min(s / w, s / h)
        nw, nh = round(w * r), round(h * r); dx, dy = (s - nw) // 2, (s - nh) // 2
        canvas = Image.new("RGB", (s, s), (114, 114, 114)); canvas.paste(im.resize((nw, nh), Image.BILINEAR), (dx, dy))
        x = np.asarray(canvas, dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
        out = self.finder.run(None, {self.finder.get_inputs()[0].name: x})[0][0]      # rows: x1, y1, x2, y2, score, class
        out = out[out[:, 4] >= FINDER_MIN]
        if not len(out): return None
        b = out[out[:, 4].argmax()]
        x1, y1, x2, y2 = (b[0] - dx) / r, (b[1] - dy) / r, (b[2] - dx) / r, (b[3] - dy) / r
        return max(0.0, float(x1)), max(0.0, float(y1)), min(float(w), float(x2)), min(float(h), float(y2)), float(b[4])

    def posture_of(self, crop):
        """(word, confidence) for a picture that shows the horse and little else."""
        s = self.size; w, h = crop.size                      # the short side becomes 224, then the middle 224 x 224 is cut
        nw, nh = (s, int(s * h / w)) if w <= h else (int(s * w / h), s)
        im = crop.resize((nw, nh), Image.BILINEAR)
        l, t = int(round((nw - s) / 2.0)), int(round((nh - s) / 2.0))
        x = np.asarray(im.crop((l, t, l + s, t + s)), dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
        p = self.posture.run(None, {self.posture.get_inputs()[0].name: x})[0][0]
        k = int(p.argmax())
        return self.names.get(k, str(k)), float(p[k])

    def read(self, im):
        """One picture (a PIL image). Returns {"posture", "confidence", "box"}; posture is not_found when a finder is
        in use and it sees no horse."""
        im = im.convert("RGB")
        if self.finder is None:
            word, conf = self.posture_of(im)
            return {"posture": word, "confidence": round(conf, 3), "box": None}
        b = self.find(im)
        if b is None: return {"posture": "not_found", "confidence": 0.0, "box": None}
        x1, y1, x2, y2, score = b; pw, ph = PAD * (x2 - x1), PAD * (y2 - y1)
        crop = im.crop((max(0, x1 - pw), max(0, y1 - ph), min(im.width, x2 + pw), min(im.height, y2 + ph)))
        if crop.width < 8 or crop.height < 8: return {"posture": "not_found", "confidence": 0.0, "box": None}
        word, conf = self.posture_of(crop)
        return {"posture": word, "confidence": round(conf, 3), "box": [round(v) for v in (x1, y1, x2, y2)], "finder_score": round(score, 3)}


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Read the posture in one picture.")
    ap.add_argument("picture"); ap.add_argument("--posture", default="weights/zoka_posture.onnx"); ap.add_argument("--finder")
    a = ap.parse_args()
    print(json.dumps(Reader(a.posture, a.finder).read(Image.open(a.picture))))


if __name__ == "__main__":
    sys.exit(main())
