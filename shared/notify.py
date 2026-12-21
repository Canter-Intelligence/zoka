#!/usr/bin/env python3
"""notify.py: one short text message to your phone.

It uses ntfy (https://ntfy.sh), a free notification service that needs no account: you install the ntfy app on your
phone, choose a long topic name nobody could guess, subscribe to it in the app, and put the same name in
settings.json. Only the text of the message goes through the service; no picture is ever attached.

With no topic set, messages are only printed and written to the log.
"""
import urllib.request

RETRY = 3


def send(settings, title, message, urgent=True):
    """Returns "sent", "printed" (no topic set) or "failed: reason". Never raises: a failed message must not stop the watch."""
    topic = (settings.get("ntfy_topic") or "").strip()
    print(f"MESSAGE: {title}: {message}", flush=True)
    if not topic: return "printed"
    server = (settings.get("ntfy_server") or "https://ntfy.sh").rstrip("/")
    why = ""
    for _ in range(RETRY):
        try:
            req = urllib.request.Request(f"{server}/{topic}", data=message.encode("utf-8"), method="POST",
                                         headers={"Title": title.encode("ascii", "replace").decode(), "Priority": "high" if urgent else "default"})
            with urllib.request.urlopen(req, timeout=20) as r:
                if r.status == 200: return "sent"
                why = f"HTTP {r.status}"
        except Exception as e:                                       # network down, service down: say so and go on
            why = type(e).__name__
    return "failed: " + why
