# Niche Radar (Python)

Watches RSS feeds, keeps posts that match your keywords, asks Gemini to score
buying intent (1-10), and sends the best leads to Telegram with the pain point
and a reply draft. Runs free on GitHub Actions every 3 hours.

## Setup (about 10 minutes)

1. **Make a PRIVATE repo** on GitHub and upload all these files.
2. Edit `config.yaml`: your feeds, keywords, `min_score` and `business_description`.
3. Get your keys:
   - Gemini API key: aistudio.google.com
   - Telegram: message @BotFather, send `/newbot`, copy the token. Then send any
     message to your bot and open `https://api.telegram.org/bot<TOKEN>/getUpdates`
     to find `"chat":{"id": ...}`.
4. In the repo go to **Settings > Secrets and variables > Actions** and add:
   `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
5. Go to **Settings > Actions > General > Workflow permissions** and choose
   **Read and write permissions** (the bot saves which posts it has seen).
6. Go to the **Actions** tab, open **Niche Radar**, click **Run workflow**.
   Tick **Dry run** first to see leads in the log without sending anything.

After that it runs by itself every 3 hours.

## Optional extras (add as secrets)

- **Email:** `SMTP_HOST`, `SMTP_PORT` (587), `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`, `EMAIL_TO`.
  Gmail needs an app password.
- **Google Sheets log:** `GOOGLE_SHEET_ID` and `GOOGLE_SERVICE_ACCOUNT_JSON`
  (the full JSON key of a service account). Share the sheet with the service
  account's email. Columns: Date, Score, Title, Link, Pain point, Suggested reply.

If email or Sheets fail, the Telegram alert is still sent.

## How it works

1. Read every feed. A feed that fails waits 10 s and tries once more. Feeds that
   fail twice are listed in ONE Telegram message.
2. Keep only posts with one of the keywords (per-feed keywords after `|`, else the default).
3. Skip posts seen before (`state/seen.json`). Only keyword matches are remembered,
   so widening your keywords later still finds old posts.
4. Gemini scores each post in small groups (`batch_size`, `batch_delay_seconds`).
   Primary model first, then the fallback model. If both fail, wait 30 s and try both again.
   Posts that still fail are listed in ONE Telegram message so no lead is lost.
5. Score >= `min_score` goes to Telegram. If Telegram rejects the formatting,
   the same lead is sent again as safe text.

## Tips

- **Too few alerts?** Lower `min_score` (try 4) or add broader keywords.
- **Rate limit (429) errors?** Set `batch_size: 1` or raise `batch_delay_seconds`.
  Free Gemini keys also have a daily limit. Some sites (like hnrss.org) block
  GitHub's shared servers; use fewer feeds or a longer schedule.
- **Model not found?** Change `primary_model` / `fallback_model` in `config.yaml`.
- **Start fresh:** run the workflow with **Clear seen** ticked.
- **Run on your computer:**
  `pip install -r requirements.txt`, set the env vars, run `python radar.py --dry-run`.
- **Tests:** `python -m pytest tests`
- GitHub pauses scheduled runs if a repo has no activity for 60 days. The bot's
  saved-state commits normally count, but if runs stop, click Run workflow once.
- Reddit is not included (no free RSS access from servers).
