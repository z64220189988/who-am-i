#!/usr/bin/env python3
"""who-am-i helper — find AI chat logs, keep only the user's own words, render the profile page.

Zero dependencies, Python 3.8+. Every command prints JSON so any AI agent can read the result.

  python whoami.py discover               list chat sources found on this computer
  python whoami.py find-exports           pick up web-chat export files from Downloads
  python whoami.py import PATH            import an export zip or folder by hand
  python whoami.py extract [--sources a,b] [--new]   write the user-words corpus
  python whoami.py mark-done              remember what was read (for /who-am-i-sync)
  python whoami.py validate               check data.json before rendering
  python whoami.py render [--no-open]     save this run under runs/, build profile.html and open it
  python whoami.py status                 show config, state and output paths

Everything is written to ~/who-am-i (override with the WHO_AM_I_HOME environment variable).
"""
import argparse
import base64
import codecs
import datetime as dt
import glob
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sqlite3
import sys
import tempfile
import webbrowser
import zipfile
from pathlib import Path

# WHO_AM_I_SCAN_HOME: read chat logs from another home folder, e.g. a backup of an old computer
HOME = Path(os.environ.get("WHO_AM_I_SCAN_HOME") or Path.home())
WORK = Path(os.environ.get("WHO_AM_I_HOME") or (Path.home() / "who-am-i"))
SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "template.html"
CONFIG = WORK / "config.json"
STATE = WORK / "state.json"
PENDING = WORK / ".pending-state.json"
CORPUS = WORK / "corpus"
IMPORTS = WORK / "imports"
DATA = WORK / "data.json"
PROFILE = WORK / "profile.html"
CANDIDATES = WORK / "candidates.json"   # headline / keyword / quote-card candidates the user picks from
TAGS_FILE = SKILL_DIR / "references" / "tags.json"
RUNS = WORK / "runs"     # one folder per run (date_time), each keeps its own data.json; never overwritten
IGNORE_CHOICES = ("profanity", "fillers", "shortcuts")

LONG_MESSAGE = 1500      # longer than this is almost always a paste (logs, articles, code)
KEEP_OF_LONG = 700

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ───────────────────────── helpers ─────────────────────────

def out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def iter_jsonl(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


def to_iso(value):
    """Accept ISO strings, epoch seconds or epoch milliseconds; return ISO-8601 UTC or None."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        secs = value / 1000 if value > 1e11 else value
        try:
            return dt.datetime.fromtimestamp(secs, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (OverflowError, OSError, ValueError):
            return None
    s = str(value).strip()
    if re.fullmatch(r"\d{10,13}(\.\d+)?", s):
        return to_iso(float(s))
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def app_data_dirs(app):
    """Per-OS application-support folders, e.g. Cursor/User."""
    other_home = bool(os.environ.get("WHO_AM_I_SCAN_HOME"))
    dirs = [HOME / "AppData" / "Roaming" / app]
    if os.name == "nt" and os.environ.get("APPDATA") and not other_home:
        dirs.append(Path(os.environ["APPDATA"]) / app)
    dirs.append(HOME / "Library" / "Application Support" / app)
    dirs.append(Path((not other_home and os.environ.get("XDG_CONFIG_HOME")) or (HOME / ".config")) / app)
    dirs = list(dict.fromkeys(dirs))
    return [d for d in dirs if d.exists()]


# ───────────────────────── cleaning ─────────────────────────

def _luhn(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def _card(m):
    """Only numbers that pass the card checksum are cards; timestamps and order numbers stay."""
    return "[number removed]" if _luhn(re.sub(r"\D", "", m.group(0))) else m.group(0)


def _token(m):
    s = m.group(0)
    if re.fullmatch(r"[a-z0-9_]+", s) and s.count("_") >= 2:  # snake_case names are not secrets
        return s
    return "[token removed]"


SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[private key removed]"),
    # NAME=VALUE where the name says it is secret: OPENAI_API_KEY=..., aws_secret_access_key = ..., token: ...
    (re.compile(r"(?i)\b([A-Za-z0-9_]*(?:secret|token|api[_\-]?key|access[_\-]?key|password|passwd|pwd|passcode|credential)[A-Za-z0-9_]*)"
                r"(\s*[:=：]\s*)[\"']?[^\s\"'\[]{3,}"), r"\1\2[removed]"),
    (re.compile(r"(密碼|密码|パスワード)(\s*(?:是|為|为|[:=：])?\s*)[A-Za-z0-9!@#$%^&*._\-]{3,}"), r"\1\2[removed]"),
    (re.compile(r"(?i)\b(password|passcode|pin)(\s+(?:is|was)\s+)\S{3,}"), r"\1\2[removed]"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"), "[token removed]"),
    (re.compile(r"\b(?:sk|pk|rk)-[A-Za-z0-9_\-]{16,}"), "[key removed]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "[key removed]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"), "[key removed]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[key removed]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}"), "[key removed]"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"), "[key removed]"),
    (re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)*\.(?!(?:png|jpe?g|gif|svg|webp|ico|bmp)\b)[A-Za-z]{2,}\b"), "[email removed]"),
    (re.compile(r"(?<!\d)\d(?:[ \-]?\d){12,18}(?!\d)"), _card),
    (re.compile(r"(?<![A-Za-z0-9])[A-Z][12]\d{8}(?!\d)"), "[id removed]"),  # Taiwan national ID
    (re.compile(r"(?<!\d)(?:\+?886[\s\-]?|0)9\d{2}[\s\-]?\d{3}[\s\-]?\d{3}(?!\d)"), "[phone removed]"),
    (re.compile(r"(?<![\w+])\+\d{1,3}[\s\-]?\(?\d{1,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4}(?!\d)"), "[phone removed]"),
    # long random-looking strings: letters and digits mixed, 28+ chars
    (re.compile(r"(?<![/\w])(?=[A-Za-z0-9_\-:]*\d)(?=[A-Za-z0-9_\-:]*[A-Za-z])[A-Za-z0-9_\-:]{28,}"), _token),
]

INJECTED_PREFIXES = (
    "<command-message>", "<local-command-stdout>", "<local-command-stderr>", "<local-command-caveat>",
    "<task-notification>", "<bash-input>", "<bash-stdout>", "<bash-stderr>", "<user-prompt-submit-hook>",
    "<voice_instructions>", "<system-reminder>", "<environment_context>", "<user_instructions>",
    "Caveat: The messages below were generated", "[Request interrupted", "Stop hook feedback",
    "Base directory for this skill", "This session is being continued", "Tool loaded.", "<ide_opened_file>", "<ide_selection>",
)

TAG_BLOCKS = re.compile(
    r"<(system-reminder|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|ide_opened_file|ide_selection|"
    r"environment_context|user_instructions|EPHEMERAL_MESSAGE)\b[^>]*>[\s\S]*?</\1>",
    re.I,
)


URL = re.compile(r"https?://[^\s<>\"'）)\]]+")


def short_url(m):
    """Keep only the site and the first path part: query strings and deep paths often hold tokens."""
    rest = re.sub(r"^https?://", "", m.group(0)).split("?", 1)[0].split("#", 1)[0]
    parts = [p for p in rest.split("/") if p]
    if not parts:
        return "[link]"
    shown = parts[0] + ("/" + parts[1] if len(parts) > 1 and len(parts[1]) <= 24 else "")
    return "[link " + shown + ("/…" if len(parts) > 2 else "") + "]"


def clean_text(text):
    """Return the user's own words, or '' when the message is machine-injected."""
    if not isinstance(text, str):
        return ""
    t = text.replace("\r\n", "\n").strip()
    if not t:
        return ""
    m = re.search(r"<USER_REQUEST>([\s\S]*?)</USER_REQUEST>", t)
    if m:
        t = m.group(1).strip()
    if "<command-name>" in t:  # a slash command: keep its name and what the user typed after it
        args = re.search(r"<command-args>([\s\S]*?)</command-args>", t)
        name = re.search(r"<command-name>([\s\S]*?)</command-name>", t)
        t = ((name.group(1).strip() + " ") if name else "") + (args.group(1).strip() if args else "")
        t = t.strip()
    t = TAG_BLOCKS.sub("", t).strip()
    if not t or t.startswith(INJECTED_PREFIXES):
        return ""
    t = URL.sub(short_url, t)
    for pat, rep in SECRET_PATTERNS:
        t = pat.sub(rep, t)
    if len(t) > LONG_MESSAGE:
        t = t[:KEEP_OF_LONG].rstrip() + f" … [+{len(t) - KEEP_OF_LONG} chars of pasted text trimmed]"
    return t


def talker_lines(text):
    """Antigravity voice mode wraps speech in <talker_agent_context>; keep only the user's lines."""
    return [m.group(1) for m in re.finditer(r'\]\s*user:\s*"([\s\S]*?)"\s*(?=\n\[|\n?</|$)', text)]


# ───────────────────────── sources ─────────────────────────
# Each source returns a list of conversations:
#   {"id": str, "title": str, "where": project folder if known, "messages": [(iso_ts or None, text), ...]}

def _conv(cid, title, messages, where=""):
    msgs, last = [], None
    for ts, text in messages:
        text = clean_text(text)
        if text and text != last:
            msgs.append((ts, text))
            last = text
    return {"id": cid, "title": (title or "").strip()[:120], "where": where or "", "messages": msgs} if msgs else None


def claude_code_files():
    roots = []
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        roots.append(Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects")
    roots.append(HOME / ".claude" / "projects")
    files = []
    for r in roots:
        if r.exists():
            files += [p for p in r.rglob("*.jsonl") if "subagents" not in p.parts]
    return sorted(set(files))


def claude_code_read(path):
    title, project, msgs, where = "", path.parent.name, [], ""
    for d in iter_jsonl(path):
        typ = d.get("type")
        where = where or d.get("cwd") or ""
        if typ in ("ai-title", "summary") and not title:
            title = d.get("aiTitle") or d.get("summary") or ""
            continue
        if typ != "user" or d.get("isMeta") or d.get("isSidechain") or d.get("toolUseResult") is not None:
            continue
        if str(d.get("entrypoint", "")).startswith("sdk"):
            return [None]  # started by a script (claude -p / Agent SDK), not typed by the user
        content = (d.get("message") or {}).get("content")
        if isinstance(content, list):
            parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
            if any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
                continue
            content = "\n".join(parts)
        msgs.append((to_iso(d.get("timestamp")), content))
    return [_conv(path.stem, title or project, msgs, where or project)]


def antigravity_files():
    files = []
    for base in (HOME / ".gemini" / "antigravity", HOME / ".gemini" / "antigravity-cli"):
        files += glob.glob(str(base / "brain" / "*" / ".system_generated" / "logs" / "transcript.jsonl"))
    return sorted(Path(f) for f in files)


def antigravity_read(path):
    cid = path.parents[2].name
    base = path.parents[4]
    title = ""
    ann = base / "annotations" / f"{cid}.pbtxt"
    if ann.exists():
        m = re.search(r'title:"((?:[^"\\]|\\.)*)"', ann.read_text(encoding="utf-8", errors="replace"))
        if m:
            raw = m.group(1)
            try:
                title = codecs.escape_decode(raw.encode("utf-8"))[0].decode("utf-8", "replace") if "\\" in raw else raw
            except ValueError:
                title = raw
    msgs = []
    for d in iter_jsonl(path):
        if d.get("type") != "USER_INPUT":
            continue
        content = d.get("content") or ""
        ts = to_iso(d.get("created_at"))
        req = re.search(r"<USER_REQUEST>([\s\S]*?)</USER_REQUEST>", content)
        body = req.group(1).strip() if req else content
        if body.startswith("<talker_agent_context>"):
            for line in talker_lines(body):
                msgs.append((ts, line))
        else:
            msgs.append((ts, body))
    return [_conv(cid, title, msgs)]


def _zst_text(path):
    """Codex compresses sessions older than 7 days to .jsonl.zst; Python 3.14+ reads them without extra packages."""
    try:
        from compression import zstd  # Python 3.14+
    except ImportError:
        return None
    with zstd.open(path, "rt", encoding="utf-8", errors="replace") as f:
        return f.read()


def codex_files():
    base = Path(os.environ.get("CODEX_HOME") or (HOME / ".codex"))
    files = []
    for sub in ("sessions", "archived_sessions"):
        if (base / sub).exists():
            files += list((base / sub).rglob("rollout-*.jsonl")) + list((base / sub).rglob("rollout-*.jsonl.zst"))
    return sorted(files)


def _codex_titles():
    titles = {}
    for d in iter_jsonl(Path(os.environ.get("CODEX_HOME") or (HOME / ".codex")) / "session_index.jsonl"):
        if d.get("id"):
            titles[d["id"]] = d.get("thread_name") or ""
    return titles


CODEX_TITLES = None


def codex_read(path):
    global CODEX_TITLES
    if CODEX_TITLES is None:
        CODEX_TITLES = _codex_titles()
    if path.suffix == ".zst":
        text = _zst_text(path)
        if text is None:
            sys.stderr.write(f"[who-am-i] {path.name} is compressed; Python 3.14+ is needed to read it\n")
            return []
        records = []
        for line in text.splitlines():
            try:
                records.append(json.loads(line))
            except ValueError:
                pass
    else:
        records = iter_jsonl(path)
    msgs, sid, where = [], path.stem, ""
    for d in records:
        p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
        if d.get("type") == "session_meta":
            if p.get("parent_thread_id") or p.get("forked_from_id"):
                return []  # sub-agent or fork: its "user" turns were not typed by the user
            sid = p.get("id") or sid
            where = p.get("cwd") or ""
            continue
        if d.get("type") != "event_msg":
            continue
        ts = to_iso(d.get("timestamp"))
        if p.get("type") == "user_message":
            text = p.get("message") or ""
        elif p.get("type") == "item_completed" and (p.get("item") or {}).get("type") == "UserMessage":
            text = "\n".join(c.get("text", "") for c in (p["item"].get("content") or []) if isinstance(c, dict) and c.get("type") == "text")
        else:
            continue
        marker = "## My request for Codex:"
        if marker in text:
            text = text.split(marker, 1)[1]
        msgs.append((ts, text))
    return [_conv(sid, CODEX_TITLES.get(sid, ""), msgs, where)]


def cursor_files():
    files = []
    for d in app_data_dirs("Cursor"):
        f = d / "User" / "globalStorage" / "state.vscdb"
        if f.exists():
            files.append(f)
    return files


def _open_sqlite_copy(path):
    tmpdir = Path(tempfile.mkdtemp(prefix="whoami-"))
    for suffix in ("", "-wal", "-shm"):
        src = Path(str(path) + suffix)
        if src.exists():
            shutil.copy2(src, tmpdir / (path.name + suffix))
    return sqlite3.connect(str(tmpdir / path.name)), tmpdir


def cursor_read(path):
    """Walk each chat's own message list. Never scan every bubble: Cursor 3.x copies whole chats when agents branch."""
    con, tmpdir = _open_sqlite_copy(path)
    result = []
    try:
        for key, value in con.execute("select key, value from cursorDiskKV where key like 'composerData:%'").fetchall():
            try:
                d = json.loads(value)
            except (TypeError, ValueError):
                continue
            cid = key.split(":", 1)[1]
            msgs = []
            for b in d.get("conversation") or []:  # older layout keeps messages inline
                if isinstance(b, dict) and b.get("type") == 1:
                    msgs.append((to_iso(b.get("createdAt") or d.get("createdAt")), b.get("text") or ""))
            for head in d.get("fullConversationHeadersOnly") or []:
                if not isinstance(head, dict) or head.get("type") != 1 or not head.get("bubbleId"):
                    continue
                row = con.execute("select value from cursorDiskKV where key = ?", (f"bubbleId:{cid}:{head['bubbleId']}",)).fetchone()
                if not row:
                    continue
                try:
                    b = json.loads(row[0])
                except (TypeError, ValueError):
                    continue
                msgs.append((to_iso(b.get("createdAt") or d.get("createdAt")), b.get("text") or ""))
            result.append(_conv(cid, d.get("name") or "", msgs))
    except sqlite3.Error as e:
        sys.stderr.write(f"[who-am-i] could not read Cursor history: {e}\n")
    finally:
        con.close()
        shutil.rmtree(tmpdir, ignore_errors=True)
    return result


def gemini_cli_files():
    roots = [HOME / ".gemini" / "tmp", HOME / ".cache" / "gemini" / "tmp"]
    return sorted(Path(f) for r in roots for f in glob.glob(str(r / "*" / "logs.json")))


def gemini_cli_read(path):
    """logs.json holds only what the user typed; slash commands, '?' help and '!' shell lines are skipped."""
    data = load_json(path, [])
    sessions = {}
    for d in data if isinstance(data, list) else []:
        if not isinstance(d, dict) or d.get("type") != "user":
            continue
        text = (d.get("message") or "").strip()
        if not text or text[0] in "/?!":
            continue
        sessions.setdefault(d.get("sessionId") or path.parent.name, []).append((to_iso(d.get("timestamp")), text))
    root_file = path.parent / ".project_root"
    where = root_file.read_text(encoding="utf-8", errors="replace").strip() if root_file.exists() else ""
    name = Path(where).name if where else path.parent.name
    return [_conv(sid, name, msgs, where) for sid, msgs in sessions.items()]


# ── web exports (placed in ~/who-am-i/imports by find-exports / import) ──

def import_files(provider):
    root = IMPORTS / provider
    if not root.exists():
        return []
    if provider == "gemini-web":
        files = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (".json", ".html")
                 and any("gemini" in part.lower() for part in p.parts[len(root.parts):])]
        # an export made as both JSON and HTML has e.g. MyActivity.json next to MyActivity.html: read only the JSON
        json_twins = {(p.parent, p.stem) for p in files if p.suffix.lower() == ".json"}
        return sorted(p for p in files if p.suffix.lower() == ".json" or (p.parent, p.stem) not in json_twins)
    return sorted(root.rglob("conversations*.json"))


def _json_list(path, key):
    data = load_json(path, [])
    if isinstance(data, dict):
        data = data.get(key) or []
    return data if isinstance(data, list) else []


def claude_web_read(path):
    result = []
    for c in _json_list(path, "conversations"):
        if not isinstance(c, dict):
            continue
        msgs = []
        for m in c.get("chat_messages") or []:
            if m.get("sender") != "human":
                continue
            # content[] is the source of truth; skip system-injected blocks and tool results
            parts = [x.get("text", "") for x in m.get("content") or [] if isinstance(x, dict) and x.get("type") == "text"]
            text = "\n".join(p for p in parts if p) or m.get("text") or ""
            msgs.append((to_iso(m.get("created_at")), text))
        msgs.sort(key=lambda x: x[0] or "")
        result.append(_conv(c.get("uuid") or "", c.get("name") or (c.get("summary") or "")[:60], msgs))
    return result


CHATGPT_SKIP_TYPES = {"user_editable_context", "model_editable_context", "about_user_message", "about_model_message"}


def chatgpt_read(path):
    result = []
    for c in _json_list(path, "conversations"):
        if not isinstance(c, dict):
            continue
        mapping = c.get("mapping") or {}
        # follow the branch the user last looked at: current_node → root
        node_id = c.get("current_node")
        if node_id not in mapping:
            leaves = [k for k, v in mapping.items() if not any((w or {}).get("parent") == k for w in mapping.values())]
            node_id = max(leaves, key=lambda k: ((mapping[k] or {}).get("message") or {}).get("create_time") or 0, default=None)
        chain, seen = [], set()
        while node_id and node_id in mapping and node_id not in seen:
            seen.add(node_id)
            chain.append(mapping[node_id] or {})
            node_id = (mapping[node_id] or {}).get("parent")
        msgs = []
        for node in reversed(chain):
            msg = node.get("message") or {}
            if (msg.get("author") or {}).get("role") != "user":
                continue
            meta = msg.get("metadata") or {}
            content = msg.get("content") or {}
            if meta.get("is_visually_hidden_from_conversation") or meta.get("is_user_system_message") \
                    or content.get("content_type") in CHATGPT_SKIP_TYPES:
                continue
            text = "\n".join(p for p in content.get("parts") or [] if isinstance(p, str))
            msgs.append((to_iso(msg.get("create_time") or c.get("create_time")), text))
        result.append(_conv(c.get("id") or c.get("conversation_id") or "", c.get("title") or "", msgs))
    return result


# Takeout writes "Prompted <text>" in English accounts; other languages use their own word.
PROMPT_PREFIXES = ("Prompted", "已提示", "提示", "Eingegebener Prompt", "送信したメッセージ", "Branched")
NBSP = (chr(0xA0), chr(0x202F))  # non-breaking spaces used by Takeout
ZH_DATE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日\s*(凌晨|清晨|早上|上午|中午|下午|傍晚|晚上)?\s*(\d{1,2}):(\d{2}):(\d{2})")
ZH_PM = ("中午", "下午", "傍晚", "晚上")
EN_DATE = re.compile(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4}),? (\d{1,2}):(\d{2}):(\d{2})\s*([AP]M)?")
MONTHS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def _plain(s):
    s = s or ""
    for ch in NBSP:
        s = s.replace(ch, " ")
    return s


def _parse_activity_date(s):
    s = _plain(s)
    m = ZH_DATE.search(s)
    if m:
        y, mo, d, ap, h, mi, se = m.groups()
        h = int(h)
        if ap in ZH_PM and not (ap == "中午" and h == 11):
            h = h % 12 + 12
        elif ap and h == 12:
            h = 0
        return f"{y}-{int(mo):02d}-{int(d):02d}T{h:02d}:{mi}:{se}Z"
    m = EN_DATE.search(s)
    if m:
        mon, d, y, h, mi, se, ap = m.groups()
        h = int(h) % 12 + (12 if ap == "PM" else 0) if ap else int(h)
        return f"{y}-{MONTHS.get(mon, 1):02d}-{int(d):02d}T{h:02d}:{mi}:{se}Z"
    return None


def _strip_prompt(title, extra_prefix=None):
    title = _plain(title).strip()
    for p in PROMPT_PREFIXES + ((extra_prefix,) if extra_prefix else ()):
        if title.startswith(p):
            rest = title[len(p):].lstrip(" :：")
            return rest or None
    return None


def _common_prefix(titles):
    """Unknown account language: use the word most titles start with, if it clearly dominates."""
    words = [t.split(" ", 1)[0] for t in titles if " " in t]
    if not words:
        return None
    word = max(set(words), key=words.count)
    return word if words.count(word) >= 0.6 * len(titles) else None


def gemini_web_read(path):
    rows = []  # (ts, raw_title, conversation_url)
    if path.suffix.lower() == ".json":
        for d in _json_list(path, "items"):
            if not isinstance(d, dict) or "gemini" not in str(d.get("header", "")).lower():
                continue
            url = next((x.get("url", "") for x in d.get("details") or [] if isinstance(x, dict) and "gemini.google.com/app/" in x.get("url", "")), "")
            rows.append((to_iso(d.get("time")), _plain(d.get("title") or ""), url))
    else:
        raw = path.read_text(encoding="utf-8", errors="replace")
        if "outer-cell" not in raw:
            return []
        for cell in raw.split('<div class="outer-cell')[1:]:
            m = re.search(r'mdl-typography--body-1">([\s\S]*?)<br>', cell)
            if not m:
                continue
            title = _plain(html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip()
            # the date line follows the prompt, sometimes after an "Attached 1 file." line
            ts = _parse_activity_date(re.sub(r"<[^>]+>", " ", cell[m.end(1):m.end(1) + 600]))
            url = re.search(r"https://gemini\.google\.com/app/[0-9a-f]+", cell)
            rows.append((ts, title, url.group(0) if url else ""))
    extra = None
    if rows and not any(_strip_prompt(t) for _, t, _ in rows):
        extra = _common_prefix([t for _, t, _ in rows])
    convs = {}
    for ts, title, url in rows:
        text = _strip_prompt(title, extra)
        if text:
            key = url.rsplit("/", 1)[-1] if url else (ts or "unknown")[:10]
            convs.setdefault(key, []).append((ts, text))
    result = []
    for key, msgs in convs.items():
        msgs.sort(key=lambda x: x[0] or "")
        result.append(_conv(f"gemini-{key}", "", msgs))
    return result


SOURCES = {
    "claude-code": {"label": "Claude Code", "files": claude_code_files, "read": claude_code_read},
    "antigravity": {"label": "Antigravity", "files": antigravity_files, "read": antigravity_read},
    "codex": {"label": "Codex CLI", "files": codex_files, "read": codex_read},
    "cursor": {"label": "Cursor", "files": cursor_files, "read": cursor_read},
    "gemini-cli": {"label": "Gemini CLI", "files": gemini_cli_files, "read": gemini_cli_read},
    "claude-web": {"label": "Claude (web)", "files": lambda: import_files("claude-web"), "read": claude_web_read},
    "chatgpt-web": {"label": "ChatGPT (web)", "files": lambda: import_files("chatgpt-web"), "read": chatgpt_read},
    "gemini-web": {"label": "Gemini (web)", "files": lambda: import_files("gemini-web"), "read": gemini_web_read},
}
WEB_SOURCES = ("claude-web", "chatgpt-web", "gemini-web")


def _excludes():
    return [e.lower() for e in ((load_json(CONFIG, {}) or {}).get("exclude") or []) if e]


def read_source(sid):
    src = SOURCES[sid]
    by_id, skip = {}, _excludes()
    for f in src["files"]():
        if any(e in str(f).lower() for e in skip):
            continue
        try:
            for c in src["read"](Path(f)):
                if not c or any(e in c["title"].lower() or e in c["where"].lower() for e in skip):
                    continue
                # the same conversation can arrive twice (an export downloaded again): keep the fuller copy
                old = by_id.get(c["id"])
                if old is None or len(c["messages"]) > len(old["messages"]):
                    by_id[c["id"]] = c
        except Exception as e:  # one broken file must not stop the rest
            sys.stderr.write(f"[who-am-i] skipped {f}: {e}\n")
    convs = list(by_id.values())
    # resuming or forking a chat copies its earlier messages into a new file with the same time stamps
    seen = set()
    for c in convs:
        kept = []
        for ts, text in c["messages"]:
            key = (ts, text) if ts else None
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            kept.append((ts, text))
        c["messages"] = kept
    return [c for c in convs if c["messages"]]


def drop_automated(convs_by_source, min_convs=3, min_len=40):
    """Scheduled jobs and scripts send the same long prompt again and again, each time at a new moment;
    a person rarely does. Remove long messages sent word-for-word in 3+ different conversations."""
    seen = {}
    for sid, convs in convs_by_source.items():
        for c in convs:
            for _, text in c["messages"]:
                if len(text) >= min_len:
                    seen.setdefault(re.sub(r"\s+", " ", text[:300]), set()).add((sid, c["id"]))
    repeated = {k for k, v in seen.items() if len(v) >= min_convs}
    removed = 0
    for sid in list(convs_by_source):
        kept = []
        for c in convs_by_source[sid]:
            before = len(c["messages"])
            c["messages"] = [(ts, t) for ts, t in c["messages"] if re.sub(r"\s+", " ", t[:300]) not in repeated]
            removed += before - len(c["messages"])
            if c["messages"]:
                kept.append(c)
        convs_by_source[sid] = kept
    return removed


def summarize(convs, since=None):
    times = [ts for c in convs for ts, _ in c["messages"] if ts]
    is_new = (lambda ts: True) if since is None else (lambda ts: bool(ts) and ts > since)
    return {
        "conversations": len(convs),
        "messages": sum(len(c["messages"]) for c in convs),
        "first": min(times)[:10] if times else None,
        "last": max(times)[:10] if times else None,
        # never read before: everything counts as new
        "new_since_last_run": sum(1 for c in convs for ts, _ in c["messages"] if is_new(ts)),
        "new_conversations": sum(1 for c in convs if any(is_new(ts) for ts, _ in c["messages"])),
    }


# ───────────────────────── commands ─────────────────────────

def cmd_discover(args):
    state = load_json(STATE, {}) or {}
    found = []
    every = {sid: read_source(sid) for sid in SOURCES}
    drop_automated(every)
    for sid, src in SOURCES.items():
        convs = every.get(sid)
        if not convs:
            continue
        chosen = (load_json(CONFIG, {}) or {}).get("sources")
        info = {"id": sid, "label": src["label"], "web_export": sid in WEB_SOURCES,
                "selected": (sid in chosen) if chosen else sid not in WEB_SOURCES}
        info.update(summarize(convs, (state.get("sources") or {}).get(sid, {}).get("last_ts")))
        found.append(info)
    out({"work_dir": str(WORK), "sources": found,
         "not_found": [s for s in SOURCES if s not in {f["id"] for f in found}],
         "previous_run": state.get("finished_at")})


def _sniff(text):
    """Tell Claude and ChatGPT exports apart by what their conversation records contain."""
    if '"chat_messages"' in text:
        return "claude-web"
    if '"mapping"' in text:
        return "chatgpt-web"
    return None


def _classify_zip(path):
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            for n in names:
                if re.search(r"(^|/)conversations(-\d+)?\.json$", n):
                    with z.open(n) as f:
                        kind = _sniff(f.read(400000).decode("utf-8", "replace"))
                    if kind:
                        return kind
    except (zipfile.BadZipFile, OSError):
        return None
    if any("gemini" in n.lower() for n in names):  # folder names follow the account language
        return "gemini-web"
    if any(n.endswith(".zip") for n in names):
        return "nested"
    return None


def _classify_dir(path):
    for f in path.rglob("conversations*.json"):
        with open(f, encoding="utf-8", errors="replace") as fh:
            kind = _sniff(fh.read(400000))
        if kind:
            return kind
    if any("gemini" in p.name.lower() for p in path.rglob("*")):
        return "gemini-web"
    return None


def _extract_zip(path, dest):
    with zipfile.ZipFile(path) as z:
        for member in z.namelist():
            target = (dest / member).resolve()
            if os.path.commonpath([str(target), str(dest.resolve())]) != str(dest.resolve()):
                continue  # refuse paths that point outside the import folder
            if member.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(member) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
    # some exports ship a zip inside the zip
    for inner in list(dest.rglob("*.zip")):
        sub = inner.with_suffix("")
        if not sub.exists():
            sub.mkdir(parents=True)
            _extract_zip(inner, sub)


def _fingerprint(path):
    """Short hash of the file (or of every file in a folder): same content = same import."""
    h = hashlib.sha1()
    files = sorted(p for p in Path(path).rglob("*") if p.is_file()) if Path(path).is_dir() else [Path(path)]
    for f in files:
        with open(f, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
    return h.hexdigest()[:10]


SHELL_FOLDERS = chr(92).join(["Software", "Microsoft", "Windows", "CurrentVersion", "Explorer", "User Shell Folders"])
DOWNLOADS_GUID = "{374DE290-123F-4565-9164-39C4925E467B}"


def _downloads_folders():
    folders = [Path.home() / "Downloads", Path.home() / "下載", Path.home() / "ダウンロード"]
    if os.name == "nt":  # Downloads may have been moved, or put in OneDrive
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SHELL_FOLDERS) as k:
                folders.insert(0, Path(os.path.expandvars(winreg.QueryValueEx(k, DOWNLOADS_GUID)[0])))
        except OSError:
            pass
    else:
        try:
            found = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=5).stdout.strip()
            if found:
                folders.insert(0, Path(found))
        except (OSError, subprocess.SubprocessError):
            pass
    return list(dict.fromkeys(folders))


def _import(path, provider=None):
    path = Path(path)
    if path.is_dir():
        kind = provider or _classify_dir(path)
        if not kind:
            return None, str(path), "not a recognised Claude / ChatGPT / Gemini export"
        dest = IMPORTS / kind / (path.name + "-" + _fingerprint(path))
        if dest.exists():
            return kind, str(dest), "already imported"
        shutil.copytree(path, dest)
        return kind, str(dest), "copied"
    kind = provider or _classify_zip(path)
    if not kind:
        return None, str(path), "not a recognised Claude / ChatGPT / Gemini export"
    if kind == "nested":
        tmp = Path(tempfile.mkdtemp(prefix="whoami-"))
        _extract_zip(path, tmp)
        kind = _classify_dir(tmp)
        if not kind:
            shutil.rmtree(tmp, ignore_errors=True)
            return None, str(path), "not a recognised Claude / ChatGPT / Gemini export"
        dest = IMPORTS / kind / (path.stem + "-" + _fingerprint(path))
        if dest.exists():
            shutil.rmtree(tmp, ignore_errors=True)
            return kind, str(dest), "already imported"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp), str(dest))
        return kind, str(dest), "extracted"
    dest = IMPORTS / kind / (path.stem + "-" + _fingerprint(path))
    if dest.exists():
        return kind, str(dest), "already imported"
    dest.mkdir(parents=True)
    _extract_zip(path, dest)
    return kind, str(dest), "extracted"


def cmd_find_exports(args):
    folders = [Path(p) for p in (args.folder or [])] or _downloads_folders()
    results = []
    for folder in folders:
        if not folder.exists():
            continue
        for z in sorted(folder.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True):
            if z.stat().st_size > 8 * 1024 ** 3:
                continue
            kind = _classify_zip(z)
            if kind == "nested" and not re.search(r"chatgpt|openai|claude|anthropic|takeout|^data-", z.name, re.I):
                continue  # an unrelated zip that happens to contain zips
            if kind:
                k, dest, status = _import(z, kind)
                results.append({"file": str(z), "provider": k, "imported_to": dest, "status": status})
    out({"searched": [str(f) for f in folders if f.exists()], "imports": results})


def cmd_import(args):
    kind, dest, status = _import(args.path, args.provider)
    out({"provider": kind, "imported_to": dest, "status": status})


def _month_files(convs_by_source, since_by_source):
    months = {}
    for sid, convs in convs_by_source.items():
        label = SOURCES[sid]["label"]
        since = since_by_source.get(sid)
        for c in convs:
            msgs = [(ts, t) for ts, t in c["messages"] if since is None or (ts and ts > since)]
            if not msgs:
                continue
            first = next((ts for ts, _ in msgs if ts), None)
            key = (first or "unknown")[:7]
            months.setdefault(key, []).append((first or "", label, c["title"], msgs))
    return months


CHUNK_CHARS = 60000  # one chunk is about what an agent can read and digest in one go
NL = "\n"


def _write_corpus(folder, months):
    """Write one markdown file per month, split into ~60k-char parts along conversation boundaries."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.md"):  # clear the old corpus (the folder itself may be open in a shell)
        old.unlink()
    report = []
    for month in sorted(months):
        blocks = []
        for first, label, title, msgs in sorted(months[month], key=lambda x: x[0]):
            head = f"## {first[:10] or '?'} · {label}" + (f" · {title}" if title else "")
            lines = []
            for ts, text in msgs:
                stamp = ts[5:16].replace("T", " ") if ts else "--"
                lines.append(f"[{stamp}] " + text.replace(NL, NL + "    "))
            # a single huge conversation is cut into several blocks; later blocks say "(cont.)"
            cur, size, cont = [], 0, False
            for line in lines:
                if cur and size + len(line) > CHUNK_CHARS:
                    blocks.append((head + (" (cont.)" if cont else ""), cur, cont))
                    cur, size, cont = [], 0, True
                cur.append(line)
                size += len(line) + 1
            if cur:
                blocks.append((head + (" (cont.)" if cont else ""), cur, cont))
        parts, cur, size = [], [], 0
        for head, lines, cont in blocks:
            text = head + NL + NL.join(lines) + NL
            if cur and size + len(text) > CHUNK_CHARS:
                parts.append(cur)
                cur, size = [], 0
            cur.append((text, len(lines), cont))
            size += len(text)
        if cur:
            parts.append(cur)
        for i, part in enumerate(parts, 1):
            name = f"{month}.md" if len(parts) == 1 else f"{month}-part{i}.md"
            title = f"# {month}" + (f" (part {i}/{len(parts)})" if len(parts) > 1 else "")
            body = title + NL + NL + NL.join(t for t, _, _ in part)
            (folder / name).write_text(body, encoding="utf-8")
            report.append({"file": str(folder / name), "chars": len(body), "approx_tokens": _approx_tokens(len(body), body[:20000]),
                           "conversations": sum(1 for _, _, c in part if not c),
                           "messages": sum(n for _, n, _ in part)})
    return report

TEXT_EXT = {".md", ".txt", ".markdown", ".docx", ".json", ".csv"}


def _docx_text(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    xml = re.sub(r"</w:p>", NL, xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml))


def extra_documents(folders):
    """Text from folders the user chose to add (notes, CV...). PDFs and images are listed for the agent to read itself."""
    docs, other = [], []
    for folder in folders:
        root = Path(folder).expanduser()
        if not root.exists():
            continue
        for f in sorted(root.rglob("*")):
            if not f.is_file() or any(part.startswith(".") for part in f.relative_to(root).parts):
                continue
            if f.stat().st_size > 2 * 1024 ** 2:
                continue
            ext = f.suffix.lower()
            if ext in TEXT_EXT:
                try:
                    text = _docx_text(f) if ext == ".docx" else f.read_text(encoding="utf-8", errors="replace")
                except (OSError, KeyError, zipfile.BadZipFile):
                    continue
                for pat, rep in SECRET_PATTERNS:
                    text = pat.sub(rep, text)
                stamp = dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc).strftime("%Y-%m-%d")
                docs.append((stamp, str(f), text.strip()))
            elif ext in (".pdf", ".png", ".jpg", ".jpeg", ".pptx", ".xlsx"):
                other.append(str(f))
    return docs, other


def _write_extra(folder, docs):
    folder.mkdir(parents=True, exist_ok=True)
    report, part, size, n = [], [], 0, 1
    def flush():
        nonlocal part, size, n
        if part:
            name = folder / f"documents-part{n}.md"
            body = "# Documents the user added" + NL + NL + NL.join(part)
            name.write_text(body, encoding="utf-8")
            report.append({"file": str(name), "chars": len(body), "documents": len(part)})
            part, size, n = [], 0, n + 1
    for stamp, path, text in docs:
        block = f"## {stamp} · {path}" + NL + text[:CHUNK_CHARS] + NL
        if size + len(block) > CHUNK_CHARS:
            flush()
        part.append(block)
        size += len(block)
    flush()
    return report


def _approx_tokens(chars, sample):
    cjk = len(re.findall(r"[぀-ヿ㐀-鿿가-힯]", sample))
    ratio = cjk / max(len(sample), 1)
    return int(chars * (ratio * 1.0 + (1 - ratio) * 0.3))


def detect_language(convs_by_source):
    sample = "".join(t for convs in convs_by_source.values() for c in convs for _, t in c["messages"][:20])[:200000]
    if not sample:
        return "en"
    cjk = len(re.findall(r"[㐀-鿿]", sample))
    kana = len(re.findall(r"[぀-ヿ]", sample))
    hangul = len(re.findall(r"[가-힯]", sample))
    latin = len(re.findall(r"[A-Za-z]", sample))
    if cjk + kana + hangul < latin * 0.25:
        return "en"
    if kana > cjk * 0.2:
        return "ja"
    if hangul > cjk:
        return "ko"
    simplified = len(re.findall(r"[们这说时对还没为么吗个来过会让发现问题应该开]", sample))
    traditional = len(re.findall(r"[們這說時對還沒為麼嗎個來過會讓發現問題應該開]", sample))
    return "zh-CN" if simplified > traditional * 1.5 else "zh-TW"


def cmd_extract(args):
    config = load_json(CONFIG, {}) or {}
    state = load_json(STATE, {}) or {}
    wanted = [s.strip() for s in (args.sources or ",".join(config.get("sources") or [])).split(",") if s.strip()] or list(SOURCES)
    unknown = [s for s in wanted if s not in SOURCES]
    if unknown:
        out({"error": f"unknown source id(s): {unknown}", "valid": list(SOURCES)})
        sys.exit(2)
    # the full corpus always covers every configured source (quotes are checked against it);
    # with --new only the chosen sources are read for new messages and remembered by mark-done
    every = list(dict.fromkeys((config.get("sources") or []) + wanted)) if args.new else wanted
    convs_by_source = {sid: read_source(sid) for sid in every}
    automated = drop_automated(convs_by_source)
    convs_by_source = {k: v for k, v in convs_by_source.items() if v}
    full_report = _write_corpus(CORPUS / "all", _month_files(convs_by_source, {}))
    docs, unreadable = extra_documents(config.get("include") or [])
    extra_report = _write_extra(CORPUS / "all", docs) if docs else []
    full_report += extra_report
    new_report = None
    chosen = {k: v for k, v in convs_by_source.items() if k in wanted}
    if args.new:
        since = {sid: (state.get("sources") or {}).get(sid, {}).get("last_ts") for sid in chosen}
        new_report = _write_corpus(CORPUS / "new", _month_files(chosen, since))
    pending = {"sources": {}, "finished_at": None}
    for sid, convs in chosen.items():
        times = [ts for c in convs for ts, _ in c["messages"] if ts]
        pending["sources"][sid] = {"last_ts": max(times) if times else None, "messages": sum(len(c["messages"]) for c in convs)}
    save_json(PENDING, pending)
    lang = config.get("lang") or detect_language(convs_by_source)
    sample = (CORPUS / "all" / Path(full_report[0]["file"]).name).read_text(encoding="utf-8")[:20000] if full_report else ""
    total = sum(r["chars"] for r in full_report)
    result = {
        "language_detected": lang,
        "automated_messages_removed": automated,
        "sources": {sid: summarize(c) for sid, c in convs_by_source.items()},
        # ready to copy into data.json
        "page_activity": _activity(convs_by_source),
        "page_hours": _hours(convs_by_source),
        # every candidate is kept in data.json tagged with its kind; render leaves out the kinds in catchphrase_ignore
        "page_catchphrases": _catchphrases(convs_by_source, limit=60),
        "catchphrase_ignore": _ignore_choice(config),
        "page_sources": [{"name": SOURCES[sid]["label"], "messages": sum(len(c["messages"]) for c in convs),
                          "from": summarize(convs)["first"], "to": summarize(convs)["last"]}
                         for sid, convs in convs_by_source.items()],
        "page_stats": {"messages": sum(len(c["messages"]) for v in convs_by_source.values() for c in v),
                       "conversations": sum(len(v) for v in convs_by_source.values()),
                       "from": min((summarize(v)["first"] for v in convs_by_source.values() if summarize(v)["first"]), default=None),
                       "to": max((summarize(v)["last"] for v in convs_by_source.values() if summarize(v)["last"]), default=None)},
        "corpus_dir": str(CORPUS / "all"),
        "months": full_report,
        "agent_should_read_itself": unreadable,
        "total_chars": total,
        "approx_tokens": _approx_tokens(total, sample),
    }
    if new_report is not None:
        new_total = sum(r["chars"] for r in new_report)
        result.update({"new_dir": str(CORPUS / "new"), "new_months": new_report, "new_chars": new_total,
                       "new_approx_tokens": _approx_tokens(new_total, sample)})
    out(result)


def _activity(convs_by_source):
    months = {}
    for convs in convs_by_source.values():
        for c in convs:
            for ts, _ in c["messages"]:
                if ts:
                    months[ts[:7]] = months.get(ts[:7], 0) + 1
    return [{"month": m, "messages": n} for m, n in sorted(months.items())]


def _hours(convs_by_source):
    """24-hour distribution in the local timezone plus peak hour and night-owl percentage (23:00-04:59)."""
    local_tz = dt.datetime.now().astimezone().tzinfo
    off = dt.datetime.now().astimezone().utcoffset() or dt.timedelta()
    mins = int(off.total_seconds() // 60)
    sign = "+" if mins >= 0 else "-"
    am = abs(mins)
    tz_label = f"UTC{sign}{am // 60:02d}:{am % 60:02d}"
    bins = [0] * 24
    for convs in convs_by_source.values():
        for c in convs:
            for ts, _ in c["messages"]:
                if not ts:
                    continue
                try:
                    d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(local_tz)
                    bins[d.hour] += 1
                except ValueError:
                    continue
    total = sum(bins)
    peak_hour = max(range(24), key=lambda h: bins[h]) if total else 0
    night = bins[23] + sum(bins[:5])
    return {
        "hours": bins,
        "peak_hour": peak_hour,
        "night_owl_pct": round(night * 100 / total) if total else 0,
        "tz": tz_label,
    }


_STOP_PHRASES = {
    "好的", "好", "對", "是", "嗯", "喔", "哦", "謝謝", "感謝", "可以", "沒問題", "了解", "收到",
    "確定", "繼續", "試試看", "請問", "幫我", "幫我看", "看一下", "這張", "這個", "那個", "還有",
    "不是", "對啊", "沒錯", "所以", "因為", "然後", "但是", "不過", "其實", "這樣", "那這樣",
    "沒有", "什麼", "如果", "一個", "怎麼", "知道", "自己", "時候", "直接", "感覺", "覺得",
    "應該", "意思", "一樣", "東西", "不能", "起來", "之前", "而且", "現在", "還是", "就是",
    "只是", "可是", "我們", "你們", "他們", "它們", "這些", "那些", "不要", "不用", "真的",
    "可能", "已經", "發現", "需要", "想要", "辦法", "地方", "開始", "全部", "所有", "多少",
    "這裡", "那裡", "哪裡", "裡面", "下面", "上面", "後面", "前面", "今天", "昨天", "明天",
    "最近", "目前", "原本", "本來", "比較", "好像", "早上", "中午", "下午", "晚上", "我是說",
    "是不是", "有沒有", "為什麼", "不知道", "我覺得", "應該是", "沒辦法", "的時候", "的意思",
    "的話就", "就可以", "是因為", "不要再", "怎麼會", "還是要", "什麼意思", "怎麼樣", "有可能",
    "沒關係", "等一下", "是什麼", "有沒有什麼", "怎麼辦", "可以嗎", "好不好", "對不對",
    "時間", "問題", "原因", "日期", "內容", "名稱", "價格", "金額", "項目", "備註", "狀態",
    "標題", "說明", "結果", "總計", "合計", "小計", "步驟", "路徑", "檔案", "設定",
    "委託書號", "成交價", "盤中零股", "成交股數", "預估金額",
    "ok", "okay", "yes", "no", "y", "n", "k", "gg", "thanks", "thank you", "got it",
    "looks good", "go ahead", "please", "sure", "done", "continue", "try again", "help me",
}
_CLAUSE_SPLIT = re.compile(r"[\n\r\t。！？!?；;，,、：:]+")
_TOKEN_SPLIT = re.compile(r"[\n\r\t。！？!?；;，,、：:\s]+")
_CJK_RUN = re.compile(r"[\u4e00-\u9fff]{3,}")
_NOISE_TAG = re.compile(r"\[(?:link [^\]]+|[^\]]*removed|[^\]]*trimmed)\]")
_EDGE_JUNK = re.compile(r'^[\s"\'「」『』（）()\[\]【】<>《》\-—·•*~`]+|[\s"\'「」『』（）()\[\]【】<>《》\-—·•*~`]+$')
_ENUM_NOISE = re.compile(r"^(?:reply|step|part|option|item|page|line|tab)\s*\d+$", re.I)


def _build_s2t():
    src = "儿妈干么吗这个没觉对为让问题会来还样里点东时间现发经给关开过进动后实际应该简单复杂换调写读听买卖钱车电脑网页图频声线边鸡脑残懒脏义认讲谁懂别错"
    dst = "兒媽幹麼嗎這個沒覺對為讓問題會來還樣裡點東時間現發經給關開過進動後實際應該簡單複雜換調寫讀聽買賣錢車電腦網頁圖頻聲線邊雞腦殘懶髒義認講誰懂別錯"
    pairs = dict(zip(src, dst))
    return str.maketrans("".join(pairs.keys()), "".join(pairs.values()))


_S2T = _build_s2t()


def _catchphrases(convs_by_source, limit=15):
    """Top repeated user phrases (standalone, space-separated, and embedded), zero AI tokens."""
    chunk_counts = {}
    emb_counts = {}
    for convs in convs_by_source.values():
        for c in convs:
            for _, text in c["messages"]:
                if not text or text.startswith("/"):
                    continue
                cleaned = _NOISE_TAG.sub(" ", text).translate(_S2T)
                seen_chunk = set()
                seen_emb = set()
                for line in cleaned.splitlines():
                    if "\t" in line or line.count("|") >= 2:
                        continue
                    for splitter in (_CLAUSE_SPLIT, _TOKEN_SPLIT):
                        for raw in splitter.split(line):
                            s = _EDGE_JUNK.sub("", re.sub(r"\s+", " ", raw).strip())
                            if not s or s.startswith(("http", "#", "```", "/", "$", "@")):
                                continue
                            low = s.lower()
                            if low in _STOP_PHRASES or _ENUM_NOISE.match(low) or re.fullmatch(r"[\d\W_]+", s):
                                continue
                            has_cjk = bool(re.search(r"[\u4e00-\u9fff]", s))
                            if has_cjk:
                                compact = re.sub(r"\s+", "", s)
                                if not (2 <= len(compact) <= 14) or compact.lower() in _STOP_PHRASES:
                                    continue
                                key = compact
                            else:
                                words = s.split()
                                if not (2 <= len(words) <= 5 and 4 <= len(s) <= 28):
                                    continue
                                key = low
                            seen_chunk.add(key)
                    for run in _CJK_RUN.findall(line):
                        n = len(run)
                        for k in range(3, 9):
                            if n < k:
                                break
                            for i in range(n - k + 1):
                                g = run[i:i+k]
                                if g not in _STOP_PHRASES:
                                    seen_emb.add(g)
                for k in seen_chunk:
                    chunk_counts[k] = chunk_counts.get(k, 0) + 1
                for k in seen_emb:
                    emb_counts[k] = emb_counts.get(k, 0) + 1

    merged = dict(chunk_counts)
    for phr, cnt in emb_counts.items():
        standalone = chunk_counts.get(phr, 0)
        if standalone >= max(2, int(cnt * 0.12)):
            merged[phr] = max(merged.get(phr, 0), cnt)

    candidates = [
        (cnt, phr) for phr, cnt in merged.items()
        if cnt >= 2 and not phr.startswith(("然後", "那個", "這個"))
    ]
    cset = dict((p, c) for c, p in candidates)
    ranked = sorted(candidates, key=lambda x: (-x[0], -len(x[1]), x[1]))
    picked = []
    for cnt, phr in ranked:
        if any(other != phr and phr in other and oc >= cnt * 0.65 for other, oc in cset.items()):
            continue
        if any((phr in p["phrase"] or p["phrase"] in phr) for p in picked):
            continue
        picked.append({"phrase": phr, "count": cnt})
        if len(picked) >= limit:
            break
    return picked


def _ignore_choice(config):
    # What the user chose to leave out of "most-said phrases"; never asked yet means all three
    chosen = config.get("ignore")
    if not isinstance(chosen, list):
        return list(IGNORE_CHOICES)
    return [x for x in chosen if x in IGNORE_CHOICES]


def cmd_configure(args):
    config = load_json(CONFIG, {}) or {}
    if args.ignore is not None:
        picked = [x.strip() for x in args.ignore.split(",") if x.strip()]
        bad = [x for x in picked if x not in IGNORE_CHOICES]
        if bad:
            out({"error": f"--ignore takes {', '.join(IGNORE_CHOICES)} (comma-separated, or empty for none); got {', '.join(bad)}"})
            sys.exit(2)
        config["ignore"] = picked
    if args.sources is not None:
        config["sources"] = [x.strip() for x in args.sources.split(",") if x.strip()]
    if args.lang:
        config["lang"] = args.lang
    if args.include is not None:
        config["include"] = [x for x in args.include if x]
    if args.exclude is not None:
        config["exclude"] = [x for x in args.exclude if x]
    config.setdefault("created_at", dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    save_json(CONFIG, config)
    out({"saved": str(CONFIG), "config": config})


def cmd_mark_done(args):
    pending = load_json(PENDING)
    if not pending:
        out({"error": "nothing to mark — run extract first"})
        sys.exit(2)
    state = load_json(STATE, {}) or {}
    state.setdefault("sources", {}).update(pending["sources"])
    state["finished_at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    save_json(STATE, state)
    PENDING.unlink(missing_ok=True)
    out({"saved": str(STATE), "state": state})


BIG_FIVE = ("openness", "conscientiousness", "extraversion", "agreeableness", "emotional_stability")
MBTI_AXES = ("EI", "SN", "TF", "JP")
# references/rubric.md: IPIP-NEO facets for the Big Five, the four MBTI preference pairs
BIG_FIVE_FACETS = {
    "openness": ("imagination", "artistic_interests", "emotionality", "adventurousness", "intellect", "liberalism"),
    "conscientiousness": ("self_efficacy", "orderliness", "dutifulness", "achievement_striving", "self_discipline", "cautiousness"),
    "extraversion": ("friendliness", "gregariousness", "assertiveness", "activity_level", "excitement_seeking", "cheerfulness"),
    "agreeableness": ("trust", "morality", "altruism", "cooperation", "modesty", "sympathy"),
    "emotional_stability": ("anxiety", "anger", "depression", "self_consciousness", "immoderation", "vulnerability"),
}
PRIVATE_FACETS = ("depression", "self_consciousness")
MBTI_FACETS = {
    "EI": ("recharge", "think_mode", "work_setting", "breadth", "visibility", "talk_ratio"),
    "SN": ("facts_vs_why", "present_future", "proven_vs_theory", "retelling", "status_quo", "details_first"),
    "TF": ("decision_basis", "feedback", "fairness", "fix_things_people", "emotion_comfort", "respect_vs_liked"),
    "JP": ("plan_ahead", "lists_specs", "closure", "tidy", "start_finish", "prepare_improvise"),
}
MIN_OBSERVED = 3


def _norm(s):
    return re.sub(r"\s+", "", s if isinstance(s, str) else "").lower()


def _is_text(v):
    return isinstance(v, str) and v.strip() != ""


TAG_MIN, TAG_MAX = 3, 8          # trait tags picked in Step 6.5
HEADLINE_MAX = 5                 # headline candidates shown to the user in Step 7.6
APHORISM_CANDIDATES_MAX = 40     # quote-card candidates listed for the user to pick from
APHORISM_MAX = 20                # quote cards on the page; no minimum, never padded
POOL_MAX = 50                    # bank lines the program pulls by tag before the AI reads each one
STEPS = {"drivers": (3, 5), "decisions": (3, 6)}  # as many as the notes show, never a fixed count


def _lang_pack(lang):
    """The language pack every run must load (references/lang/<lang>.md): the exact language first, then its base."""
    lang = str(lang or "").strip()
    packs = {p.stem.lower(): p for p in (SKILL_DIR / "references" / "lang").glob("*.md")}
    for name in (lang.lower(), lang.lower().split("-")[0]):
        if name in packs:
            return packs[name]
    return None


def _in_corpus(original, corpus):
    # an original may skip words with … between the kept pieces; every piece must be the user's own words
    pieces = [p for p in re.split(r"…+|\.\.\.+", str(original or "")) if _norm(p)]
    return bool(pieces) and all(_norm(p) in corpus for p in pieces)


def _tag_ids():
    t = load_json(TAGS_FILE) or {}
    return {x["id"] for x in t.get("tags", [])}


def _bank_path(lang):
    lang = str(lang or "").lower()
    if lang.startswith("zh"):
        name = "zh-TW"
    elif lang.startswith("en"):
        name = "en"
    else:
        return None
    path = SKILL_DIR / "references" / f"bank.{name}.json"
    return path if path.exists() else None


def _bank(lang):
    path = _bank_path(lang)
    data = load_json(path) if path else None
    return data.get("lines", []) if isinstance(data, dict) else None


def validate_data(data, corpus_text, candidates=None):
    errors, warnings = [], []

    def need(cond, msg):
        if not cond:
            errors.append(msg)

    if not isinstance(data, dict):
        return ["data.json must be a JSON object"], warnings
    for key in ("lang", "title", "keywords", "headline", "portrait", "drivers", "decisions", "big_five", "mbti", "topics", "timeline", "sources", "stats"):
        need(key in data, f"missing field: {key}")
    need(_is_text(data.get("headline")), "headline must be a sentence")
    cjk = str(data.get("lang") or "").lower()[:2] in ("zh", "ja", "ko")
    if _is_text(data.get("headline")):
        hl = data["headline"].strip()
        need("；" not in hl and ";" not in hl, f"headline: a well-known line or a pair of idioms, no semicolon: {hl}")
        if cjk:
            need(len(hl) <= 28, f"headline too long (at most 28 characters): {hl}")
        else:
            need(len(hl.split()) <= 12, f"headline too long (at most 12 words): {hl}")
    need(_is_text(data.get("title")) and len(data.get("title")) <= 24, "title: a short nickname, at most 24 characters")
    kws = data.get("keywords")
    need(isinstance(kws, list) and len(kws) == 3
         and all(_is_text(k) and (len(k) <= 8 if cjk else len(k.split()) <= 4) for k in kws),
         "keywords: exactly 3 idioms or short fixed expressions")
    bank = _bank(data.get("lang"))
    if bank is not None:
        # headline and keywords only come from the phrase bank (references/bank.<lang>.json)
        heads = {_norm(x.get("text")) for x in bank if x.get("type") == "headline"}
        words = {_norm(x.get("text")) for x in bank if x.get("type") == "keyword"}
        if _is_text(data.get("headline")):
            need(_norm(data["headline"]) in heads,
                 f"headline must be a headline line from the phrase bank (run candidates --tags ...): {data['headline']}")
        for k in kws if isinstance(kws, list) else []:
            if _is_text(k):
                need(_norm(k) in words, f"keyword must be a keyword line from the phrase bank: {k}")
                if _is_text(data.get("headline")):
                    need(_norm(k) not in _norm(data["headline"]), f"keyword repeats an idiom already in the headline: {k}")
        tags = data.get("tags")
        need(isinstance(tags, list) and TAG_MIN <= len(tags) <= TAG_MAX and all(t in _tag_ids() for t in tags),
             f"tags: give the {TAG_MIN}-{TAG_MAX} trait tag ids from Step 6.5 (references/tags.json)")
    if isinstance(candidates, dict):
        # Step 7.6: headlines are checked line by line; quote cards list the rewrite next to the original words
        heads = [x for x in candidates.get("headlines", []) if isinstance(x, dict)]
        need(len(heads) <= HEADLINE_MAX, f"candidates.json: at most {HEADLINE_MAX} headline candidates, each checked line by line")
        for x in heads:
            need(_is_text(x.get("why")), f"headline candidate needs why: which driver or decision each half of the line matches: {x.get('text')}")
            if bank is not None:
                need(_norm(x.get("text")) in {_norm(b.get("text")) for b in bank if b.get("type") == "headline"},
                     f"headline candidate must be a line from the phrase bank: {x.get('text')}")
        quote_cands = [x for x in candidates.get("aphorisms", []) if isinstance(x, dict)]
        need(len(quote_cands) <= APHORISM_CANDIDATES_MAX, f"candidates.json: at most {APHORISM_CANDIDATES_MAX} quote candidates")
        for x in quote_cands:
            # each rewrite is listed next to the user's own words it came from (Step 7: faithfulness check)
            need(_is_text(x.get("text")) and _is_text(x.get("tag")) and _is_text(x.get("original")),
                 f"quote candidate needs tag, text and original (the user's own words it was rewritten from): {str(x.get('text'))[:40]}")
        # what the user picked goes on the page word for word
        picked = [_norm(x.get("text")) for x in heads]
        if picked and _is_text(data.get("headline")):
            need(_norm(data["headline"]) in picked, f"headline must be one of the candidates the user picked from: {data['headline']}")
        cards = {(_norm(x.get("text")), _norm(x.get("tag"))) for x in quote_cands}
        if cards:
            for i, x in enumerate(data.get("aphorisms") or []):
                if isinstance(x, dict):
                    need((_norm(x.get("text")), _norm(x.get("tag"))) in cards,
                         f"aphorisms[{i}] must be copied exactly from the candidate the user picked: {str(x.get('text'))[:40]}")
        if corpus_text and quote_cands:
            corpus_n = _norm(corpus_text)
            for x in quote_cands:
                if _is_text(x.get("original")):
                    need(_in_corpus(x["original"], corpus_n),
                         f"quote candidate: original not found word for word in the user's messages: {x['original'][:50]}")
    portrait = data.get("portrait")
    need(isinstance(portrait, list) and portrait and all(_is_text(p) for p in portrait), "portrait must be a non-empty list of paragraphs")
    need(_lang_pack(data.get("lang")) is not None,
         f"no language pack for {data.get('lang')}: write references/lang/<lang>.md the way en.md is written before Step 7")
    for group, (lo, hi) in STEPS.items():
        items = data.get(group)
        if not isinstance(items, list):
            errors.append(f"{group} must be a list")
            continue
        need(lo <= len(items) <= hi, f"{group}: give {lo}-{hi} items")
        for i, x in enumerate(items):
            need(isinstance(x, dict) and _is_text(x.get("title")) and _is_text(x.get("body")),
                 f"{group}[{i}] needs a title and body")
            if isinstance(x, dict) and _is_text(x.get("title")):
                t = x["title"].strip()
                need(len(t) <= 4 if cjk else len(t.split()) <= 3,
                     f"{group}[{i}] title: a short established term (2-4 characters / 1-3 words): {t}")
    bf = data.get("big_five") if isinstance(data.get("big_five"), dict) else {}
    for k in BIG_FIVE:
        t = bf.get(k) if isinstance(bf.get(k), dict) else {}
        v = t.get("score")
        need(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100, f"big_five.{k}.score must be a number 0-100")
        checks = t.get("checks")
        need(isinstance(checks, list), f"big_five.{k}.checks: give the 6 rubric checks (references/rubric.md)")
        if isinstance(checks, list):
            want = BIG_FIVE_FACETS[k]
            got = [c.get("facet") if isinstance(c, dict) else None for c in checks]
            need(got == list(want), f"big_five.{k}.checks: facets must be exactly, in order: {', '.join(want)}")
            valid_items = True
            for i, c in enumerate(checks):
                sc = c.get("score") if isinstance(c, dict) else "x"
                ok_c = (isinstance(c, dict) and _is_text(c.get("item"))
                        and (sc is None or (isinstance(sc, int) and not isinstance(sc, bool) and sc in (0, 1, 2)))
                        and (sc is None or _is_text(c.get("evidence"))))
                need(ok_c, f"big_five.{k}.checks[{i}] needs item, evidence, and score 0, 1, 2 or null")
                if isinstance(c, dict) and _is_text(c.get("evidence")) and _norm(c.get("evidence")) == _norm(c.get("item")):
                    errors.append(f"big_five.{k}.checks[{i}]: item is the check itself, evidence is what was seen - they should not be the same text")
                if isinstance(c, dict) and c.get("facet") in PRIVATE_FACETS:
                    need(sc is None, f"big_five.{k}.checks[{i}]: {c.get('facet')} is never scored on a public page - set score null")
                if not ok_c:
                    valid_items = False
            if valid_items and got == list(want):
                seen = [c["score"] for c in checks if c["score"] is not None]
                need(len(seen) >= MIN_OBSERVED, f"big_five.{k}: at least {MIN_OBSERVED} checks must be observed (not null), got {len(seen)}")
                if seen:
                    expected = round(sum(seen) / (2 * len(seen)) * 100)
                    need(v == expected, f"big_five.{k}.score ({v}) must match round(sum / (2 x observed) x 100) = {expected}")
    mbti = data.get("mbti") if isinstance(data.get("mbti"), dict) else {}
    axes = {a.get("axis"): a for a in mbti.get("axes") or [] if isinstance(a, dict)}
    need(set(axes) == set(MBTI_AXES), "mbti.axes must have exactly EI, SN, TF, JP")
    letters = ""
    for ax in MBTI_AXES:
        a = axes.get(ax) or {}
        lean = a.get("lean")
        need(lean in (ax[0], ax[1]), f"mbti {ax}: lean must be {ax[0]} or {ax[1]}")
        s = a.get("strength")
        need(isinstance(s, (int, float)) and not isinstance(s, bool) and 50 <= s <= 100,
             f"mbti {ax}: strength must be 50-100 (percent toward the lean)")
        ax_checks = a.get("checks")
        need(isinstance(ax_checks, list), f"mbti {ax}: give the 6 rubric checks (references/rubric.md)")
        if isinstance(ax_checks, list):
            want = MBTI_FACETS.get(ax, ())
            got = [c.get("facet") if isinstance(c, dict) else None for c in ax_checks]
            need(got == list(want), f"mbti {ax}: facets must be exactly, in order: {', '.join(want)}")
            valid_ax = True
            for i, c in enumerate(ax_checks):
                ln = c.get("lean") if isinstance(c, dict) else "x"
                ok_c = (isinstance(c, dict) and _is_text(c.get("item"))
                        and (ln is None or (isinstance(ln, int) and not isinstance(ln, bool) and ln in (-1, 0, 1)))
                        and (ln is None or _is_text(c.get("evidence"))))
                need(ok_c, f"mbti {ax}: checks[{i}] needs item, evidence, and lean -1, 0, 1 or null")
                if isinstance(c, dict) and _is_text(c.get("evidence")) and _norm(c.get("evidence")) == _norm(c.get("item")):
                    errors.append(f"mbti {ax}: checks[{i}]: item is the check itself, evidence is what was seen - they should not be the same text")
                if not ok_c:
                    valid_ax = False
            if valid_ax and got == list(want):
                seen = [c["lean"] for c in ax_checks if c["lean"] is not None]
                need(len(seen) >= MIN_OBSERVED, f"mbti {ax}: at least {MIN_OBSERVED} checks must be observed (not null), got {len(seen)}")
                if seen:
                    tot = sum(seen)
                    exp_s = 50 + round(abs(tot) / len(seen) * 50)
                    need(s == exp_s, f"mbti {ax}: strength ({s}) must match 50 + round(abs(sum) / observed x 50) = {exp_s}")
                    if tot < 0:
                        need(lean == ax[0], f"mbti {ax}: rubric sum ({tot}) implies lean {ax[0]}, got {lean}")
                    elif tot > 0:
                        need(lean == ax[1], f"mbti {ax}: rubric sum ({tot}) implies lean {ax[1]}, got {lean}")
        qs = a.get("quotes")
        if qs is not None and qs != []:
            need(isinstance(qs, list) and 1 <= len(qs) <= 3 and all(_is_text(q) for q in qs),
                 f"mbti {ax}: quotes must be a list of 1-3 non-empty strings")
        letters += lean if lean in (ax[0], ax[1]) else "?"
    need(mbti.get("type") == letters, f"mbti.type should be {letters} to match the axes")
    topics = data.get("topics") if isinstance(data.get("topics"), list) else []
    need(3 <= len(topics) <= 10, "topics: give 3-10 topics")
    need(all(isinstance(t, dict) and _is_text(t.get("name")) and isinstance(t.get("share"), (int, float)) and _is_text(t.get("summary"))
             for t in topics),
         "every topic needs a name, a numeric share and a one-sentence summary")
    timeline = data.get("timeline") if isinstance(data.get("timeline"), list) else []
    need(8 <= len(timeline) <= 12, "timeline: give 8-12 points (route changes, reversals, final decisions)")
    need(all(isinstance(t, dict) and _is_text(t.get("when")) and _is_text(t.get("title")) and _is_text(t.get("body"))
             and _is_text(t.get("topic")) for t in timeline),
         "every timeline item needs when, topic, title and body (one plain sentence)")
    tl_topics = {t["topic"].strip() for t in timeline if isinstance(t, dict) and _is_text(t.get("topic"))}
    need(3 <= len(tl_topics) <= 4, f"timeline: use 3-4 topic tags across all points, got {len(tl_topics)}: {', '.join(sorted(tl_topics))}")
    for tp in tl_topics:
        need(len(tp) <= 6 if cjk else len(tp.split()) <= 3, f"timeline topic tag too long (a short word or two): {tp}")
    for t in timeline:
        if not isinstance(t, dict) or not _is_text(t.get("title")) or not _is_text(t.get("body")):
            continue
        title, body = t["title"].strip(), t["body"].strip()
        need("\n" not in body and not re.match(r"^\s*([-*•・]|\d+[.)、])", body),
             f"timeline body is one sentence, never a list - split a long story into separate points: {body}")
        if cjk:
            need(len(title) <= 18, f"timeline title too long (keep it about 6-14 characters): {title}")
            need(len(body) <= 42, f"timeline body too long (one sentence, about 20-42 characters): {body}")
            need(not re.search(r"(?<![其吉])[他她]", body), f"timeline body has no subject (no 他/她): {body}")
        else:
            need(len(title.split()) <= 8, f"timeline title too long (3-6 words): {title}")
            need(len(body.split()) <= 26, f"timeline body too long (one sentence, 12-26 words): {body}")
            need(not re.search(r"\b(he|she|his|her|him)\b", body, re.I), f"timeline body has no subject (no he/she): {body}")
    cps = data.get("catchphrases")
    if cps is not None:
        need(isinstance(cps, list) and all(isinstance(c, dict) and _is_text(c.get("phrase")) and isinstance(c.get("count"), int)
                                           and c.get("kind") in (None,) + IGNORE_CHOICES for c in cps),
             f"catchphrases: each needs phrase, count and optional kind ({', '.join(IGNORE_CHOICES)})")
    hide = data.get("catchphrase_ignore")
    if hide is not None:
        need(isinstance(hide, list) and all(h in IGNORE_CHOICES for h in hide),
             f"catchphrase_ignore: a list from {', '.join(IGNORE_CHOICES)}")
    aph = data.get("aphorisms")
    if aph is not None:
        need(isinstance(aph, list) and len(aph) <= APHORISM_MAX, f"aphorisms: at most {APHORISM_MAX} cards, never padded")
        if isinstance(aph, list):
            for i, x in enumerate(aph):
                need(isinstance(x, dict) and _is_text(x.get("text")) and _is_text(x.get("tag")),
                     f"aphorisms[{i}] needs a tag and one line of text")
    # every quote must be the user's real words
    if corpus_text:
        corpus = _norm(corpus_text)
        quotes = []
        for group in ("drivers", "decisions"):
            quotes += [(group, x.get("quote")) for x in data.get(group) or [] if isinstance(x, dict) and _is_text(x.get("quote"))]
        for ax in axes.values():
            quotes += [("mbti " + str(ax.get("axis")), q) for q in ax.get("quotes") or [] if _is_text(q)]
        for where, q in quotes:
            if _norm(q) not in corpus:
                errors.append(f"{where}: quote not found word-for-word in the user's messages - copy their exact words: {q[:60]}")
    else:
        warnings.append("corpus not found; quotes were not checked")
    return errors, warnings


def _corpus_text():
    """Only the user's message lines: headings hold titles that an AI wrote, so they are not quotable."""
    folder = CORPUS / "all"
    if not folder.exists():
        return ""
    lines = []
    for p in sorted(folder.glob("*.md")):
        lines += [l for l in p.read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    return "\n".join(lines)


def cmd_validate(args):
    data = load_json(Path(args.data) if args.data else DATA)
    if data is None:
        out({"ok": False, "errors": [f"cannot read {args.data or DATA}"]})
        sys.exit(1)
    cands = None if args.data else load_json(CANDIDATES)
    errors, warnings = validate_data(data, "" if args.skip_quotes else _corpus_text(), cands)
    out({"ok": not errors, "errors": errors, "warnings": warnings})
    sys.exit(0 if not errors else 1)


def _ignored_kinds(data, use_config=True):
    # the user's current choice wins; a run made before any choice keeps what it was made with
    cfg = (load_json(CONFIG) or {}) if use_config else {}
    if isinstance(cfg.get("ignore"), list):
        return [x for x in cfg["ignore"] if x in IGNORE_CHOICES]
    if isinstance(data.get("catchphrase_ignore"), list):
        return [x for x in data["catchphrase_ignore"] if x in IGNORE_CHOICES]
    return list(IGNORE_CHOICES)


def public_view(data, use_config=True):
    """What goes into the page: phrases of the left-out kinds never reach the HTML,
    and neither do raw chat sentences kept as `quote` / `quotes` (the page never shows them).
    data.json on disk keeps everything, so changing the choice only needs configure + render."""
    if not isinstance(data, dict):
        return data
    shown = dict(data)
    for group in ("drivers", "decisions"):
        if isinstance(data.get(group), list):
            shown[group] = [{k: v for k, v in x.items() if k != "quote"} if isinstance(x, dict) else x
                            for x in data[group]]
    if isinstance(data.get("mbti"), dict) and isinstance(data["mbti"].get("axes"), list):
        shown["mbti"] = dict(data["mbti"])
        shown["mbti"]["axes"] = [{k: v for k, v in a.items() if k != "quotes"} if isinstance(a, dict) else a
                                 for a in data["mbti"]["axes"]]
    if isinstance(data.get("catchphrases"), list):
        drop = set(_ignored_kinds(data, use_config))
        shown["catchphrases"] = [{k: v for k, v in c.items() if k != "kind"}
                                 for c in data["catchphrases"]
                                 if isinstance(c, dict) and c.get("kind") not in drop][:15]
    shown.pop("catchphrase_ignore", None)
    return shown


def render(data, out_path):
    tpl = TEMPLATE.read_text(encoding="utf-8")
    # "<" written as its JSON escape: no chat text can close the script tag or open an HTML comment
    payload = json.dumps(data, ensure_ascii=False).replace("<", chr(92) + "u003c")
    marker = "/*__WHO_AM_I_DATA__*/null"
    if marker not in tpl:
        raise SystemExit("template marker missing")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(tpl.replace(marker, payload), encoding="utf-8")


MBTI_IMAGE_TYPES = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg"}


def with_mbti_image(data):
    # Only the measured type's picture goes into the page; data.json on disk is left as it is
    mbti = data.get("mbti")
    if not isinstance(mbti, dict) or mbti.get("image") or not isinstance(mbti.get("type"), str):
        return data
    code = mbti["type"].strip().upper()
    if not code:
        return data
    for ext, mime in MBTI_IMAGE_TYPES.items():
        path = SKILL_DIR / "assets" / "mbti" / (code + ext)
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        rendered = dict(data)
        rendered["mbti"] = {**mbti, "image": f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")}
        return rendered
    return data


def _save_run(data):
    """Keep this run's data.json in runs/<date_time>/; nothing already saved is ever overwritten."""
    latest = _run_dirs()[:1]
    if latest and load_json(latest[0] / "data.json") == data:
        return latest[0].name          # same data as the newest run: don't add a duplicate
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    name, n = stamp, 2
    while (RUNS / name).exists():      # a second run in the same minute gets its own folder
        name, n = f"{stamp}-{n}", n + 1
    save_json(RUNS / name / "data.json", data)
    return name


def _run_order(p):
    # "2026-12-18_1519-10" sorts after "-9": compare the date-time, then the same-minute number
    stamp, n = p.name[:15], p.name[16:]
    return (stamp, int(n) if n.isdigit() else 1, p.name)


def _run_dirs():
    # newest first
    return sorted((p for p in RUNS.iterdir() if p.is_dir()), key=_run_order, reverse=True) if RUNS.exists() else []


def _all_runs():
    # newest first; the page shows the first one and lists the rest in its date menu
    runs = []
    for folder in _run_dirs():
        d = load_json(folder / "data.json")
        if not isinstance(d, dict):
            continue
        name = folder.name
        label = name.replace("_", " ")
        if len(name) >= 15 and name[10] == "_":
            label = f"{name[:10]} {name[11:13]}:{name[13:15]}" + (f" ({name[16:]})" if len(name) > 16 else "")
        runs.append({"id": name, "label": label, "data": with_mbti_image(public_view(d))})
    return runs


def cmd_render(args):
    data_path = Path(args.data) if args.data else DATA
    data = load_json(data_path)
    if data is None:
        out({"ok": False, "error": f"cannot read {data_path}"})
        sys.exit(1)
    cands = None if (args.data or args.out) else load_json(CANDIDATES)
    errors, warnings = validate_data(data, "" if args.skip_quotes else _corpus_text(), cands)
    if errors and not args.force:
        out({"ok": False, "errors": errors, "hint": "fix data.json, then render again"})
        sys.exit(1)
    target = Path(args.out) if args.out else PROFILE
    run = None
    if args.out or args.data:
        # a one-off page (demo, preview): only this data, no run is saved
        render(with_mbti_image(public_view(data, use_config=False)), target)
    else:
        run = _save_run(data)
        render({"runs": _all_runs()}, target)
    if not args.no_open:
        webbrowser.open(target.resolve().as_uri())
    out({"ok": True, "profile": str(target), "run": run, "runs_dir": str(RUNS), "warnings": warnings})


def cmd_candidates(args):
    """Pull the bank lines that share the person's trait tags (Step 7.6 pool). The AI then reads every line."""
    ids = _tag_ids()
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    bad = [t for t in tags if t not in ids]
    if bad or not TAG_MIN <= len(tags) <= TAG_MAX:
        out({"ok": False, "error": f"give {TAG_MIN}-{TAG_MAX} tag ids from references/tags.json", "unknown": bad})
        sys.exit(1)
    lang = args.lang or (load_json(DATA) or {}).get("lang") or (load_json(CONFIG) or {}).get("lang") or "en"
    bank = _bank(lang)
    if bank is None:
        out({"ok": True, "bank": None, "note": "no phrase bank for this language: pick well-known sayings from it yourself"})
        return
    want = set(tags)

    def pool(kind):
        rows = []
        for i, x in enumerate(bank):
            if x.get("type") == kind and want & set(x.get("tags") or []):
                rows.append((-len(want & set(x["tags"])), i, x))
        # a tag match only puts a line in the pool; whether it fits the person is decided by reading it
        return [r[2] for r in sorted(rows, key=lambda r: r[:2])[:POOL_MAX]]

    cands = load_json(CANDIDATES) or {}
    cands.update({"tags": tags, "lang": lang, "pool": {"headlines": pool("headline"), "keywords": pool("keyword")}})
    cands.pop("headlines", None)  # the AI writes these after reading the pool
    save_json(CANDIDATES, cands)
    out({"ok": True, "saved": str(CANDIDATES), "pool": cands["pool"],
         "next": f"read every pool line against the notes and keep at most {HEADLINE_MAX} headlines (SKILL.md Step 7.6)"})


def cmd_status(args):
    out({"work_dir": str(WORK), "config": load_json(CONFIG), "state": load_json(STATE),
         "data": DATA.exists(), "profile": str(PROFILE) if PROFILE.exists() else None,
         "runs": [p.name for p in _run_dirs()],
         "notes": sorted(p.name for p in (WORK / "notes").glob("*.md")) if (WORK / "notes").exists() else []})


def main():
    ap = argparse.ArgumentParser(description="who-am-i helper")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("discover")
    p = sub.add_parser("find-exports")
    p.add_argument("--folder", action="append")
    p = sub.add_parser("import")
    p.add_argument("path")
    p.add_argument("--provider", choices=list(WEB_SOURCES))
    p = sub.add_parser("extract")
    p.add_argument("--sources")
    p.add_argument("--new", action="store_true", help="also write only-new messages to corpus/new")
    sub.add_parser("mark-done")
    p = sub.add_parser("validate")
    p.add_argument("--data")
    p.add_argument("--skip-quotes", action="store_true")
    p = sub.add_parser("render")
    p.add_argument("--data")
    p.add_argument("--out")
    p.add_argument("--no-open", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--skip-quotes", action="store_true")
    sub.add_parser("status")
    p = sub.add_parser("candidates")
    p.add_argument("--tags", required=True, help="3-8 trait tag ids from references/tags.json, comma-separated")
    p.add_argument("--lang")
    p = sub.add_parser("configure")
    p.add_argument("--sources", help="comma-separated source ids to read")
    p.add_argument("--lang", help="language of the page, e.g. en, zh-TW, ja")
    p.add_argument("--include", nargs="*", help="extra folders with the user's own documents")
    p.add_argument("--exclude", nargs="*", help="skip files or conversations whose path/title contains any of these")
    p.add_argument("--ignore", help="phrase kinds to leave out of most-said phrases: profanity,fillers,shortcuts (empty for none)")
    args = ap.parse_args()
    {"discover": cmd_discover, "find-exports": cmd_find_exports, "import": cmd_import, "extract": cmd_extract,
     "mark-done": cmd_mark_done, "configure": cmd_configure, "validate": cmd_validate, "render": cmd_render, "status": cmd_status,
     "candidates": cmd_candidates}[args.cmd](args)


if __name__ == "__main__":
    main()
