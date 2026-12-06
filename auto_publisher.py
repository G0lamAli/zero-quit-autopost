#!/usr/bin/env python3
"""
100% Free Multi-Channel Auto-Publisher (YouTube Shorts + Facebook Reels + Instagram Reels)
Reads the next READY row for a given Channel from Google Sheets, downloads the MP4 from
Google Drive, publishes to YouTube Shorts, Facebook Page Reels, and Instagram Reels,
and updates the Sheet row to POSTED with live timestamps and links.
"""

import io
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone

import requests
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

# ---------------------------------------------------------------------------
# Environment Configuration (set via GitHub Actions Secrets)
# ---------------------------------------------------------------------------
CHANNEL_NAME = os.environ.get("CHANNEL_NAME", "ZERO QUIT").strip()
SPREADSHEET_ID = os.environ["GOOGLE_SPREADSHEET_ID"].strip()
SHEET_TAB = os.environ.get("SHEET_TAB", "Queue")

# Google Service Account JSON (for reading/updating Google Sheet & downloading from Drive)
SA_JSON = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])

# Per-channel credentials prefix: ZERO_QUIT_* or HYPE_REEL_*
PREFIX = os.environ.get("CHANNEL_SECRET_PREFIX", "ZERO_QUIT").strip()

YT_CLIENT_ID = os.environ.get(f"{PREFIX}_YT_CLIENT_ID", "").strip()
YT_CLIENT_SECRET = os.environ.get(f"{PREFIX}_YT_CLIENT_SECRET", "").strip()
YT_REFRESH_TOKEN = os.environ.get(f"{PREFIX}_YT_REFRESH_TOKEN", "").strip()

META_PAGE_ID = os.environ.get(f"{PREFIX}_FB_PAGE_ID", "").strip()
META_PAGE_TOKEN = os.environ.get(f"{PREFIX}_FB_PAGE_TOKEN", "").strip()
META_IG_USER_ID = os.environ.get(f"{PREFIX}_IG_USER_ID", "").strip()

GRAPH_API_VERSION = "v21.0"


def get_google_services():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive.readonly",
    ]
    creds = service_account.Credentials.from_service_account_info(SA_JSON, scopes=scopes)
    sheets = build("sheets", "v4", credentials=creds)
    drive = build("drive", "v3", credentials=creds)
    return sheets, drive


def find_next_ready_row(sheets_svc):
    rng = f"{SHEET_TAB}!A2:L500"
    res = sheets_svc.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range=rng).execute()
    rows = res.get("values", [])
    for idx, row in enumerate(rows, start=2):
        # Pad row to 12 columns
        padded = row + [""] * (12 - len(row))
        ch = padded[1].strip()
        status = padded[2].strip().upper()
        file_id = padded[6].strip()
        if ch.lower() == CHANNEL_NAME.lower() and status == "READY" and file_id:
            return idx, {
                "id": padded[0],
                "channel": ch,
                "status": status,
                "yt_title": padded[3].strip(),
                "caption": padded[4].strip(),
                "yt_description": padded[5].strip(),
                "drive_file_id": file_id,
                "drive_link": padded[7].strip(),
            }
    return None, None


def download_from_drive(drive_svc, file_id, dest_path):
    request = drive_svc.files().get_media(fileId=file_id)
    with io.FileIO(dest_path, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    size_mb = os.path.getsize(dest_path) / (1024 * 1024)
    print(f"Downloaded Drive file {file_id} ({size_mb:.2f} MB) -> {dest_path}")


def upload_youtube_short(video_path, title, description):
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and YT_REFRESH_TOKEN):
        print("YouTube credentials not set; skipping YouTube upload.")
        return "SKIPPED (no YT creds)"

    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds)

    if "#shorts" not in title.lower() and "#shorts" not in description.lower():
        description = f"{description}\n\n#shorts"

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "categoryId": "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid_id = resp["id"]
    url = f"https://youtube.com/shorts/{vid_id}"
    print(f"YouTube Short published: {url}")
    return url


def upload_facebook_reel(video_path, caption):
    if not (META_PAGE_ID and META_PAGE_TOKEN):
        print("Facebook Page credentials not set; skipping FB Reel.")
        return "FB: SKIPPED"

    base = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{META_PAGE_ID}/video_reels"
    # Step 1: Start upload session
    r1 = requests.post(
        base,
        data={"upload_phase": "start", "access_token": META_PAGE_TOKEN},
        timeout=30,
    )
    r1.raise_for_status()
    data1 = r1.json()
    video_id = data1["video_id"]
    upload_url = data1["upload_url"]

    # Step 2: Upload binary video bytes
    file_size = os.path.getsize(video_path)
    with open(video_path, "rb") as vf:
        r2 = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {META_PAGE_TOKEN}",
                "offset": "0",
                "file_size": str(file_size),
            },
            data=vf,
            timeout=180,
        )
    r2.raise_for_status()

    # Step 3: Publish Reel
    r3 = requests.post(
        base,
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
            "access_token": META_PAGE_TOKEN,
        },
        timeout=60,
    )
    r3.raise_for_status()
    print(f"Facebook Reel published: video_id={video_id}")
    return f"FB: OK ({video_id})"


def upload_instagram_reel(drive_file_id, caption):
    if not (META_IG_USER_ID and META_PAGE_TOKEN):
        print("Instagram credentials not set; skipping IG Reel.")
        return "IG: SKIPPED"

    # Direct public download URL from Google Drive (requires Drive folder set to 'Anyone with the link can view')
    video_url = f"https://drive.google.com/uc?export=download&id={drive_file_id}"
    create_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{META_IG_USER_ID}/media"
    r1 = requests.post(
        create_url,
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": META_PAGE_TOKEN,
        },
        timeout=60,
    )
    r1.raise_for_status()
    creation_id = r1.json()["id"]

    # Poll until Instagram finishes processing the video
    status_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{creation_id}"
    for _ in range(30):
        time.sleep(6)
        st = requests.get(
            status_url,
            params={"fields": "status_code", "access_token": META_PAGE_TOKEN},
            timeout=30,
        ).json()
        code = st.get("status_code", "")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Instagram processing error: {st}")

    pub_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{META_IG_USER_ID}/media_publish"
    r2 = requests.post(
        pub_url,
        data={"creation_id": creation_id, "access_token": META_PAGE_TOKEN},
        timeout=60,
    )
    r2.raise_for_status()
    media_id = r2.json()["id"]
    print(f"Instagram Reel published: media_id={media_id}")
    return f"IG: OK ({media_id})"


def update_sheet_row(sheets_svc, row_idx, status, yt_link, meta_status):
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sheets_svc.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=f"{SHEET_TAB}!C{row_idx}",
        valueInputOption="USER_ENTERED",
        body={"values": [[status]]},
    ).execute()
    sheets_svc.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=f"{SHEET_TAB}!J{row_idx}:L{row_idx}",
        valueInputOption="USER_ENTERED",
        body={"values": [[now_str, yt_link, meta_status]]},
    ).execute()


def main():
    sheets_svc, drive_svc = get_google_services()
    row_idx, item = find_next_ready_row(sheets_svc)
    if not item:
        print(f"No READY videos found for channel '{CHANNEL_NAME}'. Exiting cleanly.")
        return

    print(f"Processing Row {row_idx} [{item['channel']}]: {item['yt_title']}")
    with tempfile.TemporaryDirectory() as tmpdir:
        local_mp4 = os.path.join(tmpdir, f"{item['drive_file_id']}.mp4")
        download_from_drive(drive_svc, item["drive_file_id"], local_mp4)

        yt_result = upload_youtube_short(local_mp4, item["yt_title"], item["yt_description"])
        fb_result = upload_facebook_reel(local_mp4, item["caption"])
        ig_result = upload_instagram_reel(item["drive_file_id"], item["caption"])

        update_sheet_row(sheets_svc, row_idx, "POSTED", yt_result, f"{fb_result} | {ig_result}")
        print(f"Row {row_idx} marked POSTED!")


if __name__ == "__main__":
    main()
