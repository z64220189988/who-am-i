---
name: who-am-i-sync
description: Update an existing who-am-i profile with the conversations the user has had since the last run — reads only what is new, from the sources the user picks, adds it to the topic notes, and changes the profile page only when something about the person really changed. Use when the user types /who-am-i-sync (or $who-am-i-sync), or asks to update / refresh their who-am-i profile.
---

# who-am-i-sync

Update the profile built by `/who-am-i` without reading everything again.

`SCRIPT` is `scripts/whoami.py` inside the sibling `who-am-i` skill folder (`../who-am-i/scripts/whoami.py` from this file). Find `PY` the same way as in that skill (Step 0). Follow the same rules: the user's language, the native multiple-choice tool when there is one, only the user's own words as evidence.

## Step 1 — is there a profile?

Run `PY SCRIPT status`. If `state` is empty or `data` is false, there is nothing to update: tell the user to run `/who-am-i` first and stop.

## Step 2 — what is new

1. Run `PY SCRIPT find-exports` quietly — it picks up any new web-chat export the user downloaded since last time.
2. Run `PY SCRIPT discover`. Each source has `new_since_last_run` (messages) and `new_conversations`. A source that was never read before counts everything as new.
3. If every source has 0 new messages, tell the user nothing new was found and stop.

## Step 3 — the only question

Ask one multi-select question: which sources to read this time. List only sources with new messages, each with its counts (for example "Antigravity — 12 conversations, 214 messages"); mark sources never read before as new. Pre-select all of them. The user may untick the ones they have not used recently to save tokens.

If the user already said which (for example `/who-am-i-sync all` or "only Antigravity"), skip the question.

## Step 4 — read only what is new

First add any newly ticked source to the saved list: `PY SCRIPT configure --sources <previous sources plus the new ones>`. Then run `PY SCRIPT extract --sources <chosen ids> --new`. The new messages are in `new_dir` (`~/who-am-i/corpus/new/`), split into chunks. Read every chunk and take notes exactly as in `/who-am-i` Step 5 (sub-agents if available), writing them to `~/who-am-i/notes/_chunks/new-<file name>.md`.

## Step 5 — update the topic notes

Add the new entries to the topic files in `~/who-am-i/notes/` (date · goal · what they did · what went wrong · how it was solved or reversed). Follow the "Record, don't judge" rule of `/who-am-i` Step 5: when the same thing comes up again, add the date and raise its count instead of adding a new judgment. Create a file for a new topic and add it to `INDEX.md`. When something contradicts an older entry, keep both and mark the new one as a reversal — the history of changing one's mind is part of the record.

## Step 6 — does the page need to change?

Compare the new notes with `~/who-am-i/data.json`. Change the page **only** when at least one of these is true:

- a view or habit in the portrait, drivers or decisions was overturned or is clearly no longer true
- something now appears again and again across dates and topics (a count that grew), so it has earned a place on the page; one or two new mentions never do (see "Only counts make a trait" in `/who-am-i` Step 7)
- a route changed, something was reversed, or a final decision was made (add a timeline point by the `/who-am-i` Step 7 timeline rules; keep 8–12 points, dropping the least important one when it goes over 12)
- the evidence now clearly moves a Big Five score by 10 or more, or flips an MBTI lean
- topic shares changed noticeably (a new topic entered the top list)

If something changed: edit only those fields (the quality rules of `/who-am-i` Step 7 apply, including keeping the page safe to share), replace `activity`, `sources` and `stats` with `page_activity`, `page_sources` and `page_stats` from the extract output, update `generated_at`, add `{"date": today, "summary": "what changed"}` to `updates`, then `PY SCRIPT validate` (fix until ok) and `PY SCRIPT render`.
If nothing changed: still replace `activity`, `sources` and `stats` the same way and update `generated_at`, then `PY SCRIPT render --no-open`.
Either way `render` saves this sync as a new run in `~/who-am-i/runs/`; earlier runs stay, reachable from the date menu beside the name on the page.

## Step 7 — remember and report

Run `PY SCRIPT mark-done`. Tell the user in two or three lines, in their language: how many new messages were read, which topic notes were added to, and either what changed on the page (and why) or that the page stayed the same.
