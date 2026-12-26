import asyncio
import json
import os
import re
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import edge_tts
import feedparser
from deep_translator import GoogleTranslator
from PIL import Image, ImageDraw, ImageFont

IST = ZoneInfo("Asia/Kolkata")
OUT = Path("output")
OUT.mkdir(exist_ok=True)
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"
FEEDS = [
    ("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
]

def run(*args):
    subprocess.run(args, check=True)

def get_stories():
    stories = []
    seen = set()
    now = time.time()
    for source, url in FEEDS:
        feed = feedparser.parse(url, request_headers={"User-Agent": "TechVid01/1.0"})
        if feed.bozo and not feed.entries:
            print(f"Feed unavailable: {source}: {feed.bozo_exception}")
            continue
        for item in feed.entries:
            published = item.get("published_parsed") or item.get("updated_parsed")
            if not published or not item.get("link"):
                continue
            age = now - __import__("calendar").timegm(published)
            title = re.sub(r"\s+", " ", item.get("title", "")).strip()
            if not title or title.lower() in seen or not 0 <= age <= 86400:
                continue
            seen.add(title.lower())
            stories.append((time.mktime(published), source, title, item.link))
    stories.sort(reverse=True)
    if len(stories) < 3:
        raise RuntimeError("Fewer than three recent stories; refusing to publish stale or incomplete news.")
    return stories[:5]

def wrap(draw, text, font, width):
    lines, current = [], ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if draw.textlength(candidate, font=font) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines

async def make_video():
    stories = get_stories()
    translator = GoogleTranslator(source="auto", target="hi")
    title_font = ImageFont.truetype(FONT, 55)
    small = ImageFont.truetype(FONT, 30)
    segments = []
    sources = []
    for index, (_, source, title, link) in enumerate(stories, 1):
        hindi = translator.translate(title)
        if not hindi:
            raise RuntimeError("Translation failed")
        narration = f"खबर नंबर {index}। {hindi}। स्रोत: {source}।"
        audio = OUT / f"voice{index}.mp3"
        image = OUT / f"slide{index}.png"
        video = OUT / f"segment{index}.mp4"
        await edge_tts.Communicate(narration, "hi-IN-SwaraNeural").save(str(audio))
        canvas = Image.new("RGB", (1280, 720), "#0b1528")
        draw = ImageDraw.Draw(canvas)
        draw.text((75, 55), "टेक खबरें  |  TECHVID01", font=small, fill="#55d8f4")
        draw.text((75, 125), f"खबर {index}", font=small, fill="#ffc857")
        lines = wrap(draw, hindi, title_font, 1120)
        if len(lines) > 6:
            raise RuntimeError("Headline too long for slide")
        y = 200
        for line in lines:
            draw.text((75, y), line, font=title_font, fill="white")
            y += 70
        draw.text((75, 635), f"Source: {source}", font=small, fill="#b4c4d8")
        canvas.save(image)
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-i", str(image),
            "-i", str(audio), "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
            "-r", "24", "-c:a", "aac", "-shortest", str(video))
        segments.append(video)
        sources.append(f"{index}. {source}: {title}\n{link}")
    listing = OUT / "segments.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in segments), encoding="utf-8")
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
        "-i", str(listing), "-c", "copy", str(OUT / "news.mp4"))
    (OUT / "sources.txt").write_text("\n\n".join(sources), encoding="utf-8")

def upload():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    raw = os.environ.get("YOUTUBE_TOKEN_JSON")
    if not raw:
        print("No YouTube credentials configured; video generated only.")
        return
    token = json.loads(raw)
    credentials = Credentials.from_authorized_user_info(token, ["https://www.googleapis.com/auth/youtube.upload"])
    now = datetime.now(IST)
    edition = os.environ.get("EDITION", "preview")
    if edition not in ("morning", "evening"):
        raise RuntimeError("Upload requires morning or evening edition")
    target = now.replace(hour=8 if edition == "morning" else 18, minute=0, second=0, microsecond=0)
    if target <= now + timedelta(minutes=5):
        raise RuntimeError("Too late to schedule this edition safely; upload skipped.")
    description = "आज की टेक खबरें।\n\nस्रोत और मूल समाचार:\n" + (OUT / "sources.txt").read_text(encoding="utf-8")
    body = {
        "snippet": {"title": f"आज की टेक खबरें | {now:%d-%m-%Y} | " + ("सुबह" if edition == "morning" else "शाम"),
                    "description": description[:5000], "categoryId": "28", "defaultLanguage": "hi"},
        "status": {"privacyStatus": "private", "publishAt": target.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                   "selfDeclaredMadeForKids": False}
    }
    request = build("youtube", "v3", credentials=credentials).videos().insert(
        part="snippet,status", body=body, media_body=MediaFileUpload(str(OUT / "news.mp4"), chunksize=-1, resumable=True))
    response = None
    while response is None:
        _, response = request.next_chunk()
    print("Scheduled video:", "https://www.youtube.com/watch?v=" + response["id"])

if __name__ == "__main__":
    asyncio.run(make_video())
    if os.environ.get("UPLOAD", "false").lower() == "true":
        upload()
