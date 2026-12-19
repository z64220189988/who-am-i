---
name: who-am-i
description: Build a personality profile page from the user's own past AI conversations (Claude Code, Codex, Cursor, Gemini CLI, Antigravity, plus Claude / ChatGPT / Gemini web exports) — portrait, what drives them, how they decide, a Big Five radar, MBTI with their own words as evidence, top topics and a timeline. Use when the user types /who-am-i (or $who-am-i), or asks "who am I", "analyze my AI chats", "what's my MBTI from my conversations", or wants to add web chats to an existing profile.
---

# who-am-i

Read what the user actually said to AI assistants — never the AI's replies — and turn it into one page that makes them think "that's really me". The files stay on this computer; the only place the user's words go is the AI assistant running this skill.

Output folder: `~/who-am-i/` (or `$WHO_AM_I_HOME`). It holds `profile.html` (the page), `runs/` (one folder per run, named by date and time — never overwritten), `notes/` (topic timelines), `data.json`, `config.json`, `state.json`.

## Rules for the whole run

- **Speak the user's language.** Detect it from their message. Every question, status line and the final page use it.
- **Ask with the native picker when there is one.** If your environment has a built-in multiple-choice question tool (for example `AskUserQuestion` in Claude Code), use it — such pickers often allow only about 4 options, so split a longer list into two questions. Otherwise ask in chat as a short numbered list, end your turn, and continue when the user replies with a number.
- **Never type passwords, one-time codes or payment details.** Logging in is always the user's step.
- **Only the user's own words count as evidence.** Never invent facts, awards, jobs or events that are not in the corpus.
- **Do not stop half-way.** After the Step 1 questions, run to the finished page unless the user asked to choose sources.

## Writing Style & Localization
- **Mirror the user's regional voice**: Match the exact language, regional variant (e.g., zh-TW Taiwan Mandarin vs. zh-CN Mainland Mandarin), and everyday vocabulary found in the user's own chat logs.
- **Think directly in the target language**: Draft copy directly in the user's language. Never translate English abstract nouns or corporate jargon literally.
- **Spoken, not report-style**: Write as if a sharp, observant friend is describing this person over coffee—plain, direct, and grounded. Avoid consultant, HR, or academic report tones.
- **Read-aloud check before finalizing**: Mentally read every sentence aloud in the user's regional speech. If a word sounds stiff, translated, or like something a normal person from that region wouldn't say in conversation, rewrite it in plain words.
- **Voice sample first**: before writing any string for the page, copy 10–15 lines the user typed where they explain something or give an opinion, word for word from the corpus, into `~/who-am-i/notes/_voice.md`. That file is the tone to match: their words, their sentence length, the way they put things. It stays on this computer and never goes on the page as is.
- **Write in two passes**: first write down the facts only — dry is fine. Then rewrite every string as if sending it to a friend in the chat app people in the user's region use every day (LINE in Taiwan), with only words that come up in everyday talk and in the voice sample. A word nobody would type in that message gets replaced.

## Step 0 — find Python

Run `python3 --version`, then `python --version`, then `py -3 --version`; use the first that prints Python 3.8 or newer as `PY`.
`SCRIPT` is `scripts/whoami.py` inside the folder that holds this SKILL.md. Every command prints JSON.

If there is no Python: tell the user the one command that installs it (Windows `winget install Python.Python.3.13`, macOS `brew install python` or `xcode-select --install`, Linux your package manager), and offer to run it. If they decline, follow `references/sources.md` and read the log files with your own file tools instead (slower, more tokens).

## Step 1 — three questions, asked together

Run `PY SCRIPT status` first: it shows whether a profile already exists and the saved `config` (including `ignore` from an earlier run).
Then ask all three questions in one go — one picker call holding three questions, or one chat message. If the user already said which way to read (for example `/who-am-i start`, `/who-am-i choose`, or "just start"), ask only questions 2 and 3. Never answer these questions for the user, not even with the defaults — only skip one the user has already answered in their own words.

**Question 1 — what to read** (pick one):

1. **Start now (recommended)** — read every AI conversation found on this computer.
2. **Choose what to read** — pick sources, add web chats, add or skip folders.

Use these exact names in Traditional Chinese: 1. **直接開始（推薦）** 2. **自己選範圍** — the finished page refers to option 2 by that name. In other languages translate them plainly.
If a profile already exists, add a note that option 1 makes a new run (earlier runs stay in the page's date menu) and option 2 is how to add web chats or folders.

**Question 2 — which words to leave out of "most-said phrases"** (pick any; all three are selected by default):

- **Profanity** — swear words.
- **Fillers** — sounds and small words that carry no meaning on their own ("um", "like", 啊, 欸, 喔).
- **Shortcuts** — short commands the user types as replies to an AI (for example y, gg, cmt).

In Traditional Chinese ask exactly 「最常講的詞要忽略哪些？」 with the options `髒話` `語助詞` `快捷指令`; when the picker has a line under each option, put 「自己打字用的縮寫指令，例如 y、gg、cmt」 under `快捷指令`. In other languages translate them plainly.
Pre-select what `config.ignore` holds; when it has never been set, pre-select all three. If the picker cannot pre-select, add 「（預設三個都忽略）」 (or the same in the user's language) to the question, and treat a skipped question as the default.
Every phrase stays in `data.json` (on this computer only) tagged with its kind; `render` leaves the chosen kinds out of the page, so they never reach the HTML. To change the choice later the user just says so (for example "count profanity too"): run `PY SCRIPT configure --ignore <ids>` then `PY SCRIPT render` — no rereading, no new run. The page itself never has switches for this.

**Question 3 — anything besides AI chats?** (pick one): read a CV, autobiography, journal or notes folder too, so the timeline can reach back before the first AI chat.

1. **No, AI chats only**
2. **Yes — I'll tell you the folder**

In Traditional Chinese ask 「要不要一起讀履歷、自傳、筆記這類資料夾？」 with 1. **不用，只讀 AI 對話** 2. **要，我接著告訴你資料夾在哪**. If the user picks 2, ask for the folder path(s) in chat right away (free text) before Step 2.

**No picker in this tool?** Put both questions in one message as a numbered list, end your turn, and let the user type the answer. For example in Traditional Chinese:

```
1. 要讀哪些對話？
   1) 直接開始（推薦）
   2) 自己選範圍
2. 最常講的詞要忽略哪些？（預設三個都忽略，之後跟 AI 說一聲就能改）
   1) 髒話
   2) 語助詞
   3) 快捷指令（自己打字用的縮寫指令，例如 y、gg、cmt）
3. 要不要一起讀履歷、自傳、筆記這類資料夾？
   1) 不用，只讀 AI 對話
   2) 要（把資料夾位置貼給我）

三題都照預設（直接開始、三種都忽略、不用）就回「好」；要改就打編號，例如「1：2」「2：1 3」「3：2 D:\我的文件\履歷」，第 2 題都不忽略打「2：0」。
```

Save question 2 right away: `PY SCRIPT configure --ignore <chosen ids, comma-separated from profanity,fillers,shortcuts>` (`--ignore ""` when the user wants none left out).

## Step 2 — find the sources

Run `PY SCRIPT discover`. Tell the user in one line what was found (source names and message counts).

If nothing was found, say so plainly and go to **Choose what to read** — web chats and folders are then the only sources.

**Start now:** run `PY SCRIPT configure --sources <every id where web_export is false, plus web ids already imported>` (add `--include "<folder>"` for each folder from question 3) and go to Step 4.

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
- **Turning points**: changes in life, work, beliefs or habits they stated themselves, with dates — for each, what they did (name the concrete thing: the project, the trip, the tool, the problem) and what it settled or produced. For a long effort, record each stage separately with its own date: how it started, each time the route changed or was reversed, and the final decision. A CV or autobiography from question 3 counts: take every change of field, role or direction from it with its dates.

**Record, don't judge.** Notes say what the user said or did and how many times — never what that means about them. Write "asked about baked lobster once (2026-12-03)", not "loves baked lobster". When something comes up again, add the new date and raise the count instead of writing a new line. The count is the evidence: the more times something appears, the stronger the tendency — no adjective is needed on top of it.

Notes are short bullet points in the user's language. Summarize calmly and clearly; do not copy raw angry lines or unedited private phrasing (the voice sample under Writing Style & Localization is the one place where lines are copied word for word).

**If you can start sub-agents, do it**: give each one about 100k tokens of chunk files (each file's `approx_tokens` is in the `extract` output) plus these instructions, run them in parallel, and wait for all notes files. Otherwise go through the files one by one, writing each notes file before reading the next so nothing is lost if the context fills up.

## Step 6 — topic notes

Merge the chunk notes into `~/who-am-i/notes/`:

- `INDEX.md` — every topic, one line each, with a link to its file and its date range.
- One file per topic — a dated timeline. Each entry: date · goal · what they did · what went wrong · how it was solved or what they changed their mind about.

Every entry keeps its dates and count from the chunk notes; merging chunks adds the counts up. Same rule as Step 5: record what was said and how many times, no judgment.

These are a record of cause and effect that a future AI can search ("what did I decide about X and why"). No shopping lists, no inventories, no résumé.

## Step 7 — write data.json

Write `~/who-am-i/data.json` exactly as described in `references/data-schema.md`. The bar:

- **Only counts make a trait.** Every sentence in portrait, drivers, decisions, keywords and the MBTI notes must rest on things the notes show happening again and again, across different dates and topics. Something that appears once or twice is a single event, never a habit, preference, trait or flaw — leave it out. Never fill a field with a guess because the schema has a slot for it; a shorter page is better than an invented one. (The timeline is the exception: a turning point happens once by nature — see **Timeline** below.)
- **Portrait, drivers, decisions** describe the inner engine: what they want, what keeps them going, the loop they use to decide, where their life turned. Never a résumé, never a list of possessions, products or achievements.
- **Write every string by Writing Style & Localization above.** Say plainly how they actually think and get things done — no lecturing, no flattery for its own sake, no résumé/bio openings (age, career-switch stories), and no forced name-dropping parallelisms ("from X, Y, to Z...").
- **Keep the page dignified yet authentic** — people screenshot and publish it. Leave out health and mental-health details, vulnerable personal insecurities, self-harm, sex, religion, legal trouble, exact money amounts or account details, and other people's names (write "a friend", "a coworker"). Profanity and blunt humor stay in `catchphrases`, tagged with their kind; `render` leaves out the kinds the user chose in Step 1 (see the catchphrases bullet).
- **No raw chat transcripts on the public page.** Whole sentences the user said appear only on the aphorism cards, lightly cleaned up as those rules say. Anywhere else only a short phrase of a few words that the user said again and again may be quoted as theirs (like a rule name they keep using); everything else is said in your own words, written the two-pass way above. Omit `quote` and `quotes`.
- **Scores (strictly rubric-computed, never guessed)**: follow `references/rubric.md` — 6 Big Five checks per dimension (the IPIP-NEO facets) scored `0`/`1`/`2`, or `null` when the messages show nothing → `score = round(sum / (2 × observed) × 100)`; 6 MBTI checks per axis scored `-1`/`0`/`+1`, or `null` → `strength = 50 + round(abs(sum) / observed × 50)`. Write each check's `item` in the user's language as the rubric's check, and its `evidence` as what the user did and how often. `null` means "the chats say nothing", never "low"; talking to an AI is not talking to people, so do not score people-facing checks from how they treat an assistant. Include all 30+24 `checks` so `whoami.py validate` enforces the formula and the page's scoring popup shows the reasoning. Optionally attach a dark-cosmic MBTI archetype badge image in `mbti.image`.
- **title**, **headline** and **keywords**: an understated, composed positioning label (at most 24 characters — avoid cringe nicknames or grandiose titles), a `headline` about how the person thinks (never biographical details, job history, or specific hobbies — keep those for portrait and timeline), and exactly 3 concise keywords.
  - `headline`: a well-known line that fits who this person is, picked from what the analysis found — in Chinese a line of classical writing, a famous couplet or saying, or at least two idioms set side by side as a pair (never one four-character idiom on its own); in any other language a well-known saying or quote from that language (never a translation of the Chinese one). It says the same thing as the `title` and the 3 `keywords` — someone reading the three together sees one person. Never a line the user said and never a sentence you made up. No source, no explanation, no `；`, at most 28 characters in Chinese (12 words in English); `validate` rejects a semicolon and anything longer.
- **MBTI**: focus each axis `note` on concrete observable work/decision patterns.
- **Topics**: 3–10, `share` = rough percent of their conversations, adding up to about 100.
- **Timeline**: 8–12 points, oldest first, at the dates they really happened — do not spread them out evenly or fill quiet years. A point is a change of route, a reversal, or a final decision the user said happened; routine debugging, small fixes and progress updates are not points. The bar is not repetition — a turning point happens once.
  - **A long effort gets one point per change.** When something went through several stages (started one way, could not get it right, gave up on that and switched, then settled the last problem), give it 2–3 separate points, each with its own date, title and body. Never squeeze a long effort into one point, and never put a list inside one point. The topic notes from Step 6 hold the stages and their dates. When there are more such efforts than 12 points can hold, keep the ones with the clearest reversals in the 3–4 tags you chose; the rest stay in the notes.
  - `topic`: a short tag for what the point is about — one or two words (at most 6 characters in Chinese), using the same name as a `topics` entry where one fits. Use 3–4 different tags across the whole timeline; the page shows the tag next to the date and lets visitors show one tag at a time.
  - `title`: what changed, as a short label — in Chinese about 6–14 characters, in English 3–6 words. Project, product and place names are welcome (they make it real): 「退掉串流、改用家庭伺服器」, "Home NAS replaces streaming".
  - `body`: **one** sentence — what they did and why they changed course, or what it settled. In Chinese about 20–42 characters, in English 12–26 words. Example: 「在桌下組一台四槽家庭伺服器，收藏和備份都放在自己家。」
  - No subject at all — never "he", "she", 他, 她, or the user's name. Say it the way the user would tell a friend what happened: no inner journey, no life story, no moral at the end, no metaphors made up by you. A phrase the user said themselves again and again may be quoted as theirs.
  - Life before the AI chats (from a CV or autobiography): at most **one** point, as a flat fact, e.g. 「從工業設計轉做遊戲｜畢業後幫玩家社群寫平衡模組，幾年後轉成全職做遊戲。」
  - Leave out employer names, school names, awards, and internal or confidential project code names.
- **Aphorisms (situational quote cards, keep `哲理金句` heading intact)**: pick up to 12 genuinely high-signal lines across the corpus (never invent lines). Fewer is fine — never pad the list to reach a number. Every selection must obey these 5 calibrated rules:
  1. **Full deep corpus read — NEVER regex/keyword pre-filter**: read every extracted corpus file in full and never skip rough/profane messages ("話糙理不糙" often hides the sharpest insights).
  2. **Two-layer card (`context` + `text` + 2–4 char `tag`)**: give each card a short one-line situational `context` (when/why this was said); the page shows the `tag` and the `context` on the first line and the quote `text` on the line below. Reject lines that still need half a page of backstory or narrow domain-specific jargon to land.
  3. **Strong contrast, imagery, or genuine personal reflection**: favor cross-domain laws, stark comparisons, or authentic worldview lines (reject generic clichés, hostile/vengeful venting, narrow AI-prompting scolding, or niche trading mechanics).
  4. **One strongest card per concept**: after picking, compare every card with every other card. When two say the same thing — even in different words or from different topics — keep only the sharpest one.
  5. **Natural spoken phrasing (never force single-line compression)**: clean up typos, filler, mixed-language clutter, and profanity into smooth spoken language, following Writing Style & Localization.
- `activity`, `hours`, `catchphrases`, `sources` and `stats`: copy `page_activity`, `page_hours`, `page_sources` and `page_stats` from the `extract` output as they are; for `catchphrases`, start from `page_catchphrases` (about 60 candidates, most frequent first): drop only table headers and system noise, keep the rest in the same order, and give each phrase that is profanity, a filler or a shortcut (as described in Step 1 — judge each phrase yourself, in any language) a `kind` of `profanity`, `fillers` or `shortcuts`; ordinary phrases get no `kind`. Phrases that differ only in script (simplified vs traditional characters), letter case or punctuation are one phrase: merge them, add up their counts, write the phrase in the user's own script, and keep the list sorted by count. Copy `catchphrase_ignore` from the `extract` output as it is — `render` leaves those kinds out of the page.
- Add `{"date": today, "summary": "..."}` to `updates`.

## Step 7.5 — polish and public-safety check

Before validating and rendering, re-read every string in `~/who-am-i/data.json` from the perspective of a stranger opening the public page:

1. Read every sentence aloud in the user's regional speech (Writing Style & Localization) and rewrite any that sounds stiff, translated, report-like, résumé-like, name-dropping, or cringe.
2. Confirm nothing private reached the page: no emotional vulnerability, self-doubt or a weakness they are trying to fix, no personal relationships, no complaints about employers or coworkers, and no whole chat sentences outside the aphorism cards (profanity inside `catchphrases` stays unless the user chose to leave it out). This covers every field — timeline points, aphorism `context` lines and the scoring `evidence` too. When a long effort cannot be shown in stages without breaking these rules (job hunting, trouble at work), leave it off the timeline: these rules win over the timeline rules.
3. Confirm `title` and `headline` express high-level personality direction cleanly rather than bio details or parody nicknames, and that the `headline`, the `title` and the 3 `keywords` all say the same thing about the person.
4. **Timeline check**: read each point aloud — if it sounds like a magazine profile, a LinkedIn post or someone telling their life story, rewrite it the way the user would say it to a friend. Check that every long effort kept on the timeline shows up as its separate stages (the 12-point cap and the tag choice in Step 7 decide which efforts are kept), and that each `body` is one sentence with no subject; at most one point from before the AI chats.
5. **Public-showcase Stranger Test for every aphorism**: ask of each card, *"If a sharp stranger or hiring manager saw this on GitHub, would they think 'this person has genuine depth and taste'?"* Replace any quote that feels hostile, narrow, or embarrassing before running `render`.

## Step 8 — check, render, remember

1. `PY SCRIPT validate` — fix every error it lists (usually a quote that was not copied exactly) and run it again until `ok` is true.
2. `PY SCRIPT render` — saves this run as `runs/<date_time>/data.json` (earlier runs are kept), rebuilds `profile.html` with a date menu beside the name for looking back at earlier runs, and opens the page in the browser.
3. `PY SCRIPT mark-done` — remembers what was read, so `/who-am-i-sync` only reads what is new.

## Step 9 — tell the user

Two short lines, in their language:

1. The page is open (give the path to `profile.html`).
2. Run `/who-am-i-sync` later to update it with new conversations.
