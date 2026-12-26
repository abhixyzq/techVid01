"""Run on your computer with a Google OAuth desktop client."""
import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from publishing import SCOPES


def main():
    flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not creds.refresh_token:
        raise RuntimeError("No refresh token. Repeat authorization with offline access.")
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    channels = yt.channels().list(part="snippet", mine=True).execute()["items"]
    if len(channels) != 1:
        raise RuntimeError("Select exactly one YouTube channel.")
    channel = channels[0]
    print("Selected channel:", channel["snippet"]["title"], channel["id"])
    if input("Save credentials for this channel? Type YES: ").strip() != "YES":
        return
    token = json.loads(creds.to_json())
    token["channel_id"] = channel["id"]
    token.pop("token", None)
    token.pop("expiry", None)
    dest = Path("youtube_token.json")
    dest.write_text(json.dumps(token), encoding="utf-8")
    dest.chmod(0o600)
    print("Save the contents of youtube_token.json as YOUTUBE_TOKEN_JSON in GitHub Actions secrets.")


if __name__ == "__main__":
    main()
