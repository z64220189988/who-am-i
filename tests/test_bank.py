"""Phrase bank checks. Run: python tests/test_bank.py

The headline must describe how a person does things; these are the parts of that a program can check.
Whether a line lectures or is too obscure is read by a person (or Gemini) when the bank changes.
"""
import collections
import json
import re
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "skills" / "who-am-i" / "references"
MIN_HEADLINES, MIN_KEYWORDS = 3, 4  # well-known classic lines are few for some traits; a weak line is worse than a short tag
REJECTED = Path(__file__).resolve().parent / "bank-rejected.json"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tags = [t["id"] for t in json.loads((REF / "tags.json").read_text(encoding="utf-8"))["tags"]]
    assert len(tags) == 48 and len(set(tags)) == 48, "tags.json: 48 distinct tags"
    errors = []
    rejected = json.loads(REJECTED.read_text(encoding="utf-8"))
    for lang in ("zh-TW", "en"):
        lines = json.loads((REF / f"bank.{lang}.json").read_text(encoding="utf-8"))["lines"]
        norm = (lambda s: re.sub(r"[\W_]", "", s.lower()))
        heads = [x for x in lines if x["type"] == "headline"]
        words = [x for x in lines if x["type"] == "keyword"]
        kw = {norm(x["text"]) for x in words}
        dropped = {norm(t) for t in rejected[lang]}
        seen = set()
        for x in lines:
            t, n = x["text"], norm(x["text"])
            if n in seen:
                errors.append(f"{lang}: duplicate line {t}")
            seen.add(n)
            if not (1 <= len(x["tags"]) <= 3 and all(g in tags for g in x["tags"])):
                errors.append(f"{lang}: 1-3 known tags: {t} {x['tags']}")
            if x["type"] != "headline":
                continue
            for f in ("source", "found", "meaning", "fit"):
                if not str(x.get(f) or "").strip():
                    errors.append(f"{lang}: headline needs {f}: {t}")
            if ";" in t or "；" in t:
                errors.append(f"{lang}: no semicolon: {t}")
            if n in dropped:
                errors.append(f"{lang}: a reviewer already dropped this line: {t}")
            if n in kw:
                errors.append(f"{lang}: headline is also a keyword: {t}")
            if lang == "zh-TW":
                if not 5 <= len(n) <= 28:
                    errors.append(f"zh-TW: a headline is a whole line of 5-28 characters, never one idiom: {t}")
                if x["found"] not in ("classics", "web"):
                    errors.append(f"zh-TW: found must be classics or web: {t}")
            elif len(t.split()) > 12:
                errors.append(f"en: at most 12 words: {t}")
        for kind, group, least in (("headline", heads, MIN_HEADLINES), ("keyword", words, MIN_KEYWORDS)):
            c = collections.Counter(g for x in group for g in x["tags"])
            short = {g: c[g] for g in tags if c[g] < least}
            if short:
                errors.append(f"{lang}: every tag needs {least} {kind}s: {short}")
        print(f"{lang}: {len(heads)} headlines, {len(words)} keywords")
    for e in errors:
        print("FAIL", e)
    print("ok" if not errors else f"{len(errors)} problems")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
