---
name: who-am-i
description: Build a personality profile page from the user's own past AI conversations (Claude Code, Codex, Cursor, Gemini CLI, Antigravity, plus Claude / ChatGPT / Gemini web exports) — portrait, what drives them, real tensions, how they decide, a Big Five radar, MBTI with their own words as evidence, top topics and a timeline. Use when the user types /who-am-i (or $who-am-i), or asks "who am I", "analyze my AI chats", "what's my MBTI from my conversations", or wants to add web chats to an existing profile.
---

# who-am-i

Read what the user actually said to AI assistants — never the AI's replies — and turn it into one page that makes them think "that's really me". The files stay on this computer; the only place the user's words go is the AI assistant running this skill.

Output folder: `~/who-am-i/` (or `$WHO_AM_I_HOME`). It holds `profile.html` (the page), `for-ai.md` (a short profile any AI can read), `notes/` (topic timelines), `data.json`, `config.json`, `state.json`.

## Rules for the whole run

- **Speak the user's language.** Detect it from their message. Every question, status line and the final page use it.
- **Ask with the native picker when there is one.** If your environment has a built-in multiple-choice question tool (for example `AskUserQuestion` in Claude Code), use it — such pickers often allow only about 4 options, so split a longer list into two questions. Otherwise ask in chat as a short numbered list, end your turn, and continue when the user replies with a number.
- **Never type passwords, one-time codes or payment details.** Logging in is always the user's step.
- **Only the user's own words count as evidence.** Never invent facts, awards, jobs or events that are not in the corpus.
- **Do not stop half-way.** After the first question, run to the finished page unless the user asked to choose sources.

## Step 0 — find Python

Run `python3 --version`, then `python --version`, then `py -3 --version`; use the first that prints Python 3.8 or newer as `PY`.
`SCRIPT` is `scripts/whoami.py` inside the folder that holds this SKILL.md. Every command prints JSON.

If there is no Python: tell the user the one command that installs it (Windows `winget install Python.Python.3.13`, macOS `brew install python` or `xcode-select --install`, Linux your package manager), and offer to run it. If they decline, follow `references/sources.md` and read the log files with your own file tools instead (slower, more tokens).

## Step 1 — the only question

If the user already said which (for example `/who-am-i start`, `/who-am-i choose`, or "just start"), skip the question. Otherwise ask exactly one question:

1. **Start now (recommended)** — read every AI conversation found on this computer.
2. **Choose what to read** — pick sources, add web chats, add or skip folders.

Use these exact names in Traditional Chinese: 1. **直接開始（推薦）** 2. **自己選範圍** — the finished page refers to option 2 by that name. In other languages translate them plainly.

If `~/who-am-i/data.json` already exists, add a note to the question that a profile exists and option 1 rebuilds it; option 2 is how to add web chats or folders.

## Step 2 — find the sources

Run `PY SCRIPT discover`. Tell the user in one line what was found (source names and message counts).

If nothing was found, say so plainly and go to **Choose what to read** — web chats and folders are then the only sources.

**Start now:** run `PY SCRIPT configure --sources <every id where web_export is false, plus web ids already imported>` and go to Step 4.

**Choose what to read:** ask these, one at a time, each one skippable:

1. Which sources to read (multi-select; show each label with its message count and date range).
2. Add web chats? (multi-select: Claude, ChatGPT, Gemini, none). If any are chosen, do Step 3 for each before continuing.
3. Any other folders to read (notes, CV, journal)? Any folders or projects to skip? Free text.

Then save the answers: `PY SCRIPT configure --sources a,b,c --include "<folder>" ... --exclude "<text>" ...`
(`--exclude` skips conversations whose project folder, file path or title contains that text. Project folders are known for Claude Code, Codex and Gemini CLI; for Antigravity, Cursor and web chats only the title can be matched — say so when the user asks to skip a project there.)

## Step 3 — web chats (only when chosen)

Follow `references/web-exports.md` for the provider. In short:

- If you have any tool that can open and click web pages, open the provider's export page yourself and click through as far as you can.
- Stop and hand over, with the exact next clicks written out, when you hit: a login page, a code or email to confirm, a wait for the export to be prepared, or when you have no browser tool at all. The user replies "done" and you continue.
- When the file is downloaded run `PY SCRIPT find-exports` — it finds the export in Downloads by itself and imports it. If the user saved it elsewhere: `PY SCRIPT import "<path>"`.
- If an export will take hours (ChatGPT can take days), tell the user, build the profile now without it, and say: run `/who-am-i` → "Choose what to read" again once the email arrives.

## Step 4 — build the corpus

Run `PY SCRIPT extract`. It writes the user's own words, month by month, into `~/who-am-i/corpus/all/` (big months are split into parts of about 60k characters) and reports `months`, `total_chars`, `approx_tokens` and `language_detected`.
Machine-injected text, pasted logs, links and anything that looks like a key, password, email or card number are already removed or trimmed.
If `agent_should_read_itself` lists PDFs or images from the user's extra folders, read those yourself with your own tools and treat them as one more chunk.

Use `language_detected` (or the user's language) for everything you write.

## Step 5 — read every chunk and take notes

Read **every** corpus file — do not sample. For each file write `~/who-am-i/notes/_chunks/<file name>.md` with:

- **Topics**: name · what the user was trying to do · what happened · dates.
- **Decisions**: moments where they chose, changed or reversed something — what, why, date.
- **Drivers and tensions**: what they keep pushing for; where two wants pull against each other.
- **Personality signals**: evidence for each Big Five trait and each MBTI axis (both directions).
- **Turning points**: changes in life, work, beliefs or habits, with dates.
- **Quotes**: copy 5–15 short lines **exactly as written** (same characters, same typos, no translation), each under 120 characters, each with the file it came from.

Notes are short bullet points in the user's language. Keep the user's own terms for things; do not rename their concepts.

**If you can start sub-agents, do it**: give each one about 100k tokens of chunk files (each file's `approx_tokens` is in the `extract` output) plus these instructions, run them in parallel, and wait for all notes files. Otherwise go through the files one by one, writing each notes file before reading the next so nothing is lost if the context fills up.

## Step 6 — topic notes

Merge the chunk notes into `~/who-am-i/notes/`:

- `INDEX.md` — every topic, one line each, with a link to its file and its date range.
- One file per topic — a dated timeline. Each entry: date · goal · what they did · what went wrong · how it was solved or what they changed their mind about.

These are a record of cause and effect that a future AI can search ("what did I decide about X and why"). No shopping lists, no inventories, no résumé.

## Step 7 — write data.json

Write `~/who-am-i/data.json` exactly as described in `references/data-schema.md`. The bar:

- **Portrait, drivers, tensions, decisions** describe the inner engine: what they want, what pulls against it, the loop they use to decide, where their life turned. Never a résumé, never a list of possessions, products or achievements.
- **Write like a sharp friend who read everything**, not a therapist or a teacher. No lecturing, no advice, no compliments for their own sake. Do not explain basics to them.
- **Keep the page safe to share** — people screenshot it. Leave out health and mental-health details, self-harm, sex, religion, legal trouble, exact money amounts or account details, and other people's names (write "a friend", "a coworker"). Pick quotes that are fine for a stranger to read. Private context may go into the topic notes in neutral words, only when it matters for understanding the person.
- **Every quote** in drivers, tensions, decisions and MBTI must be copied word-for-word from the corpus. The validator checks this.
- **Scores** come from the evidence you collected, not from a stereotype of the MBTI type. MBTI `strength` is 50–100 (how clearly they lean). Big Five `score` is 0–100.
- **title** and **keywords**: a short nickname someone would happily put on their profile (at most 24 characters, in their own vocabulary, not a cliché) and exactly 3 short keywords. They go on the shareable card.
- **MBTI**: 2–3 quotes per axis.
- **Topics**: 3–10, `share` = rough percent of their conversations, adding up to about 100.
- **Timeline**: 3–10 turning points, oldest first.
- `activity`, `sources` and `stats`: copy `page_activity`, `page_sources` and `page_stats` from the `extract` output as they are.
- Add `{"date": today, "summary": "..."}` to `updates`.

## Step 8 — check, render, remember

1. `PY SCRIPT validate` — fix every error it lists (usually a quote that was not copied exactly) and run it again until `ok` is true.
2. `PY SCRIPT render` — writes `profile.html` and `for-ai.md` and opens the page in the browser.
3. `PY SCRIPT mark-done` — remembers what was read, so `/who-am-i-sync` only reads what is new.

## Step 9 — tell the user

Three short lines, in their language:

1. The page is open (give the path to `profile.html`).
2. `for-ai.md` can be given to any new AI conversation so it already knows how they work.
3. Run `/who-am-i-sync` later to update it with new conversations.
