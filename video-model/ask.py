#!/usr/bin/env python3
"""ask.py: one 10 minute window video to the commercial video model, one answer back.

  python3 ask.py VIDEO.mp4 --start "2026-01-10 21:30:00"        sends the first 10 minutes of one video and prints the
                                                                answer and the cost
  python3 ask.py --selftest                                     no key and no network needed; nothing is sent

What happens to your video: it is uploaded to the provider, read there by the provider's video reading tool, and
deleted there as soon as the answer has come back, before anything else is done with the answer. The delete is
checked. An upload that could not be deleted, on any try, is said out loud, written to undeleted_uploads.json in the
watch's run folder, and tried again before every later window, on later nights too.
Each request stands alone: the model is told the start time of the recording and nothing else.

The command by hand does to your video what the night watch does: one picture every 10 seconds, 768 by 432 pixels,
60 pictures, the clock printed on each, no sound track, nothing else of the file (no title, no place, no camera
name). A longer video is cut after 10 minutes. It also counts toward the same spending limit as a night.

The provider and the model are settings: "provider" and "model" in settings.json (settings.example.json shows the
ones we use). Your key is read from the environment variable named for the provider in PROVIDERS below. It is never
printed and never written to a file. The video and the key go to the address written in PROVIDERS and nowhere else:
no setting and no environment variable can change it, an address that is not https is refused, and so is any
redirect to another address.

To use another model of the same provider, change "model" in the settings and add its prices to PRICES. To use
another provider, add it to PROVIDERS; if it does not take the same calls, ask() below is the one function to
rewrite. The calls are written from the provider's public guide for video understanding: upload with the Files
API, purpose "user_data"; a Responses API request with the "video_read" tool run on the provider's servers and an
"input_video_reference" item; then DELETE on the file. The requests use only the Python standard library; making
the video uses ../shared/pictures.py (ffmpeg and pillow).
"""
import argparse, datetime as dt, json, math, os, re, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each provider this file can talk to: where its API is, and the environment variable that holds your key.
PROVIDERS = {"openai": {"api": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY"}}
# The provider's published prices for each model in US dollars per 1 million tokens, as read on December 21 2026.
# Check the provider's price page: prices change. Above 272,000 input tokens the long rates apply to the whole request.
# The provider also lists a price for writing to its cache (10.00 short, 20.00 long). The usage block we have seen does
# not report cache writes, so they are not counted here; if your bill is higher than this file's count, that is a
# place to look.
PRICES = {"gpt-6.3-astra": {"short": {"in": 8.00, "cached": 0.40, "out": 40.00}, "long": {"in": 16.00, "cached": 0.80, "out": 60.00}}}
LONG_FROM = 272_000
RATE = "The video holds one frame every 10 seconds. Each frame shows its clock time in the top left corner."
MAX_REQUEST_USD = 0.15           # the most one request is taken to cost. Counted for a request whose cost could not be read, and kept free under the limit before a request is sent (the dearest we have seen was 0.11)
LIMIT_MOST_USD = 100.0           # a limit above this for one horse and one night is taken for a typing mistake
UPLOAD_S, ANSWER_S, TIDY_S = 120, 300, 30          # the longest wait for the upload, for the answer, and for each delete or check
WINDOW_BUDGET_S = 420            # all tries for one window together; less than the 10 minutes until the next window is due
SECOND_MIN_S = 60                # a second look is not started with less than this left of the window's time
LIST_PAGES = 50                  # the provider's list of files is read page by page, at most this many pages
F = "%Y-%m-%d %H:%M:%S"


def prompt_for(start, timezone="local time", second_look=False):
    text = (HERE / "prompt.txt").read_text().replace("{start}", start).replace("{timezone}", timezone).strip()
    if second_look: text = text.replace("Answer with JSON only", (HERE / "prompt_second_look.txt").read_text().strip() + "\n\nAnswer with JSON only")
    return text


def config(settings):
    """{"provider", "model", "api", "key_env"} from the settings. The provider and the model are named there and nowhere
    else; the address comes from PROVIDERS above and from nowhere else."""
    prov, model = str(settings.get("provider", "")).strip().lower(), str(settings.get("model", "")).strip()
    if not prov or not model: sys.exit('the settings need "provider" and "model": copy the two lines from settings.example.json')
    if prov not in PROVIDERS: sys.exit(f'provider "{prov}" is not known to ask.py; known: ' + ", ".join(sorted(PROVIDERS)) + " (see the top of ask.py to add one)")
    cfg = {"provider": prov, "model": model, "api": PROVIDERS[prov]["api"], "key_env": PROVIDERS[prov]["key_env"]}
    check_address(cfg); return cfg


def check_address(cfg):
    """The video and the key are sent only over https. The one exception is the stand in server of the self test, on
    this computer itself, and only when the self test says so in code."""
    u = urllib.parse.urlsplit(cfg["api"])
    if u.scheme == "https" and u.hostname: return
    if cfg.get("stand_in") is True and u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost"): return
    raise SystemExit(f"REFUSED: the address for the provider ({u.scheme}://{u.hostname}) is not an https address. Nothing was sent.")


def read_settings(path=None):
    """For ask.py run by hand: the settings file named, or settings.json beside this file, or settings.example.json."""
    p = Path(path) if path else next((f for f in (HERE / "settings.json", HERE / "settings.example.json") if f.exists()), None)
    if p is None or not p.exists(): sys.exit("no settings file found: copy settings.example.json to settings.json (see README.md)")
    return json.loads(p.read_text(encoding="utf-8"))


# ---- money

def spend_limit(settings):
    """The spending limit of the settings in US dollars, or a stop with the reason. A limit that is not a plain number,
    is not finite, or is below the cost of one request cannot limit anything, so it is refused, not passed over."""
    v = settings.get("spend_limit_usd_per_night", 10)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        sys.exit(f'spend_limit_usd_per_night must be a plain number without quote marks, like 10. It reads {json.dumps(v)}. Nothing was started.')
    if v < MAX_REQUEST_USD: sys.exit(f"spend_limit_usd_per_night is {v}, which is less than one request can cost ({MAX_REQUEST_USD:.2f} US dollars), so nothing could ever be sent. Nothing was started.")
    if v > LIMIT_MOST_USD: sys.exit(f"spend_limit_usd_per_night is {v}. More than {LIMIT_MOST_USD:.0f} US dollars for one horse and one night is taken for a typing mistake. Nothing was started.")
    return float(v)


def spent(folder):
    """US dollars counted so far in this folder's requests/. A request that was sent and whose cost is not known (no
    answer, a timeout, a crash before the answer was written down) counts as MAX_REQUEST_USD: it may well have been charged."""
    tot = 0.0
    for f in Path(folder).glob("requests/*.json"):
        try: d = json.loads(f.read_text())
        except (OSError, ValueError): d = {"asked": True}                                  # a record cut short: count it
        asked = d.get("asked", bool(d.get("http")))                                        # records from before Dec 21 2026 have no "asked" line
        tot += d["cost_usd"] if d.get("cost_usd") is not None else (MAX_REQUEST_USD if asked else 0.0)
    return round(tot, 4)


def room(folder, cap):
    """(True, spent) when one more request fits under the limit even at its dearest, else (False, spent)."""
    sp = spent(folder); return sp + MAX_REQUEST_USD <= cap + 1e-9, sp


def write_json(path, obj):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp"); tmp.write_text(json.dumps(obj, indent=1) + "\n"); tmp.replace(path)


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
    try: d = json.loads(m.group(0))
    except json.JSONDecodeError: return None
    return d if isinstance(d, dict) else None


def output_text(resp):
    return "\n".join(c["text"] for item in resp.get("output", []) for c in (item.get("content") or []) if c.get("type") in ("output_text", "text") and c.get("text"))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None          # the key and the video never follow a redirect to another address
_OPEN = urllib.request.build_opener(_NoRedirect)


def _call(method, url, key, body=None, ctype=None, timeout=60):
    """(HTTP status, parsed JSON or {}). Network failures and timeouts come back as status 0."""
    h = {"Authorization": "Bearer " + key}
    if ctype: h["Content-Type"] = ctype
    try:
        with _OPEN.open(urllib.request.Request(url, data=body, method=method, headers=h), timeout=max(1, timeout)) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except ValueError: return e.code, {}
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError, OSError) as e:
        return 0, {"error": type(e).__name__}


def find_uploads(API, key, name):
    """(True, [ids of the uploads with this name]) when the provider's list of files was read to its end, else
    (False, [those found so far]). The list comes in pages; a name that is missing from the first page proves nothing."""
    ids, after = [], None
    for _ in range(LIST_PAGES):
        st, ls = _call("GET", f"{API}/files?limit=1000" + (f"&after={urllib.parse.quote(str(after))}" if after else ""), key, timeout=TIDY_S)
        data = ls.get("data") if st == 200 and isinstance(ls, dict) else None
        if not isinstance(data, list): return False, ids
        ids += [f["id"] for f in data if isinstance(f, dict) and f.get("filename") == name and f.get("id")]
        if not ls.get("has_more"): return True, ids
        after = ls.get("last_id") or (data[-1].get("id") if data and isinstance(data[-1], dict) else None)
        if not after: return False, ids
    return False, ids


def second_look_setting(settings):
    """True unless the settings say false. Anything that is not true or false (the word "false" between quote marks,
    for example) is refused, by the night watch and by hand alike, so it can never be read as on without a word."""
    v = settings.get("second_look", True)
    if not isinstance(v, bool): sys.exit('second_look in settings.json must be true or false, without quote marks. Nothing was started.')
    return v


def delete_upload(API, key, fid):
    """(deleted, gone): the delete, and the check that the file is really gone."""
    st, d = _call("DELETE", f"{API}/files/{fid}", key, timeout=TIDY_S); deleted = st == 200 and d.get("deleted") is True
    st, _ = _call("GET", f"{API}/files/{fid}", key, timeout=TIDY_S)
    return deleted, st == 404


def ask(video, start, key, cfg, timezone="local time", deadline=None, second_look=False):
    """Send one window video. cfg comes from config(). Returns {"http", "asked", "answer" (dict or None), "cost_usd",
    "cost_note", "seconds", "file_id", "deleted", "gone_after_delete", "problem"}. "asked" is True once the request
    that costs money has gone out, whether or not an answer came back. The uploaded file is deleted whatever happens
    after the upload; when the upload itself ends without an answer, the provider's list of files is searched for it."""
    check_address(cfg)
    API, MODEL = cfg["api"], cfg["model"]; left = lambda most: min(most, deadline - time.time()) if deadline else most
    video = Path(video); t0 = time.time(); name = f"zoka_{uuid.uuid4().hex}.mp4"
    out = {"model": MODEL, "start": start, "second_look": second_look, "asked": False, "answer": None, "cost_usd": None, "cost_note": None, "upload_name": name, "file_id": None,
           "deleted": None, "gone_after_delete": None, "problem": None}
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"purpose\"\r\n\r\nuser_data\r\n--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
            f"Content-Type: video/mp4\r\n\r\n").encode() + video.read_bytes() + f"\r\n--{b}--\r\n".encode()
    st, up = _call("POST", f"{API}/files", key, body, f"multipart/form-data; boundary={b}", timeout=left(UPLOAD_S))
    fid = up.get("id") if st == 200 else None
    if not fid:
        out.update(http=st, problem=f"the upload failed (HTTP {st})")
        if st in (0, 500, 502, 503, 504):                             # no answer does not mean no upload: look for the file by its name and delete it
            whole, mine = find_uploads(API, key, name)
            for f in mine:
                out["file_id"] = f; out["deleted"], out["gone_after_delete"] = delete_upload(API, key, f)
            if not whole and not (mine and out["gone_after_delete"]): out.update(deleted=False, gone_after_delete=False, problem=out["problem"] + "; the provider's list of files could not be read to its end, so a copy may have stayed there")
        out["seconds"] = round(time.time() - t0, 1); return out
    out["file_id"] = fid
    try:
        req = {"model": MODEL, "tools": [{"type": "video_read", "execution": "server"}],
               "input": [{"role": "user", "content": [{"type": "input_video_reference", "execution": "server", "file_id": fid},
                                                      {"type": "input_text", "text": prompt_for(start, timezone, second_look)}]}]}
        out["asked"] = True
        st, resp = _call("POST", f"{API}/responses", key, json.dumps(req).encode(), "application/json", timeout=left(ANSWER_S))
        out["http"] = st
        out["cost_usd"], out["cost_note"] = cost(resp.get("usage"), MODEL)
        out["answer"] = answer_json(output_text(resp)) if st == 200 else None
        if st == 0: out["problem"] = "no answer came back in time; the request may still have been charged"
        elif st != 200: out["problem"] = f"the provider answered HTTP {st}"
        elif out["answer"] is None: out["problem"] = "the answer held no JSON"
    finally:
        out["deleted"], out["gone_after_delete"] = delete_upload(API, key, fid)
        out["seconds"] = round(time.time() - t0, 1)
    return out


# ---- uploads that could not be deleted: never passed over

def note_leftover(folder, r, say=print):
    """Called after every request. An upload that is not confirmed gone is written to undeleted_uploads.json and said out
    loud. `folder` is the watch's run folder, the same for every night, so a later night still tries again."""
    if r.get("deleted") is not False and r.get("gone_after_delete") is not False: return False
    if not r.get("file_id") and r.get("deleted") is None: return False
    f = Path(folder) / "undeleted_uploads.json"
    try: old = json.loads(f.read_text())
    except (OSError, ValueError): old = []
    old.append({"file_id": r.get("file_id"), "upload_name": r.get("upload_name"), "start": r.get("start"), "noted": dt.datetime.now().strftime(F)}); write_json(f, old)
    say(f"PROBLEM: an upload could NOT be confirmed deleted at the provider (file {r.get('file_id') or 'id unknown, name ' + str(r.get('upload_name'))}). It will be tried again; if this line keeps coming, delete it by hand in the provider's account pages (Files).")
    return True


def retry_leftovers(folder, key, cfg, say=print):
    """Tries again to delete what note_leftover() wrote down. Returns how many are still there."""
    f = Path(folder) / "undeleted_uploads.json"
    try: old = json.loads(f.read_text())
    except (OSError, ValueError): return 0
    keep = []
    for x in old:
        fid = x.get("file_id")
        if not fid:
            whole, ids = find_uploads(cfg["api"], key, x.get("upload_name"))
            if whole and not ids: continue                            # the whole list was read and the file is not in it
            if not ids: keep.append(x); continue
            fid = ids[0]
        _, gone = delete_upload(cfg["api"], key, fid)
        if gone: say(f"an upload left at the provider earlier is now deleted and confirmed gone (file {fid})")
        else: keep.append(x)
    write_json(f, keep) if keep else f.unlink()
    return len(keep)


# ---- the second look (optional): a window read as lying from start to end is asked about once more

def _st(p): return "lying" if p in ("lying_sternal", "lying_flat", "lying") else "standing" if p == "standing" else "unknown"


def lying_throughout(ans):
    """True for the reading our known mistake produces: lying at the start, lying at the end, no lie down and no get up."""
    return (isinstance(ans, dict) and _st(ans.get("start_posture")) == _st(ans.get("end_posture")) == "lying"
            and not [e for e in ans.get("events") or [] if isinstance(e, dict) and e.get("kind") in ("lie_down", "get_up")])


# ---- one window, with the spending check before every request and a record of every request

def send_window(video, start, key, cfg, folder, cap, stem, timezone="local time", second_look=False, say=print, budget_s=WINDOW_BUDGET_S, leftovers=None):
    """The one way a video is sent, by the night watch and by hand alike. Before every request (the first try, the one
    more try after a provider or network failure, and the second look) the spending limit is checked, and a record is
    written BEFORE the request goes out, so a crash in between still counts as money spent. Every request gets a
    record with a name of its own, so a window that is sent again after the watch was stopped and started never
    writes over an earlier charge. Returns the result of ask() with:
      "limit"        True when the limit stopped the first request (nothing was read)
      "limit_after"  True when the limit stopped the second look (the first reading is kept, not confirmed)
      "second"       None, "agreed", "disagreed" (the window is not counted as read), "not asked" (the limit, or no
                     time left) or "no answer"; in the last two the first reading is kept and marked UNCONFIRMED
      "undeleted"    True when ANY upload of this window, on any try or the second look, was not confirmed deleted
    `leftovers` is the folder that holds undeleted_uploads.json (the watch gives its run folder)."""
    folder = Path(folder); end = time.time() + budget_s; leftovers = Path(leftovers) if leftovers else folder; undeleted = []
    def go(tag, second=False):
        r = None
        for k in (1, 2):
            ok, sp = room(folder, cap)
            if not ok:
                return {"answer": None, "limit": True, "asked": False, "cost_usd": None, "seconds": 0, "deleted": None, "gone_after_delete": None,
                        "problem": f"spending limit: {sp:.2f} of {cap:.2f} US dollars are counted as spent and one more request could pass the limit; not sent"}
            rec = folder / "requests" / f"{stem}{tag}_try{k}_{uuid.uuid4().hex[:8]}.json"
            write_json(rec, {"start": start, "asked": True, "cost_usd": None, "state": "sent; no answer written down yet"})
            r = ask(video, start, key, cfg, timezone, deadline=end, second_look=second); write_json(rec, r)
            if note_leftover(leftovers, r, say): undeleted.append(r.get("file_id") or r.get("upload_name"))
            if r["answer"] is not None or r.get("http") not in (0, 500, 502, 503, 504) or end - time.time() < 150: break       # one more try at once after a provider or network failure, if there is time
        return r
    r = go(""); r.setdefault("limit", False); r["second"] = None
    if second_look and lying_throughout(r["answer"]):
        if end - time.time() < SECOND_MIN_S: r2 = {"answer": None, "no_time": True}          # never started after the window's time has run out
        else: r2 = go("_second_look", second=True)
        r["second_cost_usd"] = r2.get("cost_usd"); r["second_answer"] = r2.get("answer")
        if lying_throughout(r2.get("answer")): r["second"] = "agreed"
        elif isinstance(r2.get("answer"), dict):                      # a second answer came back and says something else
            r["second"] = "disagreed"; r["first_answer"], r["answer"] = r["answer"], None
            r["problem"] = f"read as lying from start to end, and the second look did not agree (second look: start {r2['answer'].get('start_posture')}, end {r2['answer'].get('end_posture')}); the window is not counted as read"
        else:                                                         # no second answer at all: that is not a disagreement
            r["limit_after"] = bool(r2.get("limit")); r["second"] = "not asked" if r2.get("limit") or r2.get("no_time") else "no answer"
            why = "was not sent because of the spending limit" if r2.get("limit") else "was not sent because no time was left before the next window" if r2.get("no_time") else f"got no answer ({r2.get('problem')})"
            r["problem"] = f"read as lying from start to end; the second look {why}; the first reading is used, UNCONFIRMED"
    r["undeleted"] = bool(undeleted)
    return r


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
                seen["names"] = re.findall(rb'filename="([^"]+)"', body)[0].decode()
                seen["files"].add("file-test1")
                if seen.get("lose_upload_answer"): self.close_connection = True; self.connection.close(); return      # the file arrived, the answer to the upload is lost
                return self._send(200, {"id": "file-test1"})
            if self.path == "/v1/elsewhere": return self._send(200, {})
            if seen.get("redirect"): self.send_response(307); self.send_header("Location", f"http://127.0.0.1:{self.server.server_address[1]}/v1/elsewhere"); self.end_headers(); return
            if seen["fail"] or (seen.get("fail_second") and b"Look again" in body): return self._send(503, {"error": {"message": "unavailable"}})
            j = json.loads(body); c = j["input"][0]["content"]; seen["asked"] = seen.get("asked", 0) + 1; seen["texts"] = seen.get("texts", []) + [c[1]["text"]]
            if seen.get("hang"): time.sleep(3)
            seen["request_ok"] = j["model"] == MODEL and j["tools"] == [{"type": "video_read", "execution": "server"}] and c[0] == {"type": "input_video_reference", "execution": "server", "file_id": "file-test1"} and "21:30:00" in c[1]["text"]
            give = seen["script"].pop(0) if seen.get("script") else want
            self._send(200, {"output": [{"type": "message", "content": [{"type": "output_text", "text": "```json\n" + json.dumps(give) + "\n```"}]}], "usage": {"input_tokens": 9949, "output_tokens": 625}})
        def do_DELETE(self):
            seen["calls"].append("DELETE " + self.path); fid = self.path.rsplit("/", 1)[1]; had = fid in seen["files"]; seen["deletes"] = seen.get("deletes", 0) + 1
            if seen.get("no_delete") or (seen.get("no_delete_after") is not None and seen["deletes"] > seen["no_delete_after"]): return self._send(500, {})
            seen["files"].discard(fid); self._send(200 if had else 404, {"deleted": had})
        def do_GET(self):
            seen["calls"].append("GET " + self.path)
            path, _, query = self.path.partition("?")
            if path == "/v1/files":
                mine = [{"id": f, "filename": seen.get("names")} for f in sorted(seen["files"])]
                if not seen.get("pages"): return self._send(200, {"data": mine, "has_more": False})
                if "after=file-other" in query: return self._send(500, {}) if seen.get("page2_fails") else self._send(200, {"data": mine, "has_more": False})
                return self._send(200, {"data": [{"id": "file-other", "filename": "another.mp4"}], "has_more": True, "last_id": "file-other"})       # the first page of a longer list: the file asked for is on the next one
            self._send(200 if path.rsplit("/", 1)[1] in seen["files"] else 404, {})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    cfg = dict(cfg, api=f"http://127.0.0.1:{srv.server_address[1]}/v1", stand_in=True)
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
        # ---- the cases an outside review found (Dec 21 2026). Each one failed before its fix.
        seen["fail"] = False; said = []
        os.environ["ZOKA_API_BASE"] = "http://example.invalid/v1"
        check("an environment variable cannot send the video and the key somewhere else", config(example)["api"] == PROVIDERS[example["provider"]]["api"]); del os.environ["ZOKA_API_BASE"]
        def refused(c):
            try: ask(v, "2026-01-10 21:30:00", "test-key-not-real", c); return False
            except SystemExit as e: return "REFUSED" in str(e)
        n = len(seen["calls"])
        check("an address that is not https is refused before anything is sent (the stand in on this computer is let through only by the self test itself)", refused(dict(cfg, api="http://example.invalid/v1", stand_in=False)) and refused(dict(cfg, stand_in=False)) and len(seen["calls"]) == n)
        seen["redirect"] = True; r = ask(v, "2026-01-10 21:30:00", "test-key-not-real", cfg); seen["redirect"] = False
        check("a redirect to another address is not followed: no answer, and the upload is still deleted", r["answer"] is None and "POST /v1/elsewhere" not in seen["calls"] and r["gone_after_delete"] is True)
        def limit(v_):
            try: return spend_limit({"spend_limit_usd_per_night": v_})
            except SystemExit as e: return str(e)
        check("a spending limit of NaN, of infinity, as text, or as true is refused with the reason", all("plain number" in str(limit(x)) for x in (float("nan"), float("inf"), "NaN", "10", True)))
        check("a limit below the cost of one request, a negative one, and one above 100 dollars are refused", all(isinstance(limit(x), str) for x in (0.01, 0, -5, 1000)) and limit(10) == 10.0 and limit(0.5) == 0.5)
        f1 = td / "night1"; asked0 = seen.get("asked", 0)
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, f1, 0.20, "w1", say=said.append)
        check("a first request goes out under a limit of 0.20 dollars and is written down with its cost", r["answer"] == want and spent(f1) == 0.1046 and len(list((f1 / "requests").glob("w1_try1*.json"))) == 1)
        r = send_window(v, "2026-01-10 21:40:00", "test-key-not-real", cfg, f1, 0.20, "w2", say=said.append)
        check("the next one is stopped BEFORE it is sent, because it could pass the limit (0.10 spent, 0.15 kept free, limit 0.20)", r["limit"] is True and r["answer"] is None and seen["asked"] == asked0 + 1 and "spending limit" in r["problem"])
        f2 = td / "night2"; seen["hang"] = True; old = ANSWER_S; globals()["ANSWER_S"] = 1
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, f2, 10, "w1", say=said.append, budget_s=100); seen["hang"] = False; globals()["ANSWER_S"] = old
        check("a request that got no answer in time counts as money spent (0.15), not as 0, and the upload is still deleted", r["answer"] is None and r["asked"] is True and spent(f2) == 0.15 and r["gone_after_delete"] is True and "may still have been charged" in r["problem"], )
        write_json(td / "night3" / "requests" / "w1_try1.json", {"start": "x", "asked": True, "cost_usd": None, "state": "sent; no answer written down yet"})
        (td / "night3" / "requests" / "w2_try1.json").write_text('{"start": "x", "ask')
        check("a request written down as sent whose answer never was (a crash in between), and a record cut short, both count as spent", spent(td / "night3") == 0.30)
        write_json(td / "night4" / "requests" / "w1_try1.json", {"http": 0, "asked": False, "cost_usd": None, "problem": "the upload failed (HTTP 0)"})
        check("an upload that never got as far as the request that costs money counts as 0", spent(td / "night4") == 0.0)
        seen["fail"] = True; f5 = td / "night5"; a0 = seen["asked"]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, f5, 0.20, "w1", say=said.append); seen["fail"] = False
        check("the one more try after a provider failure is checked against the limit as well (0.15 counted for the first, so the second is not sent)", r["limit"] is True and len(list((f5 / "requests").glob("*.json"))) == 1)
        seen["lose_upload_answer"] = True; r = ask(v, "2026-01-10 21:30:00", "test-key-not-real", cfg); seen["lose_upload_answer"] = False
        check("an upload whose answer was lost is found at the provider by its name and deleted", r["asked"] is False and r["file_id"] == "file-test1" and r["gone_after_delete"] is True and not seen["files"])
        seen["no_delete"] = True; said.clear(); f6 = td / "night6"
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, f6, 10, "w1", say=said.append)
        check("an upload that cannot be deleted is said out loud, with the file's id, and written down", r["file_id"] == "file-test1" and any("could NOT be confirmed deleted" in x and "file-test1" in x for x in said) and json.loads((f6 / "undeleted_uploads.json").read_text())[0]["file_id"] == "file-test1")
        seen["no_delete"] = False
        check("it is tried again later, and then it is gone", retry_leftovers(f6, "test-key-not-real", cfg, said.append) == 0 and not seen["files"] and not (f6 / "undeleted_uploads.json").exists())
        # the second look
        lying = dict(want, start_posture="lying_sternal", end_posture="lying_sternal", events=[]); standing = dict(want, start_posture="standing", end_posture="standing", events=[])
        check("the second look is for a reading of lying from start to end with no lie down or get up, and for no other", lying_throughout(lying) and not lying_throughout(want) and not lying_throughout(standing) and not lying_throughout(dict(lying, events=[{"kind": "get_up", "time": "21:31:00"}])) and lying_throughout(dict(lying, events=[{"kind": "roll", "time": "21:31:00"}])))
        seen["script"] = [lying, standing]; seen["texts"] = []
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night7", 10, "w1", second_look=True, say=said.append)
        check("second look: first answer lying throughout, second answer standing: the window is NOT counted as read, and both answers are kept", r["answer"] is None and r["second"] == "disagreed" and r["first_answer"] == lying and r["second_answer"] == standing and "did not agree" in r["problem"])
        check("the second question is the sharper one, and the first is the ordinary one", "Look again" in seen["texts"][1] and "Look again" not in seen["texts"][0])
        check("both requests are counted as money spent", spent(td / "night7") == 0.2092)
        seen["script"] = [lying, dict(lying, start_posture="lying_flat")]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night8", 10, "w1", second_look=True, say=said.append)
        check("second look: both answers say lying throughout: the first answer is used", r["answer"] == lying and r["second"] == "agreed")
        seen["script"] = [lying]; a0 = seen["asked"]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night9", 10, "w1", second_look=False, say=said.append)
        check("with the second look turned off there is one request and the answer is used as before", r["answer"] == lying and seen["asked"] == a0 + 1)
        seen["script"] = [want]; a0 = seen["asked"]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night10", 10, "w1", second_look=True, say=said.append)
        check("with the second look on, a reading that holds a lie down is not asked about twice", r["answer"] == want and seen["asked"] == a0 + 1)
        # ---- the second outside review (Dec 21 2026). Each one failed before its fix.
        seen["script"] = [lying]; a0 = seen["asked"]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night11", 0.20, "w1", second_look=True, say=said.append)
        check("the second look is stopped by the spending limit: it is not sent, the limit is reported, and the first reading is kept, marked as not confirmed", seen["asked"] == a0 + 1 and r["answer"] == lying and r.get("limit_after") is True and r["second"] == "not asked" and "UNCONFIRMED" in (r["problem"] or ""))
        f12 = td / "night12"
        for _ in range(3): send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, f12, 10, "w1", say=said.append)
        check("the same window sent three times (the watch stopped and started in between): three records, and all three charges are counted", len(list((f12 / "requests").glob("*.json"))) == 3 and spent(f12) == 0.3138)
        seen["script"] = [lying, lying]; seen["deletes"] = 0; seen["no_delete_after"] = 1; f13 = td / "night13"; said.clear()
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, f13, 10, "w1", second_look=True, say=said.append, leftovers=td / "root13"); seen["no_delete_after"] = None
        check("the upload of the second look could not be deleted: the result says so, though the first upload was deleted", r["deleted"] is True and r.get("undeleted") is True and r["second"] == "agreed")
        check("uploads still to delete are written down in one place for every night, so a later night tries them again", (td / "root13" / "undeleted_uploads.json").exists() and not (f13 / "undeleted_uploads.json").exists() and retry_leftovers(td / "root13", "test-key-not-real", cfg, said.append) == 0 and not seen["files"])
        seen["pages"] = True; seen["lose_upload_answer"] = True; r = ask(v, "2026-01-10 21:30:00", "test-key-not-real", cfg); seen["lose_upload_answer"] = False
        check("an upload whose answer was lost is found on the SECOND page of the provider's list of files, and deleted", r["file_id"] == "file-test1" and r["gone_after_delete"] is True and not seen["files"])
        seen["page2_fails"] = True; seen["lose_upload_answer"] = True; r = ask(v, "2026-01-10 21:30:00", "test-key-not-real", cfg); seen["lose_upload_answer"] = False
        check("a list of files that could not be read to its end is not taken as proof that the upload is gone", r["gone_after_delete"] is False and "could not be read" in r["problem"])
        write_json(td / "root14" / "undeleted_uploads.json", [{"file_id": None, "upload_name": seen["names"], "start": "x"}])
        check("the same holds for an upload waiting to be deleted: it stays on the list until the whole list of files was read", retry_leftovers(td / "root14", "test-key-not-real", cfg, said.append) == 1)
        seen["page2_fails"] = False
        check("and it is deleted once the list can be read", retry_leftovers(td / "root14", "test-key-not-real", cfg, said.append) == 0 and not seen["files"]); seen["pages"] = False
        def setting(v_):
            try: return globals()["second_look_setting"]({"second_look": v_})
            except SystemExit as e: return str(e)
            except KeyError: return None
        check('second_look written as "false" between quote marks is refused by hand as in the night watch, not read as on', isinstance(setting("false"), str) and setting(False) is False and setting(True) is True and globals().get("second_look_setting", lambda s: None)({}) is True)
        seen["script"] = [lying]; a0 = seen["asked"]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night15", 10, "w1", second_look=True, say=said.append, budget_s=5)
        check("with no time left before the next window is due, the second look is not sent; the first reading is kept, marked as not confirmed", seen["asked"] == a0 + 1 and r["answer"] == lying and r["second"] == "not asked")
        seen["script"] = [lying]; seen["fail_second"] = True; a0 = seen["asked"]
        r = send_window(v, "2026-01-10 21:30:00", "test-key-not-real", cfg, td / "night16", 10, "w1", second_look=True, say=said.append); seen["fail_second"] = False
        check("a second look that got no answer is not counted as a disagreement: the first reading is kept, marked as not confirmed", r["answer"] == lying and r["second"] == "no answer" and "UNCONFIRMED" in (r["problem"] or ""))
        # the command by hand does what the night watch does
        try:
            sys.path.insert(0, str(HERE.parent / "shared")); import pictures
            from PIL import Image
            src = td / "long.mp4"; fr = td / "fr"; fr.mkdir()
            for k in range(3): Image.effect_noise((1280, 720), 40).convert("RGB").save(fr / f"f_{k + 1:03d}.jpg")
            import subprocess
            subprocess.run([pictures.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-framerate", "1/300", "-i", str(fr / "f_%03d.jpg"), "-f", "lavfi", "-i", "sine=frequency=440:duration=900", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "1", "-c:a", "aac", "-metadata", "title=made-up-title", str(src)], check=True, capture_output=True)
            made, info = prepare(src, "2026-01-10 21:30:00", td / "prep")
            raw = made.read_bytes()
            check("by hand: a 15 minute video with sound, a title and large pictures is sent as 60 pictures, 10 minutes, 768 by 432, no sound, no title", info["frames"] == 60 and abs(info["seconds"] - 600) < 1 and not info["sound"] and info["size"] == [768, 432] and b"made-up-title" not in raw and pictures.probe(src)["sound"])
            short = td / "short.mp4"
            subprocess.run([pictures.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-framerate", "1/100", "-i", str(fr / "f_%03d.jpg"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "1", str(short)], check=True, capture_output=True)
            try: prepare(short, "2026-01-10 21:30:00", td / "prep2"); hit = False
            except SystemExit as e: hit = "shorter than 10 minutes" in str(e)
            check("by hand: a video shorter than 10 minutes is refused with the reason; nothing is sent", hit)
            import shutil; shutil.rmtree(td, ignore_errors=True)
        except ImportError as e:
            check(f"by hand: could not be tested here, a package is missing ({e.name}); install pillow as the guide shows", False)
    finally:
        srv.shutdown()
        import shutil; shutil.rmtree(td, ignore_errors=True)
    print("SELFTEST " + ("PASS" if ok else "FAIL")); return 0 if ok else 1


def prepare(video, start, workdir):
    """What the night watch does to the camera's pictures, done to a video given by hand: one picture every 10 seconds,
    768 by 432, the first 60 of them, the clock printed on each, no sound, nothing else of the file. Returns (the video
    that is sent, what is in it). A video shorter than 10 minutes is refused."""
    sys.path.insert(0, str(HERE.parent / "shared")); import pictures
    t0 = dt.datetime.strptime(start, F); workdir = Path(workdir)
    pics = pictures.from_video(video, t0, workdir / "pictures")
    if len(pics) < 60: sys.exit(f"REFUSED: {Path(video).name} is shorter than 10 minutes ({len(pics)} pictures at one every 10 seconds; 60 are needed). Nothing was sent.")
    out = workdir / f"window_{t0:%Y-%m-%d_%H-%M-%S}.mp4"
    info = pictures.make_video([(pictures.time_of(p), p) for p in pics[:60]], out)
    if info["frames"] != 60 or info["sound"]: out.unlink(); sys.exit("REFUSED: the prepared video is not 60 pictures without sound. Nothing was sent.")
    info["size"] = list(pictures.SIZE); info["left_out_pictures"] = len(pics) - 60
    return out, info


def main():
    if "--selftest" in sys.argv: return selftest()
    ap = argparse.ArgumentParser(description="Send the first 10 minutes of one video to the video model, prepared and counted the same way as a night.")
    ap.add_argument("video"); ap.add_argument("--start", required=True, help='clock time of the first frame, "YYYY-MM-DD HH:MM:SS"'); ap.add_argument("--timezone", default="local time")
    ap.add_argument("--settings", help="the settings file that names the provider and the model (default: settings.json beside this file)")
    a = ap.parse_args()
    s = read_settings(a.settings); cfg = config(s); cap = spend_limit(s); key = os.environ.get(cfg["key_env"], "").strip()
    if not key: sys.exit(f"set the environment variable {cfg['key_env']} to your own key first (see README.md)")
    folder = HERE / "run-by-hand" / f"day_{dt.date.today():%Y-%m-%d}"          # everything sent by hand on one day counts toward one limit
    second = second_look_setting(s); kept = HERE / "run-by-hand"
    retry_leftovers(kept, key, cfg)                                             # uploads an earlier run could not delete are tried again first
    with tempfile.TemporaryDirectory() as td:
        video, info = prepare(a.video, a.start, td)
        print(f"sending to {cfg['api']} ({cfg['provider']}, {cfg['model']}): 60 pictures, {info['size'][0]} by {info['size'][1]}, 10 minutes from {a.start}, no sound, {info['bytes']} bytes"
              + (f". The rest of the file ({info['left_out_pictures'] * 10} seconds) is NOT sent." if info["left_out_pictures"] else "."), flush=True)
        r = send_window(video, a.start, key, cfg, folder, cap, f"{dt.datetime.strptime(a.start, F):%Y-%m-%d_%H-%M-%S}", a.timezone, second, leftovers=kept)
    print(json.dumps(r, indent=1)); print(f"counted as spent by hand today: {spent(folder):.2f} of {cap:.2f} US dollars")
    if r.get("limit") or r.get("limit_after"): print("SPENDING LIMIT: a request was not sent because it could have passed the limit.")
    left = retry_leftovers(kept, key, cfg)
    if left: print(f"PROBLEM: {left} upload(s) could NOT be confirmed deleted at the provider. Run this command again later, or delete them by hand in the provider's account pages (Files); their ids are in {kept / 'undeleted_uploads.json'}.")
    return 0 if r["answer"] else 1


if __name__ == "__main__":
    sys.exit(main())
