# who-am-i

**English** · [繁體中文](README.zh-TW.md)

Personality tests ask who you *think* you are. **who-am-i reads what you actually said** — months of your own messages to Claude, ChatGPT, Gemini, Codex, Cursor — and shows you who you really are.

One command. Nothing is uploaded anywhere except to the AI assistant you run it in. Out comes a page like this:

![Your universe: every dot is something you said](docs/hero.en.png)

It plays like a story, one full screen at a time — your topics orbiting you, what drives you, your real tensions, how you decide, a Big Five radar that grows, and four MBTI cards that flip one by one with your own words as proof:

![MBTI cards flipping, with your own words as evidence](docs/mbti.en.png)

It ends with a card you can save and post:

<img src="docs/card.en.png" alt="Shareable card" width="360">

*(Demo data for a made-up person. [Open the full demo page](examples/demo.en.html) after cloning.)*

## What you get

- **Your conversation universe** — a 3D galaxy where every dot is something you said, oldest at the centre. Drag it to spin it.
- **Portrait** — what drives you, the tensions you live with, how you actually decide, step by step.
- **Big Five radar** — the personality model psychologists use most.
- **MBTI from behaviour, not self-report** — each axis with a lean, a strength and quotes. Pick the type your test gave you and see exactly where they disagree.
- **Topics and timeline** — what you talk about most, and the turning points.
- **A share card** — a nickname, your type, your radar and three keywords, saved as a phone-size image.
- **`for-ai.md`** — a one-page profile you can hand to any new AI chat so it already knows how you work.
- **Topic notes** — a searchable history of what you tried, what broke and what you changed your mind about.

## Install

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.sh | sh
```

**Windows (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.ps1 | iex
```

Or just tell your AI assistant: *"Install the who-am-i skills from github.com/z64220189988/who-am-i"*.

Needs Python 3.8+ (no packages). Works as a skill in **Claude Code, Codex CLI, Gemini CLI, Google Antigravity, Cursor and GitHub Copilot CLI**.

## Use

```
/who-am-i
```

(In Codex: `$who-am-i`.) It asks one question:

1. **Start now** — reads every AI conversation it finds on your computer and opens your page a few minutes later.
2. **Choose what to read** — pick sources, add your Claude / ChatGPT / Gemini web chats, add a notes folder, or skip projects you'd rather keep out.

For web chats the AI opens the export page and clicks through it for you. Where it can't go on — logging in, opening the email with the download link — it stops and tells you exactly what to click.

Later, to add what you've said since:

```
/who-am-i-sync
```

It shows how many new messages each source has, lets you untick the ones you don't need, reads only the new part, and changes the page only when something about you actually changed.

## Where it reads from

| Source | How |
|---|---|
| Claude Code, Codex CLI, Cursor, Gemini CLI, Google Antigravity | found automatically on your computer |
| Claude, ChatGPT, Gemini (web) | the official "export my data" file — the AI walks you through it |
| Your own folders (notes, CV, journal) | only if you add them |

## Privacy

- Everything runs on your computer and is saved in `~/who-am-i/`. Nothing is uploaded by this tool.
- Only **your** messages are read — never the AI's replies, tool output or pasted logs.
- Anything that looks like a password, API key, token, email address or card number is removed before the AI reads it.
- The page lists exactly which sources were read. Choose **Choose what to read** to leave any source or project out.
- The AI that runs the skill reads your messages to write the profile — use the assistant you already trust with those conversations.

## How it works

1. `whoami.py` (plain Python, no dependencies) pulls only your own words out of each tool's logs and export files, trims pasted text and secrets, and splits them into month-sized chunks.
2. Your AI reads every chunk, takes notes, and writes `data.json` — a portrait, scores and quotes. Every quote is checked word-for-word against your messages.
3. A fixed page template turns `data.json` into `profile.html`. The AI only fills in the data, so every profile looks the same and nothing breaks.

## Tests

```bash
python tests/test_readers.py
```

## License

MIT
