"""Run locally with a Google OAuth desktop client file; never commit the generated token."""
from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    "client_secret.json", scopes=["https://www.googleapis.com/auth/youtube.upload"]
)
credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent")
with open("youtube_token.json", "w", encoding="utf-8") as file:
    file.write(credentials.to_json())
print("Created youtube_token.json. Store its entire contents as the GitHub Actions secret YOUTUBE_TOKEN_JSON.")
