# 100% Free Auto-Post Setup Guide (ZERO QUIT & GTAXIS — YouTube Shorts + FB Reels + IG Reels)

This kit automatically publishes 3 videos/day per channel (**2:00 PM, 8:00 PM, 1:00 AM Bangladesh Time**) directly from your **Google Drive + Master Auto-Post Queue Google Sheet** — zero manual downloading, zero copy-pasting, $0/month forever.

---

## Step 1: Create a Free Private GitHub Repo (2 Minutes)
1. Go to https://github.com/new and create a **Private** repository (e.g., `zero-quit-gtaxis-autopost`).
2. Unzip `zero_quit_gtaxis_autopost_kit.zip` and upload all files (including `.github/workflows/daily_autopost.yml`, `auto_publisher.py`, `requirements.txt`) to your repo.

---

## Step 2: Google Service Account (So GitHub Can Read Your Sheet & Drive) (5 Minutes)
1. Open https://console.cloud.google.com/ → Create a project (e.g., `AutoPostStudio`).
2. Enable **Google Sheets API**, **Google Drive API**, and **YouTube Data API v3**.
3. Go to **IAM & Admin → Service Accounts → Create Service Account** → Create & download a **JSON key**.
4. Copy the service account's email address (looks like `autopost@project.iam.gserviceaccount.com`).
5. In Google Drive, share your **`Auto-Post Content Studio`** folder with that email as **Editor**.
   - Also set the **`ZERO QUIT`** and **`GTAXIS`** video subfolders to **"Anyone with the link → Viewer"** (required so Instagram's server can fetch the MP4 URL).

---

## Step 3: YouTube OAuth Refresh Token (Once Per Channel) (5 Minutes)
1. In Google Cloud Console → **APIs & Services → Credentials → Create OAuth Client ID (Web Application)** → Add Authorized Redirect URI: `https://developers.google.com/oauthplayground`.
2. Open https://developers.google.com/oauthplayground → Click the gear icon (top right) → Check **Use your own OAuth credentials** → Paste your Client ID & Client Secret.
3. On the left, select `https://www.googleapis.com/auth/youtube.upload` → Click **Authorize APIs** → Sign in with your **ZERO QUIT** YouTube account → Click **Exchange authorization code for tokens** → Copy the **Refresh Token**.
4. Repeat step 3 signing into your **GTAXIS** YouTube channel to get its Refresh Token.

---

## Step 4: Facebook Page & Instagram Reels Token (Once Per Brand) (8 Minutes)
1. Make sure each Instagram account is switched to a **Professional (Creator/Business)** account and linked to its Facebook Page.
2. Open https://developers.facebook.com/ → Create an App (Type: **Business**) → Open **Graph API Explorer**.
3. Select permissions: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`.
4. Generate a User Token → Exchange it in **Access Token Debugger** for a **Long-Lived Page Access Token** (never expires for Pages!).
5. Copy your **FB Page ID**, **Page Access Token**, and **IG User ID** (found via `GET /{page_id}?fields=instagram_business_account`) for both **ZERO QUIT** and **GTAXIS**.

---

## Step 5: Paste Secrets Into GitHub (3 Minutes)
Go to your GitHub repo → **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret Name | Value |
| :--- | :--- |
| `GOOGLE_SPREADSHEET_ID` | The ID from your Master Auto-Post Queue Sheet URL |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Full contents of the downloaded Service Account `.json` file |
| `ZERO_QUIT_YT_CLIENT_ID` | Google OAuth Client ID |
| `ZERO_QUIT_YT_CLIENT_SECRET` | Google OAuth Client Secret |
| `ZERO_QUIT_YT_REFRESH_TOKEN` | ZERO QUIT YouTube Refresh Token |
| `ZERO_QUIT_FB_PAGE_ID` | ZERO QUIT Facebook Page ID |
| `ZERO_QUIT_FB_PAGE_TOKEN` | ZERO QUIT Long-Lived Page Token |
| `ZERO_QUIT_IG_USER_ID` | ZERO QUIT Instagram Business Account ID |
| `GTAXIS_YT_CLIENT_ID` | Same or 2nd Google OAuth Client ID |
| `GTAXIS_YT_CLIENT_SECRET` | Same or 2nd Google OAuth Client Secret |
| `GTAXIS_YT_REFRESH_TOKEN` | GTAXIS YouTube Refresh Token |
| `GTAXIS_FB_PAGE_ID` | GTAXIS Facebook Page ID |
| `GTAXIS_FB_PAGE_TOKEN` | GTAXIS Long-Lived Page Token |
| `GTAXIS_IG_USER_ID` | GTAXIS Instagram Business Account ID |

*(Tip: You can leave FB/IG or GTAXIS secrets empty at first to test YouTube-only on ZERO QUIT! The script automatically skips any platform whose secrets aren't filled in yet.)*

---

## Step 6: Test & Forget!
1. Go to your GitHub repo → **Actions → Daily Multi-Channel Auto-Post → Run workflow**.
2. Watch it pick up the first `READY` video from your Google Sheet, publish it, and mark the row `POSTED`!
3. From now on, whenever I generate new videos for **ZERO QUIT** or **GTAXIS**, I will upload them straight into their Drive folder and add the `READY` rows to your Sheet — and GitHub Actions will auto-post them every day at **2 PM, 8 PM, and 1 AM BD time**!
