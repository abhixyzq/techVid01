"""YouTube uploads are enabled only by the scheduled job."""
import json
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), "IST")
SCOPES = ["https://www.googleapis.com/auth/youtube." + scope
          for scope in ("upload", "readonly")]


def publish_time(now, edition):
    target = now.astimezone(IST).replace(hour={"morning": 8, "evening": 18}[edition],
                                       minute=0, second=0, microsecond=0)
    if not timedelta(minutes=5) < target - now <= timedelta(hours=2):
        raise RuntimeError("Outside the release window. No upload.")
    return target


def connect(raw):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    token = json.loads(raw)
    credentials = Credentials.from_authorized_user_info(token, SCOPES)
    yt = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    channels = yt.channels().list(part="contentDetails", mine=True).execute()["items"]
    if len(channels) != 1 or channels[0]["id"] != token["channel_id"]:
        raise RuntimeError("Check the selected YouTube channel.")
    playlist = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    return yt, playlist


def recent(yt, playlist, marker, past=None):
    rows = yt.playlistItems().list(part="snippet", playlistId=playlist,
                                   maxResults=50).execute()["items"]
    links = set()
    for row in rows:
        desc = row["snippet"].get("description", "").splitlines()
        if marker in desc:
            raise RuntimeError("This edition is already on the channel. Upload cancelled.")
        if past is not None and desc and desc[0].startswith("techVid01/"):
            past.extend(line.split(" · ", 1)[1] for line in desc if " · " in line and line[:1].isdigit())
        links.update(line.strip() for line in desc if line.startswith("https://"))
    return links


def send(yt, playlist, meta, video):
    from googleapiclient.http import MediaFileUpload

    recent(yt, playlist, meta["marker"])
    target = publish_time(datetime.now(IST), meta["edition"])
    if target.isoformat() != meta["release"]:
        raise RuntimeError("Edition date changed. No upload.")
    body = {
        "snippet": {"title": meta["title"], "description": meta["description"],
                    "categoryId": "28", "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
        "status": {"privacyStatus": "private",
                   "publishAt": target.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")}
    }
    request = yt.videos().insert(part="snippet,status", body=body,
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", resumable=True))
    response = None
    while response is None:
        _, response = request.next_chunk(num_retries=3)
    print("Uploaded https://youtu.be/" + response["id"])
    status = response.get("status", {})
    stamp = status.get("publishAt")
    if not stamp or datetime.fromisoformat(stamp) != target:
        raise RuntimeError("Check scheduling in Studio before any retry.")
    print("Scheduled for", target.isoformat())
