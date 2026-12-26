"""Preview by default. Only the scheduled main-branch workflow publishes."""
import asyncio
import json
import os
from datetime import datetime

from feeds import collect
from publishing import IST, connect, publish_time, recent, send
from render import OUT, render

LABELS = {"morning": "सुबह की सुर्खियाँ", "evening": "शाम की सुर्खियाँ", "preview": "आज की सुर्खियाँ"}


async def main():
    now = datetime.now(IST)
    edition = os.getenv("EDITION") or "preview"
    key = f"techVid01/{now:%Y-%m-%d}/{edition}"
    raw = os.getenv("YOUTUBE_TOKEN_JSON")
    publish = (bool(raw) and os.getenv("GITHUB_EVENT_NAME") == "schedule"
               and os.getenv("GITHUB_REF") == "refs/heads/main"
               and os.getenv("GITHUB_REPOSITORY") == "abhixyzq/techVid01")
    used = set()
    past = []
    release = None
    if publish:
        release = publish_time(now, edition).isoformat()
        yt, playlist = connect(raw)
        used = recent(yt, playlist, key, past)
    stories = collect(used, past)
    label = LABELS[edition]
    date = now.strftime("%d.%m.%Y")
    lines = []
    for i, s in enumerate(stories, 1):
        entry = f"{i}. {s['source']} · {s['title']}\n{s['link']}"
        if len("\n\n".join(lines + [entry]).encode()) > 4600:
            break
        lines.append(entry)
        print("Story", i, s["source"], s["title"])
    stories = stories[:len(lines)]
    sources = "\n\n".join(lines)
    meta = dict(edition=edition, marker=key, release=release,
                title=f"आज की टेक खबरें | {label} | {date}",
                description=f"{key}\n\n{label} • {date}\nस्वचालित हिंदी बुलेटिन और सिंथेटिक आवाज़।\n\nस्रोत\n{sources}")
    if len(meta["description"].encode()) > 5000:
        raise RuntimeError("Description too long for YouTube")
    OUT.mkdir(exist_ok=True)
    (OUT/"sources.txt").write_text(sources, encoding="utf-8")
    (OUT/"metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Selected", len(stories), "stories for", key)
    video = await render(stories, label, date)
    if publish:
        send(yt, playlist, meta, video)
    else:
        print("Preview only. No YouTube upload.")


if __name__ == "__main__":
    asyncio.run(main())
