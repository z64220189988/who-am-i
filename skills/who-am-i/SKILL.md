---
name: who-am-i
description: Build a personality profile page from the user's own past AI conversations (Claude Code, Codex, Cursor, Gemini CLI, Antigravity, plus Claude / ChatGPT / Gemini web exports) — portrait, what drives them, real tensions, how they decide, a Big Five radar, MBTI with their own words as evidence, top topics and a timeline. Use when the user types /who-am-i (or $who-am-i), or asks "who am I", "analyze my AI chats", "what's my MBTI from my conversations", or wants to add web chats to an existing profile.
---

# who-am-i

Read what the user actually said to AI assistants — never the AI's replies — and turn it into one page that makes them think "that's really me". The files stay on this computer; the only place the user's words go is the AI assistant running this skill.

Output folder: `~/who-am-i/` (or `$WHO_AM_I_HOME`). It holds `profile.html` (the page), `notes/` (topic timelines), `data.json`, `config.json`, `state.json`.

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

Read **every** corpus file — do not sample. **Filter out non-public sensitivity as you read:** automatically skip private emotional vulnerability, health/legal/financial specifics, personal relationships, or sensitive insecurities unsuitable for a public profile page (use general public-shareability judgment; never rely on hardcoded keyword lists). Do **not** sanitize away profanity, blunt humor, or authentic colloquial catchphrases — keep the user's real voice intact while skipping private distress. For each file write `~/who-am-i/notes/_chunks/<file name>.md` with:

- **Topics**: name · what the user was trying to do · what happened · dates.
- **Decisions**: moments where they chose, changed or reversed something — what, the reason they gave, date.
- **Repeated asks and pushes**: things they asked for or pushed for, each with its dates and count.
- **Personality signals**: for each Big Five trait and each MBTI axis, the specific thing they said or did that bears on it (both directions), with dates and count.
- **Turning points**: changes in life, work, beliefs or habits they stated themselves, with dates.

**Record, don't judge.** Notes say what the user said or did and how many times — never what that means about them. Write "asked about baked lobster once (2026-12-03)", not "loves baked lobster". When something comes up again, add the new date and raise the count instead of writing a new line. The count is the evidence: the more times something appears, the stronger the tendency — no adjective is needed on top of it.

Notes are short bullet points in the user's language. Summarize calmly and clearly; do not copy raw angry lines or unedited private phrasing.

**If you can start sub-agents, do it**: give each one about 100k tokens of chunk files (each file's `approx_tokens` is in the `extract` output) plus these instructions, run them in parallel, and wait for all notes files. Otherwise go through the files one by one, writing each notes file before reading the next so nothing is lost if the context fills up.

## Step 6 — topic notes

Merge the chunk notes into `~/who-am-i/notes/`:

- `INDEX.md` — every topic, one line each, with a link to its file and its date range.
- One file per topic — a dated timeline. Each entry: date · goal · what they did · what went wrong · how it was solved or what they changed their mind about.

Every entry keeps its dates and count from the chunk notes; merging chunks adds the counts up. Same rule as Step 5: record what was said and how many times, no judgment.

These are a record of cause and effect that a future AI can search ("what did I decide about X and why"). No shopping lists, no inventories, no résumé.

## Step 7 — write data.json

Write `~/who-am-i/data.json` exactly as described in `references/data-schema.md`. The bar:

- **Only counts make a trait.** Every sentence in portrait, drivers, tensions, decisions, keywords and the MBTI notes must rest on things the notes show happening again and again, across different dates and topics. Something that appears once or twice is a single event, never a habit, preference, trait or flaw — leave it out. Never fill a field with a guess because the schema has a slot for it; a shorter page is better than an invented one.
- **Portrait, drivers, tensions, decisions** describe the inner engine: what they want, what pulls against it, the loop they use to decide, where their life turned. Never a résumé, never a list of possessions, products or achievements.
- **Write like a sharp editor presenting a public profile**, natural, calm and understated — never a therapist, never a hype-man, no lecturing, no flattery for its own sake, no LinkedIn/interview cliché tone, no résumé/bio openings (age, career-switch clichés), and no forced name-dropping parallelisms ("from X, Y, to Z..."). Speak plainly about how they actually think and get things done.
- **Keep the page dignified yet authentic** — people screenshot and publish it. Leave out health and mental-health details, vulnerable personal insecurities, self-harm, sex, religion, legal trouble, exact money amounts or account details, and other people's names (write "a friend", "a coworker"). Keep profanity and blunt humor in `catchphrases` if authentic to the user's real voice.
- **Do NOT paste raw chat transcripts or unedited quotes onto the public page** — omit `quote` and `quotes` (or leave them out of the rendered showcase) and express every insight cleanly in your own polished editorial voice.
- **Scores (strictly rubric-computed, never guessed)**: follow `references/rubric.md` (5 Big Five checks per dimension scored `0`/`1`/`2` → `score = sum * 10`; 5 MBTI checks per axis scored `-1`/`0`/`+1` → `strength = 50 + abs(sum) * 10`). Include all 25+20 `checks` with concrete behavioral evidence inside `data.json` so `whoami.py validate` enforces the formula and the UI `計分依據` modal shows exact justification. Optionally attach a dark-cosmic MBTI archetype badge image in `mbti.image`.
- **title**, **headline** and **keywords**: an understated, composed positioning label (at most 24 characters — avoid cringe nicknames or grandiose titles), a high-level `headline` stating the person's overarching personality and thinking direction (never biographical details, job history, or specific hobbies — keep those for portrait and timeline), and exactly 3 concise keywords.
- **MBTI**: focus each axis `note` on concrete observable work/decision patterns.
- **Topics**: 3–10, `share` = rough percent of their conversations, adding up to about 100.
- **Timeline**: 3–10 turning points, oldest first.
- **Aphorisms (situational quote cards, keep `哲理金句` heading intact)**: pick 6–12 genuinely high-signal lines across the corpus (never invent lines). Every selection must obey these 5 calibrated rules:
  1. **Full deep corpus read — NEVER regex/keyword pre-filter**: read every extracted corpus file in full and never skip rough/profane messages ("話糙理不糙" often hides the sharpest insights).
  2. **Two-layer card (`context` + `text` + 2–4 char `tag`)**: give each card a one-line situational `context` (when/why this was said) above the main quote `text`. Reject lines that still need half a page of backstory or narrow domain-specific jargon to land.
  3. **Strong contrast, imagery, or genuine personal reflection**: favor cross-domain laws, stark comparisons, or authentic worldview lines (reject generic clichés, hostile/vengeful venting, narrow AI-prompting scolding, or niche trading mechanics).
  4. **One strongest card per concept**: merge overlapping ideas and keep only the sharpest version.
  5. **Natural spoken phrasing (never force single-line compression)**: clean up typos, filler, mixed-language clutter, and profanity into smooth spoken language matching the user's region (e.g. for Traditional Chinese in Taiwan, NEVER use Mainland phrasing like「智能」— always use「AI」).
- **Tensions poles**: for each item in `tensions`, provide short `left` and `right` pole labels so the UI can show the opposing pull clearly.
- `activity`, `hours`, `catchphrases`, `sources` and `stats`: copy `page_activity`, `page_hours`, `page_sources` and `page_stats` from the `extract` output as they are; for `catchphrases`, start from `page_catchphrases` and keep the user's authentic top spoken phrases (including profanity), removing only non-conversational table headers or system noise.
- Add `{"date": today, "summary": "..."}` to `updates`.

## Step 7.5 — polish and public-safety check

Before validating and rendering, re-read every string in `~/who-am-i/data.json` from the perspective of a stranger opening the public page:

1. Rewrite any stiff, overly literal, résumé-like, name-dropping, or cringe sentence into natural, understated prose in the user's language.
2. Confirm no private emotional vulnerability, personal relationships, or raw conversational quote leaked into the public data (authentic profanity inside `catchphrases` is intentional and stays).
3. Confirm `title` and `headline` express high-level personality direction cleanly rather than bio details or parody nicknames.
4. **Public-showcase Stranger Test for every aphorism**: ask of each card, *"If a sharp stranger or hiring manager saw this on GitHub, would they think 'this person has genuine depth and taste'?"* Replace any quote that feels hostile, narrow, or embarrassing before running `render`.

## Step 8 — check, render, remember

1. `PY SCRIPT validate` — fix every error it lists (usually a quote that was not copied exactly) and run it again until `ok` is true.
2. `PY SCRIPT render` — writes `profile.html` and opens the page in the browser.
3. `PY SCRIPT mark-done` — remembers what was read, so `/who-am-i-sync` only reads what is new.

## Step 9 — tell the user

Two short lines, in their language:

1. The page is open (give the path to `profile.html`).
2. Run `/who-am-i-sync` later to update it with new conversations.
