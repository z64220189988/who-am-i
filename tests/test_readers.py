"""Reader tests with small sample exports. Run: python tests/test_readers.py"""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "who-am-i" / "scripts" / "whoami.py"


def run(env, *args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="whoami-test-"))
    dl = tmp / "dl"
    dl.mkdir()

    # ChatGPT, sharded export, with an edited branch, custom instructions and a hidden message
    conv = {"id": "c1", "title": "Trip", "create_time": 1733800000, "current_node": "n5", "mapping": {
        "root": {"id": "root", "parent": None, "message": None},
        "n0": {"id": "n0", "parent": "root", "message": {"author": {"role": "user"}, "content": {"content_type": "user_editable_context", "parts": ["about me"]}, "metadata": {}}},
        "n1": {"id": "n1", "parent": "n0", "message": {"author": {"role": "user"}, "create_time": 1733800001, "content": {"content_type": "text", "parts": ["plan a trip to Lisbon"]}, "metadata": {}}},
        "n2": {"id": "n2", "parent": "n1", "message": {"author": {"role": "assistant"}, "create_time": 1733800002, "content": {"content_type": "text", "parts": ["sure"]}, "metadata": {}}},
        "n3": {"id": "n3", "parent": "n2", "message": {"author": {"role": "user"}, "create_time": 1733800003, "content": {"content_type": "text", "parts": ["old branch text"]}, "metadata": {}}},
        "n4": {"id": "n4", "parent": "n2", "message": {"author": {"role": "user"}, "create_time": 1733800004, "content": {"content_type": "multimodal_text", "parts": [{"asset": "img"}, "edited: only 3 days"]}, "metadata": {}}},
        "n5": {"id": "n5", "parent": "n4", "message": {"author": {"role": "user"}, "create_time": 1733800005, "content": {"content_type": "text", "parts": ["hidden"]}, "metadata": {"is_visually_hidden_from_conversation": True}}}}}
    with zipfile.ZipFile(dl / "chatgpt-export.zip", "w") as z:
        z.writestr("conversations-000.json", json.dumps([conv]))
        z.writestr("export_manifest.json", "{}")

    # Claude, newer per-part zip; system-injected block must be ignored
    claude = [{"uuid": "u1", "name": "", "summary": "Budget app", "created_at": "2026-11-01T02:00:00Z", "chat_messages": [
        {"sender": "human", "text": "ignored", "content": [{"type": "injected_prompt_block", "text": "memory"}, {"type": "text", "text": "my budget sheet keeps breaking, password: hunter2"}], "created_at": "2026-11-01T02:00:01Z"},
        {"sender": "assistant", "text": "ok", "content": [{"type": "text", "text": "ok"}], "created_at": "2026-11-01T02:00:02Z"}]}]
    with zipfile.ZipFile(dl / "conversations-000.zip", "w") as z:
        z.writestr("conversations.json", json.dumps(claude))

    # Gemini Takeout, JSON; "Created" is not a prompt
    act = [{"header": "Gemini Apps", "title": "Prompted how do tariffs hit chips", "time": "2026-10-01T08:00:00.000Z", "details": [{"name": "x", "url": "https://gemini.google.com/app/0123456789abcdef"}]},
           {"header": "Gemini Apps", "title": "Created Gem", "time": "2026-10-01T08:01:00.000Z"},
           {"header": "Gemini Apps", "title": "Prompted and memory too?", "time": "2026-10-01T08:02:00.000Z", "details": [{"name": "x", "url": "https://gemini.google.com/app/0123456789abcdef"}]}]
    with zipfile.ZipFile(dl / "takeout-20261201T000000Z-001.zip", "w") as z:
        z.writestr("Takeout/My Activity/Gemini Apps/MyActivity.json", json.dumps(act))
    with zipfile.ZipFile(dl / "photos.zip", "w") as z:
        z.writestr("a.txt", "not an export")

    # Codex CLI: injected context must be skipped, IDE prefix stripped, sub-agent session ignored
    day = tmp / "codex" / "sessions" / "2026" / "12" / "01"
    day.mkdir(parents=True)
    main_rec = [{"timestamp": "2026-12-01T03:04:05Z", "type": "session_meta", "payload": {"id": "s1"}},
                {"timestamp": "2026-12-01T03:04:05Z", "type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "<environment_context>x</environment_context>"}]}},
                {"timestamp": "2026-12-01T03:04:06Z", "type": "event_msg", "payload": {"type": "user_message", "message": "fix the login bug"}},
                {"timestamp": "2026-12-01T03:05:06Z", "type": "event_msg", "payload": {"type": "user_message", "message": "ctx\n## My request for Codex:\nadd a test"}}]
    sub_rec = [{"timestamp": "2026-12-01T04:00:00Z", "type": "session_meta", "payload": {"id": "s2", "parent_thread_id": "s1"}},
               {"timestamp": "2026-12-01T04:00:01Z", "type": "event_msg", "payload": {"type": "user_message", "message": "subagent prompt"}}]
    (day / "rollout-2026-12-01T03-04-05-s1.jsonl").write_text("\n".join(json.dumps(r) for r in main_rec), encoding="utf-8")
    (day / "rollout-2026-12-01T04-00-00-s2.jsonl").write_text("\n".join(json.dumps(r) for r in sub_rec), encoding="utf-8")
    (tmp / "codex" / "session_index.jsonl").write_text(json.dumps({"id": "s1", "thread_name": "Login bug"}), encoding="utf-8")

    # Gemini Takeout from an account in another language
    zh = [{"header": "Gemini Apps", "title": "已提示 早安，今天要做什麼", "time": "2026-10-02T08:00:00.000Z"}]
    with zipfile.ZipFile(dl / "takeout-20261202T000000Z-001.zip", "w") as z:
        z.writestr("Takeout/我的活動/Gemini 應用程式/我的活動.json", json.dumps(zh, ensure_ascii=False))

    # Claude Code, in a fake home folder so the developer's own logs are never read
    proj = tmp / "scan" / ".claude" / "projects" / "C--work"
    proj.mkdir(parents=True)

    def session(name, rows, cwd="C:/work/budget", entry="cli"):
        lines = [{"type": "user", "isSidechain": False, "cwd": cwd, "entrypoint": entry, "timestamp": ts,
                  "message": {"role": "user", "content": text}} for ts, text in rows]
        (proj / f"{name}.jsonl").write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")

    first = ("2026-11-01T10:00:00.000Z", "rebuild the budget app so the totals never drift again")
    session("a", [first,
                  ("2026-11-01T10:05:00.000Z", "<command-message>fix-bug is running</command-message>\n<command-name>/fix-bug</command-name>\n<command-args>the save button does nothing on mobile</command-args>"),
                  ("2026-11-01T10:09:00.000Z", "my phone is 0912-345-678 and the key is sk-abcdefghijklmnopqrstuvwxyz")])
    session("b", [first, ("2026-11-02T09:00:00.000Z", "now add a monthly chart")])  # resumed chat: history copied
    for i, name in enumerate(("c", "d", "e")):  # a scheduled job sending the same prompt every day
        session(name, [(f"2026-11-0{i + 3}T07:56:00.000Z", "Run the nightly market report for today and post it to the channel, no questions")])
    session("f", [("2026-11-05T01:00:00.000Z", "reply OK only, this is a health check of the scheduler")], entry="sdk-cli")
    session("g", [("2026-11-06T01:00:00.000Z", "notes about the secret project roadmap")], cwd="C:/work/secret-proj")

    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    env.update(WHO_AM_I_HOME=str(tmp / "home"), WHO_AM_I_SCAN_HOME=str(tmp / "scan"), CODEX_HOME=str(tmp / "codex"))
    found = run(env, "find-exports", "--folder", str(dl))
    kinds = sorted(i["provider"] for i in found["imports"])
    assert kinds == ["chatgpt-web", "claude-web", "gemini-web", "gemini-web"], kinds

    run(env, "configure", "--sources", "claude-code,codex,chatgpt-web,claude-web,gemini-web", "--exclude", "secret-proj")
    res_full = run(env, "extract")
    assert len(res_full["page_hours"]["hours"]) == 24
    assert isinstance(res_full["page_catchphrases"], list)
    corpus = "\n".join(p.read_text(encoding="utf-8") for p in sorted((tmp / "home" / "corpus" / "all").glob("*.md")))
    for want in ("plan a trip to Lisbon", "edited: only 3 days", "how do tariffs hit chips", "and memory too?",
                 "my budget sheet keeps breaking", "fix the login bug", "add a test", "Login bug", "早安，今天要做什麼",
                 "/fix-bug the save button does nothing on mobile", "now add a monthly chart", "[phone removed]", "[key removed]"):
        assert want in corpus, f"missing: {want}"
    for bad in ("old branch text", "hidden", "about me", "memory\n", "Created Gem", "environment_context",
                "subagent prompt", "hunter2", "sure", "## My request", "nightly market report", "health check",
                "0912", "sk-abc", "secret project"):
        assert bad not in corpus, f"should not be there: {bad}"
    assert corpus.count("rebuild the budget app") == 1, "a resumed chat must not double the old messages"

    # the same Claude export downloaded again with one more message: imported, and counted once
    claude[0]["chat_messages"].append({"sender": "human", "content": [{"type": "text", "text": "and split it by month"}],
                                       "created_at": "2026-11-01T02:00:05Z"})
    with zipfile.ZipFile(dl / "conversations-000 (1).zip", "w") as z:
        z.writestr("conversations.json", json.dumps(claude))
    again = run(env, "find-exports", "--folder", str(dl))
    assert any(i["status"] == "extracted" and "(1)" in i["file"] for i in again["imports"]), again
    web = next(s for s in run(env, "discover")["sources"] if s["id"] == "claude-web")
    assert web["conversations"] == 1 and web["messages"] == 2, web
    res_full = run(env, "extract")
    assert len(res_full["page_hours"]["hours"]) == 24
    assert isinstance(res_full["page_catchphrases"], list)
    # words to leave out of "most-said phrases": all three until the user picks, then exactly what was picked
    assert res_full["catchphrase_ignore"] == ["profanity", "fillers", "shortcuts"], res_full["catchphrase_ignore"]
    run(env, "configure", "--ignore", "profanity,shortcuts")
    assert run(env, "extract")["catchphrase_ignore"] == ["profanity", "shortcuts"]
    run(env, "configure", "--ignore", "")
    assert run(env, "extract")["catchphrase_ignore"] == []
    bad = subprocess.run([sys.executable, str(SCRIPT), "configure", "--ignore", "swearing"], env=env, capture_output=True, text=True, encoding="utf-8")
    assert bad.returncode == 2, bad.stdout

    # sync: nothing new until something is added
    run(env, "mark-done")
    found = run(env, "discover")
    mine = [s for s in found["sources"] if s["id"] in ("codex", "chatgpt-web", "claude-web", "gemini-web")]
    assert len(mine) == 4 and all(s["new_since_last_run"] == 0 and s["selected"] for s in mine), mine
    # sync: a new Codex message shows up as new; reading only Codex keeps the other sources in the full corpus
    with open(day / "rollout-2026-12-01T03-04-05-s1.jsonl", "a", encoding="utf-8") as f:
        f.write("\n" + json.dumps({"timestamp": "2026-12-05T09:00:00Z", "type": "event_msg", "payload": {"type": "user_message", "message": "ship it today"}}))
    found = run(env, "discover")
    assert next(s for s in found["sources"] if s["id"] == "codex")["new_since_last_run"] == 1
    res = run(env, "extract", "--sources", "codex", "--new")
    new = "\n".join(p.read_text(encoding="utf-8") for p in sorted(Path(res["new_dir"]).glob("*.md")))
    assert "ship it today" in new and "fix the login bug" not in new, new
    full = "\n".join(p.read_text(encoding="utf-8") for p in sorted((tmp / "home" / "corpus" / "all").glob("*.md")))
    assert "my budget sheet keeps breaking" in full
    run(env, "mark-done")
    state = json.loads((tmp / "home" / "state.json").read_text(encoding="utf-8"))
    assert state["sources"]["codex"]["last_ts"].startswith("2026-12-05")
    test_render_mbti_image(tmp)
    test_runs(tmp)
    test_examples_validate()
    print("all reader tests passed")


def test_render_mbti_image(tmp):
    # a copy of the skill folder, so the picture lookup runs against throwaway assets
    skill = tmp / "skill-copy"
    (skill / "scripts").mkdir(parents=True)
    (skill / "assets" / "mbti").mkdir(parents=True)
    shutil.copy(SCRIPT, skill / "scripts" / "whoami.py")
    shutil.copy(SCRIPT.parent.parent / "assets" / "template.html", skill / "assets" / "template.html")
    types = [a + b + c + d for a in "EI" for b in "SN" for c in "TF" for d in "JP"]
    for code in types:
        ext = ".webp" if code == "INTJ" else ".png"
        (skill / "assets" / "mbti" / (code + ext)).write_bytes(f"picture-of-{code}".encode())
    data_file = tmp / "render-data.json"
    data_file.write_text(json.dumps({"mbti": {"type": " intj "}}), encoding="utf-8")
    before = data_file.read_bytes()
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    env.update(WHO_AM_I_HOME=str(tmp / "render-home"))
    page = tmp / "render-out" / "profile.html"
    r = subprocess.run([sys.executable, str(skill / "scripts" / "whoami.py"), "render", "--data", str(data_file),
                        "--out", str(page), "--no-open", "--force", "--skip-quotes"],
                       env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr + r.stdout
    html_text = page.read_text(encoding="utf-8")
    want = "data:image/webp;base64," + base64.b64encode(b"picture-of-INTJ").decode("ascii")
    assert want in html_text, "the INTJ picture should be inside the page"
    for code in types:
        if code != "INTJ":
            assert base64.b64encode(f"picture-of-{code}".encode()).decode("ascii") not in html_text, code
    assert data_file.read_bytes() == before, "render must not change data.json"
    assert not page.with_name("for-ai.md").exists(), "render must not write any extra profile file"


def test_runs(tmp):
    # a plain render keeps every run in runs/<date_time>/ and puts all of them in the page, newest first
    home = tmp / "runs-home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    env.update(WHO_AM_I_HOME=str(home))
    data = json.loads((SCRIPT.parent.parent / "references" / "example-data.en.json").read_text(encoding="utf-8"))
    (home / "data.json").write_text(json.dumps(data), encoding="utf-8")
    first = run(env, "render", "--no-open", "--skip-quotes")
    assert first["run"] and (home / "runs" / first["run"] / "data.json").exists(), first
    again = run(env, "render", "--no-open", "--skip-quotes")
    assert again["run"] == first["run"] and len(list((home / "runs").iterdir())) == 1, "same data must not add a run"
    # an older run from another day stays and shows up after the newest one
    old = dict(data, headline="older headline")
    (home / "runs" / "2025-01-02_0304").mkdir()
    (home / "runs" / "2025-01-02_0304" / "data.json").write_text(json.dumps(old), encoding="utf-8")
    run(env, "render", "--no-open", "--skip-quotes")
    page = (home / "profile.html").read_text(encoding="utf-8")
    payload = json.JSONDecoder().raw_decode(page.split("const PAYLOAD = ", 1)[1])[0]
    ids = [r["id"] for r in payload["runs"]]
    assert ids == [first["run"], "2025-01-02_0304"], ids
    assert payload["runs"][1]["label"] == "2025-01-02 03:04" and payload["runs"][1]["data"]["headline"] == "older headline"
    assert run(env, "status")["runs"] == ids
    # a different run in the same minute gets its own folder instead of replacing the first one
    (home / "data.json").write_text(json.dumps(dict(data, headline="Back to the drawing board.")), encoding="utf-8")
    third = run(env, "render", "--no-open", "--skip-quotes")
    assert third["run"] == first["run"] + "-2" or third["run"][:15] != first["run"][:15], third
    assert json.loads((home / "runs" / first["run"] / "data.json").read_text(encoding="utf-8")) == data
    (home / "runs" / "stray.txt").write_text("x", encoding="utf-8")
    assert "stray.txt" not in run(env, "status")["runs"]
    (home / "runs" / "stray.txt").unlink()
    # a one-off page (--out) saves no run
    run(env, "render", "--no-open", "--skip-quotes", "--out", str(tmp / "one-off.html"))
    assert len(list((home / "runs").iterdir())) == 3


def test_examples_validate():
    # both example people pass the checks with no "tensions" section
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    for name in ("example-data.en.json", "example-data.zh-TW.json"):
        f = SCRIPT.parent.parent / "references" / name
        assert "tensions" not in json.loads(f.read_text(encoding="utf-8")), name
        assert run(env, "validate", "--data", str(f), "--skip-quotes")["ok"], name


if __name__ == "__main__":
    main()
