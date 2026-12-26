"""Collect recent, dated Hindi technology reports. Never fetch article URLs."""
import calendar
import html
import re
import time
from difflib import SequenceMatcher
from urllib.parse import urlsplit

import feedparser
import requests
from bs4 import BeautifulSoup

FEEDS = [
    ("ABP Live", "https://www.abplive.com/technology/feed"),
    ("ABP Gadgets", "https://www.abplive.com/technology/gadgets/feed"),
]
for site in ("gadgets360.com", "livehindustan.com", "aajtak.in", "abplive.com"):
    FEEDS.append((site, "https://news.google.com/rss/search?q=site:" + site +
                  "%20(टेक्नोलॉजी%20OR%20स्मार्टफोन%20OR%20एआई%20OR%20सॉफ्टवेयर)%20when:1d&hl=hi&gl=IN&ceid=IN:hi"))


def clean(raw):
    plain = BeautifulSoup(html.unescape(raw), "html.parser").get_text(" ", strip=True)
    return " ".join(plain.replace("<", "").replace(">", "").split())


def similar(a, b):
    def norm(s):
        return re.sub(r"[^\w\u0900-\u097f ]", "", s.lower())
    a, b = norm(a), norm(b)
    ta, tb = set(a.split()), set(b.split())
    return (SequenceMatcher(None, a, b).ratio() > .74 or
            len(ta & tb) / max(1, len(ta | tb)) >= .55)


def hindi(text):
    return len(re.findall("[अ-ह]", text)) >= 7


def parse(row, source, now):
    date = row.get("published_parsed") or row.get("updated_parsed")
    link = row.get("link", "")
    if not date or not re.fullmatch(r'https://[^<>\s]{4,750}', link):
        return
    stamp = calendar.timegm(date)
    if not 0 <= now - stamp < 86400:
        return
    title = clean(row.get("title", ""))
    summary = ""
    if urlsplit(link).hostname == "news.google.com":
        title = title.rsplit(" - ", 1)[0]
        source = clean(row.get("source", {}).get("title", source))[:42]
    else:
        intro = clean(row.get("summary", ""))
        sentence = re.match(r"^(.{28,142}?[।!?])(?:\s|$)", intro)
        if sentence and hindi(sentence[1]) and not similar(title, sentence[1]):
            summary = sentence[1]
    if not re.search(
        r"फोन|मोबाइल|चिपसेट|एआई|सॉफ्टवेयर|इंटरनेट|साइबर|एंड्रॉयड|टेक्नोलॉजी|टेक्नॉलजी|"
        r"गूगल|डिजिटल|लैपटॉप|ऐप|व्हाट्सएप|वॉट्सऐप|चैटजीपीटी|रोबोट|टेलीकॉम|सैटेलाइट|"
        r"\b(ai|android|ios|apple|jio|airtel|openai|gemini|google|samsung|whatsapp|"
        r"chatgpt|5g|6g|iphone|microsoft|meta|oneplus|oppo|vivo|redmi|xiaomi|pixel)\b", title, re.I):
        return
    if re.search(r"\b(offer|deal|discount|cashback)s?\b|ऑफर|कैशबैक|धमाकेदार छूट", title, re.I):
        return
    # Drop redundant English SEO labels when the Hindi line stands on its own.
    prefix, sep, rest = title.partition(":")
    if sep and prefix.isascii() and hindi(rest) and re.search(r"फोन|मोबाइल|टेक्नोलॉजी|डिजिटल|एआई|साइबर|गूगल|ऐप", rest):
        title = rest.strip()
    if not hindi(title) or len(title) > 170 or re.search(
            r"advertorial|sponsored|खरीदें|राशिफल|लाइव स्कोर|सट्टा|डिस्काउंट|डील्स", title, re.I):
        return
    return dict(title=title, detail=summary, source=source, link=link, stamp=stamp)


def collect(used, past=()):
    now = time.time()
    pool = {}
    for name, url in FEEDS:
        try:
            response = requests.get(url, timeout=(5, 12), headers={"User-Agent": "techVid01/1.0 RSS"})
            response.raise_for_status()
            rows = feedparser.parse(response.content).entries
            for row in rows[:60]:
                story = parse(row, name, now)
                if story and story["link"] not in used:
                    pool.setdefault(story["link"], story)
            print(name, len(rows), "feed items,", len(pool), "eligible so far")
        except (requests.RequestException, ValueError, OverflowError) as exc:
            print(name, type(exc).__name__)
    selected = []
    for story in sorted(pool.values(), key=lambda s: s["stamp"] + 10800 * bool(s["detail"]), reverse=True):
        if any(similar(story["title"], t) for t in (*past, *(s["title"] for s in selected))):
            continue
        if sum(s["source"] == story["source"] for s in selected) >= 3:
            continue
        selected.append(story)
        if len(selected) == 5:
            break
    if not selected:
        raise RuntimeError("No recent Hindi tech news available. Skipping this edition.")
    return selected
