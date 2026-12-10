# Getting web chats out of Claude, ChatGPT and Gemini

Web chats live on the provider's servers, so the user has to request an export. Do as much of it yourself as you can:

1. If you have any tool that can open and click web pages (a browser extension, Chrome DevTools, Playwright, a built-in browser), open the page below and click through the steps.
2. Stop and hand over — writing out the exact remaining clicks — when you reach any of these. The user replies "done", then you continue.
   - a login page, or a code / email confirmation (never type passwords or codes)
   - "we'll email you when it's ready" — the user opens the email and clicks the download link
   - you have no browser tool at all — give all the steps
3. After the download, run `whoami.py find-exports`. It looks in the Downloads folder, recognises the export by its contents and imports it. Several zip files from one export are fine — import each one.

Buttons get renamed from time to time. If a label below does not match, look for the closest wording; if you cannot find it, give the user the steps below as text.

## Claude (claude.ai)

Steps (web or desktop app, not the phone app):

1. Open `https://claude.ai/settings/data-privacy-controls`
2. Click **Export data**, then confirm.
3. Wait for the email from Anthropic and click its download link. The link expires after 24 hours and may work only once — download right away.
4. Newer exports first download a small `manifest-….json` that lists several zips (`conversations-000.zip`, …). Download the `conversations-…` zips; the others are optional.

## ChatGPT (chatgpt.com)

1. Open `https://chatgpt.com/#settings/DataControls` (or profile menu → Settings → Data controls).
2. Next to **Export data**, click **Export**, then **Confirm export**.
3. Wait for the email (minutes to several days for big accounts) and click **Download data export**. The link expires after 24 hours and needs the same account logged in.
4. Big accounts get several zips; download all of them.

Business / Enterprise workspaces cannot export by themselves — tell the user to ask their admin, and continue without it.

## Gemini (gemini.google.com)

Gemini chats come through Google Takeout as "My Activity":

1. Open `https://takeout.google.com/`
2. Click **Deselect all**.
3. Scroll to **My Activity**, tick it, click **All activity data included**, click **Deselect all** in that window, tick only **Gemini Apps**, click **OK**.
4. On the same row click **Multiple formats** and set activity records to **JSON** (HTML also works if JSON is not offered).
5. **Next step** → Export once → .zip → **Create export**.
6. Wait for the email from Google (usually minutes) and download the zip.

The folder names inside the zip follow the account language (for example `我的活動` instead of `My Activity`); the importer handles that.
