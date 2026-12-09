"""Sends the finished carousel to your Telegram chat through your own bot."""
import json, os
from pathlib import Path
import requests


def _api(method, **kw):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    r = requests.post(f"https://api.telegram.org/bot{token}/{method}", timeout=120, **kw)
    if not r.ok:
        raise RuntimeError(f"Telegram error {r.status_code}: {r.text[:400]}")
    return r.json()


def send_carousel(folder, title, caption, track):
    chat = os.environ["TELEGRAM_CHAT_ID"]
    folder = Path(folder)
    slides = sorted(folder.glob("slide_*.jpg"))
    label = "COURSE LESSON" if track == "course" else "DAILY UPDATE"
    _api("sendMessage", data={"chat_id": chat, "text": f"New carousel ready ({label}): {title}\n{len(slides)} slides below. Save them and post on Instagram."})
    media, files = [], {}
    for i, p in enumerate(slides):
        files[f"f{i}"] = (p.name, p.read_bytes(), "image/jpeg")
        media.append({"type": "photo", "media": f"attach://f{i}"})
    _api("sendMediaGroup", data={"chat_id": chat, "media": json.dumps(media)}, files=files)
    if os.getenv("SEND_ORIGINALS", "true").lower() == "true":  # full quality files (Telegram compresses photos)
        docs, dfiles = [], {}
        for i, p in enumerate(slides):
            dfiles[f"d{i}"] = (p.name, p.read_bytes(), "image/jpeg")
            docs.append({"type": "document", "media": f"attach://d{i}"})
        _api("sendMediaGroup", data={"chat_id": chat, "media": json.dumps(docs)}, files=dfiles)
    _api("sendMessage", data={"chat_id": chat, "text": "CAPTION (copy and paste):\n\n" + caption[:3900]})
