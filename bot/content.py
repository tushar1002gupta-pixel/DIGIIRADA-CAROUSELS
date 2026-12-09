"""Generates carousel JSON with Gemini (free tier). Course lessons use no search; the news track uses Google Search grounding."""
import json, os, re, time, datetime, html
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
import requests
from .render import CFG, ROOT

HOOKS = json.loads((ROOT / "hooks.json").read_text())
STRATEGY = ("HOOK FORMULAS (use one on slide 1):\n- " + "\n- ".join(HOOKS["hook_formulas"]) +
            "\nCAROUSEL RULES:\n- " + "\n- ".join(HOOKS["carousel_rules"]) +
            "\nHASHTAG STRATEGY:\n- " + "\n- ".join(HOOKS["hashtag_strategy"]))

SCHEMA = """Return ONLY one JSON object (no markdown fences) shaped like:
{
 "title": "short lesson title",
 "caption": "Instagram caption, 600-1200 chars, Hinglish, starts with a hook line, ends with a question that makes people comment",
 "hashtags": ["3 to 5 lowercase hashtags without #: 1-2 broad, 2 niche for this topic, 1 branded (digiirada)"],
 "slides": [ ... 6 to 9 slides ... ]
}
Slide types (every slide needs "type"):
 {"type":"cover","kicker":"FREE COURSE · LESSON N","title":"2-3 BIG WORDS","highlight":"2-3 words","subtitle":"one curiosity line"}   (slide 1 only)
 {"type":"callout","heading":"2-3 words","statement":"one strong sentence (max 120 chars)","points":["max 4 points, each max 70 chars"]}
 {"type":"cards","heading":"2-3 words","highlight":"optional 2-3 words","intro":"optional one line","items":[{"title":"max 28 chars","text":"max 70 chars"}]}   (3-4 items = full-width rows, 6-8 items = 2-column grid; never 5 or more than 8)
 {"type":"table","heading":"2-3 words","headers":["Topic","Short note"],"rows":[["max 24 chars","max 90 chars"]],"footer":"optional max 40 chars"}   (3-6 rows)
 {"type":"action","heading":"Your task","steps":["3 steps, each max 60 chars"],"tools":["3-5 free tools"],"task":"one practice task, max 200 chars"}   (second to last slide in course lessons)
Do NOT output a final CTA slide; it is added automatically. Keep every text short so it fits on a phone screen."""

COURSE_SYS = f"""You are the content writer for {CFG['handle']}, an Instagram page that teaches a full {CFG['course_name']} from zero.
Audience: {CFG['audience']}.
Voice: {CFG['language_style']} Write in Roman script (no Devanagari).
Rules: cover the WHOLE lesson topic so the reader needs nothing else; slide 1 is a scroll-stopping hook; every slide must teach something concrete (definition, example, formula, checklist, mistake to avoid). Use Indian examples (cafe, clinic, coaching class, kirana, D2C brand). Do not invent statistics, prices, salaries, or platform policy details; if unsure, stay general. Prefer free tools. Mix slide types so it does not look repetitive.
{STRATEGY}
{SCHEMA}"""

NEWS_SYS = f"""You write the daily 'Digital Marketing Update' carousel for {CFG['handle']}.
Audience: {CFG['audience']}. Voice: {CFG['language_style']} Roman script only.
Use Google Search to find REAL digital marketing news from the last 3 days across ALL of: Google (Search, Ads, Analytics, YouTube), Meta (Instagram, Facebook, WhatsApp, Meta Ads), Amazon and Flipkart (seller/ads/marketplace), LinkedIn, X, TikTok-style short video platforms, AI tools used by marketers (OpenAI/ChatGPT, Anthropic/Claude, Gemini, AI search), SEO and algorithm updates, e-commerce, plus India-specific news (regulations, ASCI, DPDP, UPI/ecommerce) and international news. Prefer official blogs and reputable marketing publications. Only include updates you actually found in search results. Never invent updates.
Each update gets: what changed, why it matters, what a beginner/marketer should do. If you cannot find at least 3 real recent updates, return exactly {{"skip": true}}.
Slide 1 is a hook cover with kicker "DAILY UPDATE · <date>". Use 'cards' (3-4 items) or 'callout' slides for updates, and finish with an 'action' slide titled 'What to do'. Put source names (publisher or official blog) in the caption.
{STRATEGY}
{SCHEMA}"""


_MODELS = None
_BAD = ("image", "tts", "live", "audio", "embed", "thinking", "exp", "robotics", "computer", "vision", "customtools")


def _candidates():
    """Pick Gemini models automatically (newest Flash first, Lite as fallback) so a retired model name never breaks the bot."""
    global _MODELS
    if _MODELS:
        return _MODELS
    if os.getenv("GEMINI_MODEL") or CFG.get("gemini_model"):
        _MODELS = [os.getenv("GEMINI_MODEL") or CFG["gemini_model"]]
        return _MODELS
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     params={"key": os.environ["GEMINI_API_KEY"], "pageSize": 200}, timeout=60)
    r.raise_for_status()
    flash, lite = [], []
    for m in r.json().get("models", []):
        n = m["name"].split("/")[-1]
        if "generateContent" not in m.get("supportedGenerationMethods", []) or not n.startswith("gemini") or "flash" not in n:
            continue
        if any(x in n for x in _BAD):
            continue
        (lite if "lite" in n else flash).append(n)
    key = lambda n: ([int(x) for x in re.findall(r"\d+", n)], "preview" not in n)
    _MODELS = sorted(flash, key=key, reverse=True)[:4] + sorted(lite, key=key, reverse=True)[:2]
    if not _MODELS:
        raise RuntimeError("No Gemini model available for this API key")
    return _MODELS


def _gemini(system, prompt, search=False):
    key = os.environ["GEMINI_API_KEY"]
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7}}
    if search:
        body["tools"] = [{"google_search": {}}]
    else:
        body["generationConfig"]["responseMimeType"] = "application/json"
    last = ""
    for model in list(_candidates()):
        for attempt in range(3):  # busy / slow model: wait and retry, then move to the next model
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  params={"key": key}, json=body, timeout=100)
            except requests.exceptions.RequestException as e:  # timeout, connection reset...
                last = f"{model}: {type(e).__name__}"
                print("Gemini request failed ->", last)
                time.sleep(10)
                continue
            if r.ok:
                global _MODELS
                _MODELS = [model] + [m for m in _MODELS if m != model]  # remember the one that works
                parts = r.json()["candidates"][0]["content"]["parts"]
                return "".join(p.get("text", "") for p in parts)
            last = f"{model}: {r.status_code} {r.text[:200]}"
            print("Gemini model problem ->", last)
            if r.status_code in (429, 500, 503):
                time.sleep(20 * (attempt + 1))
                continue
            break  # 400/403/404: this model cannot be used (not on free tier, wrong feature...) -> next model
    raise RuntimeError("Gemini call failed on every model. Last error: " + last)


def _parse(text):
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < 0:
        raise ValueError("no JSON found")
    return json.loads(text[a:b + 1])


def validate(post):
    if post.get("skip"):
        return post
    sl = post.get("slides")
    if not isinstance(sl, list) or not (5 <= len(sl) <= 9):
        raise ValueError("slides must be a list of 5-9 items (CTA is added automatically)")
    if sl[0].get("type") != "cover":
        raise ValueError("first slide must be type cover")
    need = {"cover": ["title"], "callout": ["statement"], "cards": ["heading", "items"],
            "table": ["heading", "rows"], "action": ["steps"]}
    for i, s in enumerate(sl, 1):
        t = s.get("type")
        if t not in need:
            raise ValueError(f"slide {i}: unknown type {t}")
        for k in need[t]:
            if not s.get(k):
                raise ValueError(f"slide {i} ({t}) is missing '{k}'")
        if t == "cards" and not (3 <= len(s["items"]) <= 8 and len(s["items"]) != 5):
            raise ValueError(f"slide {i}: cards needs 3-4 or 6-8 items")
        if t == "table" and not all(isinstance(r, list) and len(r) == 2 for r in s["rows"]):
            raise ValueError(f"slide {i}: table rows must be [a, b] pairs")
    for k in ("title", "caption"):
        if not post.get(k):
            raise ValueError(f"missing {k}")
    return post


def _ask(system, prompt, search):
    err = ""
    for attempt in range(4):
        try:
            text = _gemini(system, prompt + (f"\n\nYour previous answer was rejected: {err}. Fix it." if err else ""), search)
            return validate(_parse(text))
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            err = str(e)
    raise RuntimeError(f"Gemini did not return a valid carousel after 4 tries: {err}")


def course_lesson(n, module, lesson, nxt, recent):
    prompt = (f"Write lesson {n} of the course. Module: {module}. Lesson title: {lesson['title']}.\n"
              f"Must cover: {lesson['focus']}.\n"
              f"Cover kicker: 'FREE COURSE · LESSON {n}'. The next lesson is '{nxt}' (mention it in the caption).\n"
              f"Lessons already published (do not repeat their content): {', '.join(recent) or 'none'}.")
    post = _ask(COURSE_SYS, prompt, search=False)
    post["next_title"] = nxt
    return post


def _strip(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def _when(txt):
    try:
        dt = parsedate_to_datetime(txt)
    except Exception:
        try:
            dt = datetime.datetime.fromisoformat(txt.strip().replace("Z", "+00:00"))
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt


def feed_items(days=3):
    """Free, no-key news source: official blogs and trade sites via RSS. Broken feeds are skipped."""
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    items = []
    for url in CFG.get("news_feeds", []):
        try:
            r = requests.get(url, timeout=25, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "application/rss+xml, application/xml, text/xml, */*"})
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except Exception as e:
            print("feed skipped:", url, "->", str(e)[:80])
            continue
        src = re.sub(r"^www\.", "", url.split("/")[2])
        for el in root.iter():
            if el.tag.split("}")[-1] not in ("item", "entry"):
                continue
            f = {c.tag.split("}")[-1]: c for c in el}
            title = _strip(f["title"].text) if "title" in f else ""
            link = (f["link"].text or f["link"].get("href", "")) if "link" in f else ""
            dt = None
            for k in ("pubDate", "published", "updated", "date"):
                if k in f and f[k].text:
                    dt = _when(f[k].text)
                    break
            dnode = next((f[k] for k in ("description", "summary", "encoded", "content") if k in f), None)
            desc = _strip(dnode.text if dnode is not None else "")[:350]
            if title and dt and dt >= cutoff:
                items.append({"src": src, "date": dt.strftime("%d %b"), "title": title, "desc": desc, "link": (link or "").strip(), "dt": dt})
    items.sort(key=lambda i: i["dt"], reverse=True)
    return items[:60]


def news_post(topic=""):
    today = datetime.date.today().strftime("%d %b %Y")
    items = feed_items(14 if topic else 3)
    if topic:
        words = [w.lower() for w in re.findall(r"[A-Za-z0-9]{4,}", topic)]
        items = [i for i in items if any(w in (i["title"] + " " + i["desc"]).lower() for w in words)][:15]
    if len(items) >= (2 if topic else 3):
        listing = "\n".join(f"[{n}] {i['src']} | {i['date']} | {i['title']} | {i['desc']}" for n, i in enumerate(items, 1))
        goal = (f"a SPECIAL breaking-update carousel about: {topic}" if topic else "today's digital marketing update carousel")
        prompt = (f"Today is {today}. Build {goal}.\nUse ONLY the news items below (do not add facts from memory). Pick the 3-5 most important for "
                  "Indian digital marketers and beginners, merge duplicates, explain what changed, why it matters and what to do. "
                  "Name the source (domain) of each update in the caption. If fewer than 3 items are really relevant, return {\"skip\": true}.\n\nNEWS ITEMS:\n" + listing)
        system = NEWS_SYS.replace("Use Google Search to find REAL", "You are given REAL").split("Each update gets:")
        system = system[0].split("You are given REAL")[0] + "You are given REAL news items (below, from official blogs and trade sites). Never invent updates or details. Each update gets:" + system[1]
        post = _ask(system, prompt, search=False)
    else:  # RSS gave too little: try Google Search grounding (needs a Gemini plan that includes it), else skip the day
        try:
            prompt = (f"Today is {today}. Build a special carousel about: {topic}. Search for the official announcement. If you cannot confirm it, return {{\"skip\": true}}."
                      if topic else f"Today is {today}. Build today's digital marketing update carousel.")
            post = _ask(NEWS_SYS, prompt, search=True)
        except Exception as e:
            print("No feed items and grounding unavailable:", str(e)[:150])
            return {"skip": True}
    if not post.get("skip"):
        post["next_title"] = "Tomorrow's marketing update"
        post["cta_prompt"] = "Which update will you try first? Tell me in the comments."
    return post


def more_lessons(module, count, existing):
    prompt = (f"The course is a complete digital marketing course for Indian beginners. Add {count} NEW lessons for a module called '{module}'. "
              f"Existing lesson titles (do not repeat): {'; '.join(existing)}.\n"
              'Return ONLY JSON: {"lessons":[{"title":"...","focus":"comma separated list of what must be covered"}]}')
    for _ in range(3):
        try:
            data = _parse(_gemini(COURSE_SYS.split("HOOK FORMULAS")[0], prompt, search=False))
            ls = [l for l in data["lessons"] if l.get("title") and l.get("focus")]
            if ls:
                return ls
        except (ValueError, KeyError, json.JSONDecodeError):
            pass
    raise RuntimeError("Could not generate lessons")
