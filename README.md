# techVid01: Hindi tech-news video automation

Creates short, narrated Hindi headline videos from recent BBC Technology and The Verge RSS entries. Each slide identifies its source; the description and generated artifact include source links. Translation and narration use free third-party services (Google Translate through deep-translator and Microsoft Edge TTS). They are unofficial integrations, can change or fail, and are not a guarantee of ongoing free availability. Review output: automatic translation can be inaccurate, and headlines alone do not provide full context.

## Preview
Open **Actions → Hindi tech news → Run workflow**, choose **preview**, and leave **upload** unchecked. Download the generated artifact from the run. No YouTube credentials are needed. Runs fail if fewer than three recent stories are found or a translation fails.

## Set up YouTube
An API key alone cannot upload videos. Enable YouTube Data API v3 in Google Cloud, configure OAuth consent, and create a **desktop application** OAuth client. If the OAuth app is in testing mode, add the channel's Google account as a test user. Download its credentials as `client_secret.json` on your own computer. Do not commit it or share it in chat.

Install Python and dependencies locally (`pip install -r requirements.txt`), then run `python authorize.py`. Sign in with the account controlling the intended channel and grant the YouTube upload permission. Store the entire contents of the generated `youtube_token.json` as the GitHub Actions repository secret `YOUTUBE_TOKEN_JSON` under Settings → Secrets and variables → Actions. Do not commit or send this token to anyone. Refresh tokens may expire or be revoked, especially for applications left in testing mode; repeat authorization if needed.

## Schedule
The workflow starts at 07:15 and 17:15 IST, creates a video, and schedules it for 08:00 or 18:00 IST respectively. If no secret exists it produces a preview only. If the run arrives too late, it skips upload instead of publishing at the wrong time. GitHub schedules can be delayed or missed, and YouTube processing or API quota can also prevent publication. Check Actions and YouTube Studio regularly. GitHub Actions usage and third-party services may have limits.

To test an upload, run the workflow manually with morning or evening and upload enabled, at least five minutes before the corresponding time on the same day. This schedules a public release; use preview first. Avoid rerunning a successful upload for the same edition because this version does not deduplicate uploads.

## Limitations
This initial version reads headlines, not full articles; translations, facts and licensing should be reviewed before publishing. It does not deduplicate stories across editions, verify claims, or guarantee exact publication time. Video uses static slides and synthetic narration. Only use sources and material you have rights to use.
