"""Maintainer tool for the Chinese phrase bank (not used when the skill runs).

fetch   download the original text of the classics from zh.wikisource into classics/ (git-ignored)
verify  check that every zh-TW headline line in the bank appears word for word in those originals
find    print every place a phrase appears, with the text around it

The bank (skills/who-am-i/references/bank.zh-TW.json) is built from these originals by hand:
pick lines that describe how a person does things or treats people, never a lecture.
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "classics"
BANK = ROOT / "skills" / "who-am-i" / "references" / "bank.zh-TW.json"
API = "https://zh.wikisource.org/w/api.php"
UA = "classics-fetch/1.0 (phrase bank maintenance)"

# book -> wikisource page names to try (main page, its subpages are fetched too)
BOOKS = {
    "論語": ["論語"], "孟子": ["孟子"], "荀子": ["荀子"], "韓非子": ["韓非子"],
    "莊子": ["莊子"], "道德經": ["道德經 (王弼本)", "老子 (匯校版)"], "大學": ["禮記/大學"],
    "中庸": ["禮記/中庸"], "禮記": ["禮記"], "孫子兵法": ["孫子兵法"],
    "鬼谷子": ["鬼谷子"], "墨子": ["墨子"], "呂氏春秋": ["呂氏春秋"], "淮南子": ["淮南子"],
    "史記": ["史記 (維基文庫點校本)", "史記"], "戰國策": ["戰國策 (士禮居叢書本)", "戰國策"], "三國志": ["三國志", "三國志 (維基文庫點校本)"], "資治通鑑": ["資治通鑑 (維基文庫點校本)", "資治通鑑"],
    "世說新語": ["世說新語"], "菜根譚": ["菜根譚"], "增廣賢文": ["增廣賢文", "增廣昔時賢文"],
    "格言聯璧": ["格言聯璧"], "小窗幽記": ["小窗幽記", "醉古堂劍掃"], "圍爐夜話": ["圍爐夜話"],
    "曾國藩家書": ["曾國藩家書"], "顏氏家訓": ["顏氏家訓"], "呻吟語": ["呻吟語"],
    "傳習錄": ["傳習錄"], "近思錄": ["近思錄"], "貞觀政要": ["貞觀政要"], "左傳": ["春秋左氏傳", "左傳"],
    "管子": ["管子"], "說苑": ["說苑"], "易經": ["周易", "易經"], "尚書": ["尚書"], "幽夢影": ["幽夢影"],
    "唐詩三百首": ["唐詩三百首"], "千家詩": ["千家詩"], "古文觀止": ["古文觀止"], "宋詞三百首": ["宋詞三百首"],
}


_last = [0.0]


ANTHOLOGIES = {"唐詩三百首", "千家詩", "宋詞三百首"}


def api(**params):
    params["format"] = "json"
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(8):
        wait = 2.5 - (time.time() - _last[0])  # wikisource rate-limits fast clients
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            time.sleep(int(e.headers.get("Retry-After") or 0) or 60 if e.code == 429 else 5)
        except Exception as e:
            last = e
            time.sleep(5)
    raise last


def subpages(prefix):
    names, cont = [], {}
    while True:
        d = api(action="query", list="allpages", apprefix=prefix + "/", aplimit="500", **cont)
        names += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            return names
        cont = {"apcontinue": d["continue"]["apcontinue"]}


def links(title):
    names, cont = [], {}
    while True:
        d = api(action="query", prop="links", titles=title, plnamespace="0", pllimit="500", **cont)
        for pg in d["query"]["pages"].values():
            names += [l["title"] for l in pg.get("links", [])]
        if "continue" not in d:
            return names
        cont = {"plcontinue": d["continue"]["plcontinue"]}


def contents(titles):
    out = {}
    for i in range(0, len(titles), 50):
        d = api(action="query", prop="revisions", rvprop="content", rvslots="main",
                titles="|".join(titles[i:i + 50]), redirects="1")
        for p in d["query"]["pages"].values():
            revs = p.get("revisions")
            if revs:
                out[p["title"]] = revs[0]["slots"]["main"]["*"]
    return out


def plain(wikitext):
    s = wikitext.replace("-{", "").replace("}-", "")  # language-conversion markers around a character
    s = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", s, flags=re.S)
    for _ in range(3):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'''?|^[=*#:;]+|[=]+$", "", s, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def cmd_fetch(args):
    OUT.mkdir(exist_ok=True)
    books = args.books or list(BOOKS)
    for book in books:
        path = OUT / f"{book}.txt"
        if path.exists() and not args.force:
            print(f"{book}: already there ({path.stat().st_size // 3} chars)")
            continue
        text = ""
        for name in BOOKS[book]:
            titles = [name] + subpages(name)
            pages = contents(titles)
            # a page may pull in other pages ({{:title}}): fetch those and put their text in place
            inc = sorted({m.strip() for v in pages.values() for m in re.findall(r"\{\{:([^}|]+)", v)} - set(pages))
            sub = contents(inc) if inc else {}
            for t, v in pages.items():
                pages[t] = re.sub(r"\{\{:([^}|]+)[^}]*\}\}", lambda m: sub.get(m.group(1).strip(), ""), v)
            body = "\n\n".join(f"## {t}\n{plain(pages[t])}" for t in titles if t in pages)
            if len(body) > len(text):
                text = body
            if len(text) > 20000:
                break
        if len(text) < 20000 and book in ANTHOLOGIES:
            # an anthology's main page only lists the poems: fetch each linked poem
            pages = contents(links(BOOKS[book][0]))
            inc = sorted({m.strip() for v in pages.values() for m in re.findall(r"\{\{:([^}|]+)", v)} - set(pages))
            sub = contents(inc) if inc else {}
            pages = {t: re.sub(r"\{\{:([^}|]+)[^}]*\}\}", lambda m: sub.get(m.group(1).strip(), ""), v) for t, v in pages.items()}
            text = "\n\n".join(f"## {t}\n{plain(b)}" for t, b in pages.items())
        if not text:
            print(f"{book}: NOT FOUND on wikisource")
            continue
        path.write_text(text, encoding="utf-8")
        print(f"{book}: {len(text)} chars")


# wikisource keeps old variant characters; the bank uses the forms used in Taiwan
VARIANTS = str.maketrans("爲衞説敎眞卽旣淸靑巿僞產祕峯羣啟歎踪裏綫着麪溼遊彊硏戶桮衆隣舍凌豫畱値泄竟",
                         "為衛說教真即既清青市偽產秘峰群啟嘆蹤裡線著麵濕游強研戶杯眾鄰捨淩預留值洩境")


def _norm(s):
    s = s.translate(VARIANTS)
    return re.sub(r"[\s，。、；：！？「」『』《》〈〉（）．“”‘’,.;:!?\"'—…·]", "", s)


def _corpus():
    return {p.stem: _norm(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("*.txt"))}


def cmd_verify(args):
    books = _corpus()
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    web, wrong = 0, 0
    for x in bank["lines"]:
        if x.get("type") != "headline":
            continue
        n = _norm(x["text"])
        hit = [b for b, t in books.items() if n in t]
        if not hit and x.get("found") == "classics":
            wrong += 1  # says it is in the originals, but it is not word for word
            print(f"FAIL marked classics but not found: {x['text']}  ({x.get('source', '-')})")
        elif not hit:
            web += 1
            if args.verbose:
                print(f"web: {x['text']}  ({x.get('source', '-')})")
        elif args.verbose:
            print(f"ok {x['text']} -> {', '.join(hit)}")
    print(f"{web} lines checked online, {wrong} wrongly marked as found in {len(books)} books")
    sys.exit(1 if wrong else 0)


def cmd_find(args):
    for p in sorted(OUT.glob("*.txt")):
        t = p.read_text(encoding="utf-8").translate(VARIANTS)
        for m in re.finditer(re.escape(args.text.translate(VARIANTS)), t):
            print(f"{p.stem}: …{t[max(0, m.start() - args.ctx):m.end() + args.ctx]}…".replace("\n", " "))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fetch")
    p.add_argument("books", nargs="*")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("verify")
    p.add_argument("-v", "--verbose", action="store_true")
    p = sub.add_parser("find")
    p.add_argument("text")
    p.add_argument("--ctx", type=int, default=40)
    a = ap.parse_args()
    {"fetch": cmd_fetch, "verify": cmd_verify, "find": cmd_find}[a.cmd](a)


if __name__ == "__main__":
    main()
