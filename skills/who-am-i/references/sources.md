# Where each tool keeps the user's words

Only needed when Python is not available and you read the files yourself. `~` is the home folder (`%USERPROFILE%` on Windows). Keep only what the user typed; skip everything listed under "skip".

| Tool | Files | The user's words | Skip |
|---|---|---|---|
| Claude Code | `~/.claude/projects/*/*.jsonl` (not `subagents/`) | lines with `"type":"user"`, `message.content` text | `isMeta`, `isSidechain`, `tool_result` items, text starting with `<command-`, `<local-command`, `<system-reminder>`, `Caveat:`, `Stop hook feedback` |
| Antigravity | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` and the same under `~/.gemini/antigravity-cli/` | `"type":"USER_INPUT"`, the text inside `<USER_REQUEST>` | `<voice_instructions>`; in `<talker_agent_context>` keep only `user: "..."` lines |
| Codex CLI | `~/.codex/sessions/**/rollout-*.jsonl` (older ones may be `.jsonl.zst`) | `"type":"event_msg"` with `payload.type:"user_message"`, text in `payload.message` | `response_item` records; sessions whose `session_meta` has `parent_thread_id` or `forked_from_id` |
| Cursor | `Cursor/User/globalStorage/state.vscdb` (SQLite) in `%APPDATA%`, `~/Library/Application Support` or `~/.config` | table `cursorDiskKV`: for each `composerData:<id>`, follow `fullConversationHeadersOnly`; open `bubbleId:<id>:<bubbleId>` where `type` is 1, text in `text` | do not scan every `bubbleId:` row — branches duplicate whole chats |
| Gemini CLI | `~/.gemini/tmp/*/logs.json` | entries with `"type":"user"`, text in `message` | text starting with `/`, `?` or `!` |
| Claude web export | `conversations.json` | `chat_messages` with `"sender":"human"`, text items in `content` | `injected_prompt_block`, `tool_result`, attachments |
| ChatGPT export | `conversations.json` or `conversations-000.json`… | walk `mapping` from `current_node` up through `parent`; keep `author.role:"user"`, string `content.parts` | hidden messages, `user_editable_context` and other custom-instruction types |
| Gemini (Takeout) | `My Activity/Gemini Apps/MyActivity.json` (or `.html`) | entries whose `title` starts with `Prompted` (or the account language's word) — the rest of the title | "Created", "Cleared", "Used", feedback entries |

Also remove pasted logs and long pasted articles, links' query strings, and anything that looks like a password, key, token, email address or card number.

Without Python you also have to do the last steps by hand:

- **Page**: copy `assets/template.html` to `~/who-am-i/profile.html` and replace the text `/*__WHO_AM_I_DATA__*/null` with the contents of `data.json`, writing every `<` inside it as the JSON escape for that character (backslash, u003c).
- **Quotes**: check yourself that every quote appears word-for-word in the user's messages.
- **Remember what was read**: write `~/who-am-i/state.json` as `{"sources": {"<source id>": {"last_ts": "<newest message time read>"}}, "finished_at": "<now>"}` so the next update only reads newer messages.

Notes on what is skipped on purpose:

- Claude Code sessions whose `entrypoint` starts with `sdk` were started by a script (`claude -p` or an Agent SDK app), not typed in a chat window.
- A long message sent word-for-word in three or more different conversations at different times is treated as a scheduled job, not something the person typed.

