# who-am-i

**English** · [繁體中文](README.zh-TW.md)

Personality quizzes ask who you *think* you are. **`who-am-i` reads what you actually typed** — months of your own prompts across Claude, ChatGPT, Gemini, Codex, and Cursor — and builds a clear mirror of how you think, decide, and work.

Nothing leaves your machine except to the AI assistant already running the command.

👉 **[Live Interactive Demo (English)](https://z64220189988.github.io/who-am-i/)** · **[線上展示頁（繁體中文）](https://z64220189988.github.io/who-am-i/zh-TW.html)**

![Cosmic galaxy profile hero](docs/hero.en.png)

## Install in one line

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.sh | sh
```

**Windows (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.ps1 | iex
```

Needs Python 3.8+ (zero external dependencies). Works inside **Claude Code, Codex CLI, Gemini CLI, Google Antigravity, Cursor, and GitHub Copilot CLI**.

## Run

```text
/who-am-i
```

*(In Codex CLI: `$who-am-i`.)*

It asks two questions at once: scan all local AI logs right away, or also include your Claude / ChatGPT / Gemini web exports and personal folders; and whether "most-said phrases" should skip profanity, fillers and typed shortcuts (all three skipped by default). Minutes later, your browser opens the finished page.

When you want to pull in newer chats later without re-reading everything:

```text
/who-am-i-sync
```

## What comes out

- **Zero-token Python stats** — active 24h curve, night-owl ratio, top topics, and recurring catchphrases computed locally before an AI even looks at your text. Profanity, fillers and shortcuts are left out of the page by default; to change that, just tell the AI — it re-renders from the local data without another run.
- **Quote wall** — only your own stances (taking a stand, redefining something, a trade-off rule, picking a side on cause and effect), rewritten as one line for a visitor. Every candidate shows your original words, and you pick which go on the page. Chinese and English each have a language pack with good and bad examples.

![Situational quote cards](docs/quotes.en.png)

- **Big Five + behavior-backed MBTI** — 30 Big Five checks follow the public IPIP-NEO facets and 24 MBTI checks follow the four preference pairs, each rewritten as behavior you can see in chats. Anything the chats cannot show is marked "not seen" and left out of the score instead of counted as low.

![Big Five radar and MBTI breakdown](docs/mbti.en.png)

- **4:5 share poster** — exported locally to a crisp PNG built to drop into chats, socials, or GitHub READMEs.

<img src="docs/card.en.png" alt="4:5 cosmic share poster" width="360">


## Supported sources

| Source | How it's read |
|---|---|
| Claude Code, Codex CLI, Cursor, Gemini CLI, Google Antigravity | Found automatically on your computer |
| Claude, ChatGPT, Gemini (web) | Official export zip/folder (guided walkthrough if needed) |
| Custom folders (notes, specs, journals) | Included only if you explicitly add them |

## Privacy

- Runs 100% locally; outputs stay under `~/who-am-i/`.
- Extracts **only your messages** — AI replies, tool outputs, and pasted code blocks are stripped first.
- API keys, tokens, passwords, emails, and card numbers are scrubbed before the AI reads anything.
- You choose exactly which sources or projects to exclude.

## How it works

1. `whoami.py` (standard-library Python only) extracts your messages, scrubs secrets and pasted logs, computes stats locally, and writes clean monthly chunks.
2. Your AI reads through every chunk in full, distills patterns into `data.json`, and checks direct evidence against your logs.
3. A single self-contained HTML template renders `profile.html`. Every run is also kept in `runs/` (one folder per date and time, never overwritten), and a date menu beside the name switches back to earlier runs.

## Tests

```bash
python tests/test_readers.py
```

## License

MIT
