#!/usr/bin/env python3
"""notify.py: one short text message to your phone.

It uses ntfy (https://ntfy.sh), a free notification service that needs no account: you install the ntfy app on your
phone, choose a long topic name nobody could guess, subscribe to it in the app, and put the same name in
settings.json. Only the text of the message goes through the service; no picture is ever attached.

With no topic set, messages are only printed and written to the log.

A message that cannot be sent (no internet, the service is down) is never counted as sent. night.py prints and logs the
failure, keeps the message, and tries again every few minutes for 24 hours. During an internet or power failure
nothing can reach your phone, including the warning about the failure itself: that is what the morning message is
for. No morning message means go and look at the computer.
"""
import urllib.request

RETRY = 3


def send(settings, title, message, urgent=True, tries=RETRY, quiet=False):
    """Returns "sent", "printed" (no topic set) or "failed: reason". Never raises: a failed message must not stop the watch.
    The caller must look at the answer: a message that failed is NOT delivered and has to be tried again (night.py
    keeps it and tries again until it goes through)."""
    topic = (settings.get("ntfy_topic") or "").strip()
    if not quiet: print(f"MESSAGE: {title}: {message}", flush=True)
    if not topic: return "printed"
    server = (settings.get("ntfy_server") or "https://ntfy.sh").rstrip("/")
    why = ""
    for _ in range(tries):
        try:
            req = urllib.request.Request(f"{server}/{topic}", data=message.encode("utf-8"), method="POST",
                                         headers={"Title": title.encode("ascii", "replace").decode(), "Priority": "high" if urgent else "default"})
            with urllib.request.urlopen(req, timeout=15) as r:
                if r.status == 200: return "sent"
                why = f"HTTP {r.status}"
        except Exception as e:                                       # network down, service down: say so; the caller tries again later
            why = type(e).__name__ + (f" {e.code}" if hasattr(e, "code") else "")
    return "failed: " + why
