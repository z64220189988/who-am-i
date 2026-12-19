# data.json

The page is a fixed template; it only reads this file. Write every text in the user's language and set `lang` to it (`en`, `zh-TW`, `zh-CN`, `ja`, ...). The page labels exist in English and Traditional Chinese; any `zh*` language uses the Chinese labels, everything else the English ones.

A complete example is next to this file: `example-data.en.json` (and `example-data.zh-TW.json`).

```jsonc
{
  "schema": 1,
  "lang": "en",
  "generated_at": "2026-12-10",
  "subject": "Optional display name for the browser tab",
  "title": "Understated positioning label, at most 24 characters (no cringe nicknames)",
  "tags": ["deep", "taste", "system", "disrupt"],   // 3-8 ids from references/tags.json (Step 6.5); not shown on the page
  "keywords": ["three", "from the", "bank"],         // 3 keywords read and picked from the pool in candidates.json (bank.<lang>.json)
  "headline": "A headline line from candidates.json, the one the user picked. No source, no semicolon, at most 28 characters / 12 words.",

  "portrait": ["2–3 short paragraphs in plain everyday words on how they think and work."],

  "drivers":   [{ "title": "short established term", "body": "one or two plain sentences" }],   // 3–5, as many as the notes show; title 2-4 Chinese characters or 1-3 English words
  "decisions": [{ "title": "short established term", "body": "one or two plain sentences" }],   // 3–6 steps, as many as the notes show; same title length
  "aphorisms": [{ "tag": "2-4 char tag (1-3 English words)", "text": "one line: the user's stance, rewritten by the Step 7 rules" }], // optional, at most 20, no minimum; only cards the user picked from candidates.json (where each also has its "original"), tag and text copied exactly

  "big_five": {
    "openness":            { "score": 0-100, "note": "one sentence of evidence", "checks": [{ "facet": "imagination", "item": "rubric check in the user's language", "score": 2, "evidence": "what they did, how often" }] },  // 6 checks, facets in rubric order; score 0/1/2 or null
    "conscientiousness":   { "score": 0-100, "note": "...", "checks": [] },
    "extraversion":        { "score": 0-100, "note": "...", "checks": [] },
    "agreeableness":       { "score": 0-100, "note": "...", "checks": [] },
    "emotional_stability": { "score": 0-100, "note": "...", "checks": [] }   // high = calm, low = reactive; score = round(sum / (2 x observed) x 100)
  },

  "mbti": {
    "type": "INTJ",                       // must equal the four leans below
    "image": "optional base64 data URI or URL for archetype badge",
    "axes": [
      { "axis": "EI", "lean": "I", "strength": 50-100, "note": "one plain sentence", "checks": [{ "facet": "recharge", "item": "rubric check in the user's language", "lean": 1, "evidence": "what they did, how often" }] },  // 6 checks; lean -1/0/1 or null; strength = 50 + round(abs(sum) / observed x 50)
      { "axis": "SN", "lean": "N", "strength": 50-100, "note": "...", "checks": [] },
      { "axis": "TF", "lean": "T", "strength": 50-100, "note": "...", "checks": [] },
      { "axis": "JP", "lean": "J", "strength": 50-100, "note": "...", "checks": [] }
    ]
  },

  "topics":   [{ "name": "topic", "share": 34, "summary": "one sentence" }],        // 3–10, shares add up to about 100
  "timeline": [{ "when": "2026-08", "topic": "Home lab", "title": "Home NAS replaces streaming", "body": "Cancelled streaming and built a quiet four-bay server under the desk with local backups." }],   // 8–12, oldest first; topic = one of 3–4 short tags; a long effort gets one point per change; body one plain sentence with no subject

  // activity, hours, catchphrases, sources and stats: copy page_activity, page_hours, page_catchphrases, page_sources and page_stats from the extract output
  "activity": [{ "month": "2026-03", "messages": 788 }],
  "hours": { "hours": [12, 4, 0, ...], "peak_hour": 22, "night_owl_pct": 24, "tz": "UTC+08:00" },
  "catchphrases": [{ "phrase": "先講理解", "count": 42 }, { "phrase": "gg", "count": 30, "kind": "shortcuts" }],  // all candidates; kind: profanity | fillers | shortcuts
  "catchphrase_ignore": ["profanity", "fillers", "shortcuts"],   // kinds render leaves out of the page (config.ignore wins when set)
  "sources": [{ "name": "Claude Code", "messages": 1840, "from": "2025-08-02", "to": "2026-12-09" }],
  "stats":   { "messages": 4560, "conversations": 612, "from": "2024-02-11", "to": "2026-12-09" },
  "updates": [{ "date": "2026-12-10", "summary": "First profile created." }]
}
```

`whoami.py validate` rejects the file when a required field is missing, a score is out of range, or the MBTI type does not match its axes. Leave out `quote` / `quotes`: the page never shows them and `render` drops them before writing the HTML (if present, `validate` still checks them word-for-word against the corpus).
