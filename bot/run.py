"""CLI:  python -m bot.run extend --module "Advanced SEO" --count 10
          python -m bot.run build --track course|news [--sample] [--lesson N]
        python -m bot.run send --dir posts/<folder>"""
import argparse, datetime, json, os, re
from pathlib import Path
from .render import CFG, ROOT, render_post

STATE = ROOT / "state.json"


def out(k, v):
    print(f"{k}={v}")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"{k}={v}\n")


def lessons():
    cur = json.loads((ROOT / "curriculum.json").read_text())
    return [(m["name"], l) for m in cur["modules"] for l in m["lessons"]]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def caption(post):
    tags = " ".join("#" + t.lstrip("#") for t in post.get("hashtags", [])[: CFG["max_hashtags"]])
    return f"{post['caption'].strip()}\n\nFollow {CFG['handle']} for the full {CFG['course_name']} 🚀\n\n{tags}"[:2200]


def build(a):
    from . import content
    state = json.loads(STATE.read_text())
    today = datetime.date.today().isoformat()
    meta = {"track": a.track}
    if a.track == "course":
        ls = lessons()
        n = a.lesson - 1 if a.lesson else state["course_next"]
        if n >= len(ls):
            print("Course finished! Add more lessons to curriculum.json")
            return out("skip", "true")
        module, lesson = ls[n]
        nxt = ls[n + 1][1]["title"] if n + 1 < len(ls) else "Revision & Q&A"
        if a.sample:
            post = json.loads((ROOT / "samples" / "lesson_001.json").read_text())
        else:
            post = content.course_lesson(n + 1, module, lesson, nxt, [h["title"] for h in state["history"][-5:]])
        meta.update(lesson=n + 1, title=lesson["title"])
        folder = f"{today}-course-{n + 1:03d}-{slug(lesson['title'])}"
    else:
        post = content.news_post(a.topic or "")
        if post.get("skip"):
            print("Not enough real updates today; skipping.")
            return out("skip", "true")
        meta["title"] = post["title"]
        folder = f"{today}-news-{slug(post['title'])}"
    d = ROOT / "posts" / folder
    count, warns = render_post(post, d)
    for w in warns:
        print("WARNING:", w)
    meta.update(caption=caption(post), count=count)
    (d / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    (d / "post.json").write_text(json.dumps(post, indent=1, ensure_ascii=False))
    out("skip", "false")
    out("dir", f"posts/{folder}")


def send(a):
    from .telegram import send_carousel
    d = ROOT / a.dir if not Path(a.dir).is_absolute() else Path(a.dir)
    meta = json.loads((d / "meta.json").read_text())
    send_carousel(d, meta["title"], meta["caption"], meta["track"])
    print("Sent to Telegram")
    state = json.loads(STATE.read_text())
    if meta["track"] == "course":
        state["course_next"] = meta["lesson"]
    state["history"].append({"date": datetime.date.today().isoformat(), "track": meta["track"], "title": meta["title"]})
    state["history"] = state["history"][-60:]
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))


def extend(a):
    from . import content
    cur = json.loads((ROOT / "curriculum.json").read_text())
    existing = [l["title"] for m in cur["modules"] for l in m["lessons"]]
    new = content.more_lessons(a.module, a.count, existing)
    cur["modules"].append({"name": a.module, "lessons": new})
    (ROOT / "curriculum.json").write_text(json.dumps(cur, indent=1, ensure_ascii=False))
    print(f"Added {len(new)} lessons. Course now has {len(existing) + len(new)} lessons.")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("--track", choices=["course", "news"], required=True)
    b.add_argument("--sample", action="store_true")
    b.add_argument("--lesson", type=int)
    b.add_argument("--topic", default="")
    e = sp.add_parser("extend")
    e.add_argument("--module", required=True)
    e.add_argument("--count", type=int, default=10)
    q = sp.add_parser("send")
    q.add_argument("--dir", required=True)
    a = p.parse_args()
    {"build": build, "send": send, "extend": extend}[a.cmd](a)


if __name__ == "__main__":
    main()
