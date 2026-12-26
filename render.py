"""Render one narrated 720p card per story, then check the encoded streams."""
import asyncio
import json
import re
from functools import lru_cache
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont, features

OUT = Path("output")
BASE = Path("/usr/share/fonts/truetype/noto")
ACCENTS = ["#58e3cc", "#ffbc65", "#a6bdff", "#fcaaae", "#9dec86"]


@lru_cache(maxsize=64)
def font(size, bold=False, latin=False):
    weight = "Bold" if bold else "Regular"
    family = "NotoSans" if latin else "NotoSansDevanagari"
    return ImageFont.truetype(str(BASE / f"{family}-{weight}.ttf"), size)


def runs(text, face):
    for run in re.findall(r"[\u0900-\u097f\u200c\u200d]+|[^\u0900-\u097f\u200c\u200d]+", text):
        if "\u0900" <= run[0] <= "\u097f":
            yield run, face
        else:
            yield run, font(int(face.size * .89), "Bold" in face.path, True)


def measure(draw, text, face):
    return sum(draw.textlength(run, font=f) for run, f in runs(text, face))


def paint(draw, xy, text, face, color):
    x, y = xy
    for run, f in runs(text, face):
        draw.text((x, y+face.size), run, font=f, anchor="ls", fill=color)
        x += draw.textlength(run, font=f)



def fit(draw, text, width, height, maximum, bold=False):
    for size in range(maximum, 17, -2):
        face = font(size, bold)
        lines = [""]
        for word in text.split():
            trial = (lines[-1] + " " + word).strip()
            if measure(draw, trial, face) > width:
                lines.append(word)
            else:
                lines[-1] = trial
        line_gap = int(1.48 * size)
        if len(lines)*line_gap <= height and all(measure(draw, l, face) <= width for l in lines):
            return face, lines, line_gap
    raise ValueError("Story text does not fit")


def card(story, index, count, label, date, dest):
    if not features.check("raqm"):
        raise RuntimeError("Hindi font shaping unavailable")
    image = Image.new("RGB", (1280, 720), "#091425")
    d = ImageDraw.Draw(image)
    accent = ACCENTS[index]
    d.rounded_rectangle((68, 48, 111, 91), 10, fill=accent)
    d.polygon([(85, 59), (85, 80), (100, 69)], fill="#091425")
    d.text((130, 50), "TECHVID  /  01", font=font(29, True, True), fill="white")
    banner = f"{label}    /    {date}"
    paint(d, (1206-measure(d, banner, font(27)), 52), banner, font(27), "#b6c9df")
    d.line((70, 120, 1210, 120), fill="#344359", width=2)
    paint(d, (70, 151), f"टेक खबरें     {index+1:02}  /  {count:02}", font(32, True), accent)
    with_detail = bool(story["detail"])
    for field, top, height, size in [("title", 222, 222 if with_detail else 324, 60),
                                     ("detail", 457, 130, 32)]:
        if story[field]:
            face, lines, step = fit(d, story[field], 1134, height, size, field == "title")
            for n, line in enumerate(lines):
                paint(d, (70, top + n*step), line, face,
                      "#f3f7ff" if field == "title" else "#bdccdf")
    paint(d, (70, 617), "स्रोत   /   " + story["source"], font(25), accent)
    for i in range(count):
        start = 70 + i*1140//count
        d.rectangle((start, 677, start+1140//count-9, 682), fill=accent if i<=index else "#304057")
    image.save(dest)


async def speak(script, path, offline):
    if not offline:
        try:
            await asyncio.wait_for(edge_tts.Communicate(script, "hi-IN-SwaraNeural").save(str(path)), 40)
            if path.stat().st_size > 1000:
                return path
        except Exception as exc:
            print("Edge TTS unavailable:", type(exc).__name__)
        return None
    wav = path.with_suffix(".wav")
    subprocess.run(["espeak-ng", "-v", "hi", "-s", "145", "-w", str(wav), "--stdin"],
                   input=script.encode(), check=True)
    return wav


async def render(stories, label, date):
    OUT.mkdir(exist_ok=True)
    scripts = []
    for i, story in enumerate(stories):
        intro = f"नमस्कार। आप सुन रहे हैं टेक विड ज़ीरो वन। पेश हैं {label}। " if not i else ""
        ending = " पूरी खबरों के लिंक विवरण में हैं। धन्यवाद।" if i == len(stories)-1 else ""
        headline = story["title"].rstrip("।.")
        scripts.append(f"{intro}खबर नंबर {i+1}। {headline}। {story['detail']}{ending}")
        card(story, i, len(stories), label, date, OUT / f"{i}.png")
    (OUT/"script.txt").write_text("\n\n".join(scripts), encoding="utf-8")
    for offline in (False, True):
        clips = []
        for i, script in enumerate(scripts):
            audio = await speak(script, OUT / f"{i}.mp3", offline)
            if not audio:
                break
            clips.append(audio)
        if len(clips) == len(scripts):
            break
    print("Voice:", "eSpeak Hindi" if offline else "Swara")
    ff = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for i, audio in enumerate(clips):
        subprocess.run(ff + ["-loop", "1", "-framerate", "24", "-i", str(OUT/f"{i}.png"),
            "-i", str(audio), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur=0.45",
            "-ar", "48000", "-ac", "1", "-c:a", "aac", "-c:v", "libx264", "-preset", "veryfast",
            "-tune", "stillimage", "-pix_fmt", "yuv420p", "-shortest", str(OUT/f"{i}.mp4")], check=True)
    listing = OUT / "segments.txt"
    listing.write_text("".join(f"file '{i}.mp4'\n" for i in range(len(clips))))
    video = OUT / "news.mp4"
    subprocess.run(ff + ["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                         "-movflags", "+faststart", str(video)], check=True)
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                               "-of", "json", str(video)]))
    streams = {s["codec_type"]: s for s in probe["streams"]}
    v, a = streams["video"], streams["audio"]
    length = float(v["duration"])
    if (v["width"], v["height"], v["codec_name"], a["codec_name"]) != (1280, 720, "h264", "aac") or (
            length < 2*len(stories) or abs(length-float(a["duration"])) > 2):
        raise RuntimeError("Invalid video or mismatched stream durations")
    subprocess.run(ff + ["-xerror", "-i", str(video), "-f", "null", "-"], check=True)
    print("Verified H.264 + AAC, 1280x720,", round(length, 1), "seconds")
    return video
