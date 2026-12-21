#!/usr/bin/env python3
"""ask.py: one 10 minute window video to the commercial video model, one answer back.

  python3 ask.py VIDEO.mp4 --start "2026-01-10 21:30:00"        sends one video and prints the answer and the cost
  python3 ask.py --selftest                                     no key and no network needed; nothing is sent

What happens to your video: it is uploaded to the provider, read there by the provider's video reading tool, and
deleted there as soon as the answer is saved. The delete is checked. Each request stands alone: the model is told the
start time of the recording and nothing else.

The provider and the model are settings: "provider" and "model" in settings.json (settings.example.json shows the
ones we use). Your key is read from the environment variable named for the provider in PROVIDERS below. It is never
printed and never written to a file.

To use another model of the same provider, change "model" in the settings and add its prices to PRICES. To use
another provider, add it to PROVIDERS; if it does not take the same three calls, ask() below is the one function to
rewrite. The three calls are written from the provider's public guide for video understanding: upload with the Files
API, purpose "user_data"; a Responses API request with the "video_read" tool run on the provider's servers and an
"input_video_reference" item; then DELETE on the file. Uses only the Python standard library.
"""
import argparse, json, os, re, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each provider this file can talk to: where its API is, and the environment variable that holds your key.
PROVIDERS = {"openai": {"api": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY"}}
# The provider's published prices for each model in US dollars per 1 million tokens, as read in December 2026.
# Check the provider's price page: prices change. Above 272,000 input tokens the long rates apply to the whole request.
PRICES = {"gpt-6.3-astra": {"short": {"in": 8.00, "cached": 0.40, "out": 40.00}, "long": {"in": 16.00, "cached": 0.40, "out": 60.00}}}
LONG_FROM = 272_000
RATE = "The video holds one frame every 10 seconds. Each frame shows its clock time in the top left corner."


def prompt_for(start, timezone="local time"):
    return (HERE / "prompt.txt").read_text().replace("{start}", start).replace("{timezone}", timezone).strip()


def config(settings):
    """{"provider", "model", "api", "key_env"} from the settings. The provider and the model are named there and nowhere else."""
    prov, model = str(settings.get("provider", "")).strip().lower(), str(settings.get("model", "")).strip()
    if not prov or not model: sys.exit('the settings need "provider" and "model": copy the two lines from settings.example.json')
    if prov not in PROVIDERS: sys.exit(f'provider "{prov}" is not known to ask.py; known: ' + ", ".join(sorted(PROVIDERS)) + " (see the top of ask.py to add one)")
    return {"provider": prov, "model": model, "api": os.environ.get("ZOKA_API_BASE", PROVIDERS[prov]["api"]), "key_env": PROVIDERS[prov]["key_env"]}


def read_settings(path=None):
    """For ask.py run by hand: the settings file named, or settings.json beside this file, or settings.example.json."""
    p = Path(path) if path else next((f for f in (HERE / "settings.json", HERE / "settings.example.json") if f.exists()), None)
    if p is None or not p.exists(): sys.exit("no settings file found: copy settings.example.json to settings.json (see README.md)")
    return json.loads(p.read_text(encoding="utf-8"))


def cost(usage, model):
    """US dollars from the usage block of the response, or (None, why) when it cannot be worked out."""
    if model not in PRICES: return None, f"no prices are written in ask.py for the model {model}"
    if not usage: return None, "no usage block in the response"
    tin, tout = usage.get("input_tokens"), usage.get("output_tokens")
    if tin is None or tout is None: return None, "usage fields not as expected: " + ", ".join(sorted(usage))
    cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0) or 0
    r = PRICES[model]["long" if tin > LONG_FROM else "short"]
    return round(((tin - cached) * r["in"] + cached * r["cached"] + tout * r["out"]) / 1e6, 4), None


def answer_json(text):
    """The JSON object inside the model's text (it may be wrapped in a code fence), or None."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m: return None
    try: return json.loads(m.group(0))
    except json.JSONDecodeError: return None


def output_text(resp):
    return "\n".join(c["text"] for item in resp.get("output", []) for c in (item.get("content") or []) if c.get("type") in ("output_text", "text") and c.get("text"))


def _call(method, url, key, body=None, ctype=None, timeout=600):
    """(HTTP status, parsed JSON or {}). Network failures come back as status 0."""
    h = {"Authorization": "Bearer " + key}
    if ctype: h["Content-Type"] = ctype
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method=method, headers=h), timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except ValueError: return e.code, {}
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
        return 0, {"error": type(e).__name__}


def ask(video, start, key, cfg, timezone="local time"):
    """Send one window video. cfg comes from config(). Returns {"http", "answer" (dict or None), "cost_usd", "cost_note",
    "seconds", "deleted", "gone_after_delete", "problem"}. The uploaded file is deleted whatever happens after the upload."""
    API, MODEL = cfg["api"], cfg["model"]
    video = Path(video); t0 = time.time(); out = {"model": MODEL, "start": start, "answer": None, "cost_usd": None, "cost_note": None, "deleted": None, "gone_after_delete": None, "problem": None}
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"purpose\"\r\n\r\nuser_data\r\n--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{video.name}\"\r\n"
            f"Content-Type: video/mp4\r\n\r\n").encode() + video.read_bytes() + f"\r\n--{b}--\r\n".encode()
    st, up = _call("POST", f"{API}/files", key, body, f"multipart/form-data; boundary={b}")
    if st != 200 or not up.get("id"):
        out.update(http=st, problem=f"the upload failed (HTTP {st})"); return out
    fid = up["id"]
    try:
        req = {"model": MODEL, "tools": [{"type": "video_read", "execution": "server"}],
               "input": [{"role": "user", "content": [{"type": "input_video_reference", "execution": "server", "file_id": fid},
                                                      {"type": "input_text", "text": prompt_for(start, timezone)}]}]}
        st, resp = _call("POST", f"{API}/responses", key, json.dumps(req).encode(), "application/json", timeout=1800)
        out["http"] = st
        out["cost_usd"], out["cost_note"] = cost(resp.get("usage"), MODEL)
        out["answer"] = answer_json(output_text(resp)) if st == 200 else None
        if st != 200: out["problem"] = f"the provider answered HTTP {st}"
        elif out["answer"] is None: out["problem"] = "the answer held no JSON"
    finally:
        st, d = _call("DELETE", f"{API}/files/{fid}", key, timeout=60); out["deleted"] = st == 200 and d.get("deleted") is True
        st, _ = _call("GET", f"{API}/files/{fid}", key, timeout=60); out["gone_after_delete"] = st == 404
        out["seconds"] = round(time.time() - t0, 1)
    return out


def selftest():
    """Everything except the provider: a stand in server on this computer plays the provider's three calls."""
    import http.server, tempfile, threading
    ok = True
    def check(name, c):
        nonlocal ok; print(("PASS " if c else "FAIL ") + name); ok = ok and bool(c)
    example = json.loads((HERE / "settings.example.json").read_text()); cfg = config(example); MODEL = cfg["model"]
    check("settings.example.json names a provider and a model, and ask.py knows the provider and the model's prices", cfg["provider"] in PROVIDERS and MODEL in PRICES and cfg["key_env"] == PROVIDERS[cfg["provider"]]["key_env"])
    check("the model comes from the settings: another name in the settings is the name that is used", config({"provider": cfg["provider"], "model": "another-model"})["model"] == "another-model")
    check("cost: 100,000 tokens in and 2,000 out is 0.88 dollars", cost({"input_tokens": 100_000, "output_tokens": 2_000}, MODEL)[0] == 0.88)
    check("cost: cached input at the cached rate", cost({"input_tokens": 100_000, "output_tokens": 0, "input_tokens_details": {"cached_tokens": 100_000}}, MODEL)[0] == 0.04)
    check("cost: long rates above 272,000 input tokens", cost({"input_tokens": 300_000, "output_tokens": 1_000}, MODEL)[0] == 4.86)
    check("cost: an unknown usage shape is reported, not guessed", cost({"prompt_tokens": 5}, MODEL)[0] is None)
    check("cost: a model with no prices written is reported, not guessed", cost({"input_tokens": 5, "output_tokens": 5}, "another-model")[0] is None)
    check("JSON found inside a code fence", answer_json('```json\n{"start_posture": "standing"}\n```') == {"start_posture": "standing"})
    check("no JSON gives None", answer_json("I cannot tell.") is None)
    p = prompt_for("2026-01-10 21:30:00", "US Pacific time")
    check("the prompt holds the start time and the time zone, and no left over marks", "2026-01-10 21:30:00 (US Pacific time)" in p and "{" + "start" not in p and "{timezone" not in p)
    seen = {"files": set(), "calls": [], "auth": set(), "fail": False}
    want = {"start_posture": "standing", "end_posture": "lying_sternal", "events": [{"kind": "lie_down", "time": "21:34:00", "confidence": 0.9, "note": ""}], "flat_stretches": [], "skipped": [], "cannot_tell": []}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, obj):
            b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def _body(self): return self.rfile.read(int(self.headers.get("Content-Length") or 0))
        def do_POST(self):
            body = self._body(); seen["calls"].append("POST " + self.path); seen["auth"].add(self.headers.get("Authorization"))
            if self.path == "/v1/files":
                seen["upload_ok"] = b"user_data" in body and b"video/mp4" in body and b"NOT-A-REAL-VIDEO" in body
                seen["files"].add("file-test1"); return self._send(200, {"id": "file-test1"})
            if seen["fail"]: return self._send(503, {"error": {"message": "unavailable"}})
            j = json.loads(body); c = j["input"][0]["content"]
            seen["request_ok"] = j["model"] == MODEL and j["tools"] == [{"type": "video_read", "execution": "server"}] and c[0] == {"type": "input_video_reference", "execution": "server", "file_id": "file-test1"} and "21:30:00" in c[1]["text"]
            self._send(200, {"output": [{"type": "message", "content": [{"type": "output_text", "text": "```json\n" + json.dumps(want) + "\n```"}]}], "usage": {"input_tokens": 9949, "output_tokens": 625}})
        def do_DELETE(self):
            seen["calls"].append("DELETE " + self.path); fid = self.path.rsplit("/", 1)[1]; had = fid in seen["files"]; seen["files"].discard(fid); self._send(200 if had else 404, {"deleted": had})
        def do_GET(self):
            seen["calls"].append("GET " + self.path); self._send(200 if self.path.rsplit("/", 1)[1] in seen["files"] else 404, {})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    cfg = dict(cfg, api=f"http://127.0.0.1:{srv.server_address[1]}/v1")
    td = Path(tempfile.mkdtemp()); v = td / "window.mp4"; v.write_bytes(b"NOT-A-REAL-VIDEO")
    try:
        r = ask(v, "2026-01-10 21:30:00", "test-key-not-real", cfg)
        check("stand in provider: the upload carries the video and the purpose", seen.get("upload_ok") is True)
        check("stand in provider: the request names the model, the video reading tool and the uploaded file", seen.get("request_ok") is True)
        check("stand in provider: the answer comes back as the JSON the model wrote", r["answer"] == want and r["http"] == 200 and r["problem"] is None)
        check("stand in provider: cost from the usage block (9,949 in, 625 out is 0.1046 dollars)", r["cost_usd"] == 0.1046)
        check("stand in provider: the uploaded file is deleted and the delete is checked", r["deleted"] is True and r["gone_after_delete"] is True and not seen["files"])
        seen["fail"] = True
        r = ask(v, "2026-01-10 21:30:00", "test-key-not-real", cfg)
        check("stand in provider answers 503: no answer, the problem is named, and the file is still deleted", r["answer"] is None and "503" in r["problem"] and r["deleted"] is True and not seen["files"])
    finally:
        srv.shutdown(); v.unlink(); td.rmdir()
    print("SELFTEST " + ("PASS" if ok else "FAIL")); return 0 if ok else 1


def main():
    if "--selftest" in sys.argv: return selftest()
    ap = argparse.ArgumentParser(description="Send one 10 minute window video to the video model.")
    ap.add_argument("video"); ap.add_argument("--start", required=True, help='clock time of the first frame, "YYYY-MM-DD HH:MM:SS"'); ap.add_argument("--timezone", default="local time")
    ap.add_argument("--settings", help="the settings file that names the provider and the model (default: settings.json beside this file)")
    a = ap.parse_args()
    cfg = config(read_settings(a.settings)); key = os.environ.get(cfg["key_env"], "").strip()
    if not key: sys.exit(f"set the environment variable {cfg['key_env']} to your own key first (see README.md)")
    r = ask(a.video, a.start, key, cfg, a.timezone)
    print(json.dumps(r, indent=1)); return 0 if r["answer"] else 1


if __name__ == "__main__":
    sys.exit(main())
