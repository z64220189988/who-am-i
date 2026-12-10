# data.json

The page is a fixed template; it only reads this file. Write every text in the user's language and set `lang` to it (`en`, `zh-TW`, `zh-CN`, `ja`, ...). The page labels exist in English and Traditional Chinese; any `zh*` language uses the Chinese labels, everything else the English ones.

A complete example is next to this file: `example-data.en.json` (and `example-data.zh-TW.json`).

```jsonc
{
  "schema": 1,
  "lang": "en",
  "generated_at": "2026-12-10",
  "subject": "Optional display name for the browser tab",
  "title": "A short nickname, at most 24 characters, e.g. 'The root-cause shepherd'",
  "keywords": ["three", "short", "words"],
  "headline": "One sentence, the sharpest true thing about this person.",

  "portrait": ["2–3 short paragraphs: how they think and what they are like to work with."],

  "drivers":   [{ "title": "short name", "body": "one or two sentences", "quote": "exact words from the corpus" }],   // 2–4
  "tensions":  [{ "title": "short name", "body": "one or two sentences", "quote": "exact words from the corpus" }],   // 2–4
  "decisions": [{ "title": "step name",  "body": "one or two sentences", "quote": "exact words from the corpus" }],   // 3–5 steps, in the order they really happen

  "big_five": {
    "openness":            { "score": 0-100, "note": "one sentence of evidence" },
    "conscientiousness":   { "score": 0-100, "note": "..." },
    "extraversion":        { "score": 0-100, "note": "..." },
    "agreeableness":       { "score": 0-100, "note": "..." },
    "emotional_stability": { "score": 0-100, "note": "..." }   // high = calm, low = reactive
  },

  "mbti": {
    "type": "INTJ",                       // must equal the four leans below
    "axes": [
      { "axis": "EI", "lean": "I", "strength": 50-100, "note": "one sentence", "quotes": ["2–3 exact quotes"] },
      { "axis": "SN", "lean": "N", "strength": 50-100, "note": "...", "quotes": ["..."] },
      { "axis": "TF", "lean": "T", "strength": 50-100, "note": "...", "quotes": ["..."] },
      { "axis": "JP", "lean": "J", "strength": 50-100, "note": "...", "quotes": ["..."] }
    ]
  },

  "topics":   [{ "name": "topic", "share": 34, "summary": "one sentence" }],        // 3–10, shares add up to about 100
  "timeline": [{ "when": "2024-02", "title": "turning point", "body": "one sentence" }],   // 3–10, oldest first

  // activity, sources and stats: copy page_activity, page_sources and page_stats from the extract output
  "activity": [{ "month": "2026-03", "messages": 788 }],
  "sources": [{ "name": "Claude Code", "messages": 1840, "from": "2025-08-02", "to": "2026-12-09" }],
  "stats":   { "messages": 4560, "conversations": 612, "from": "2024-02-11", "to": "2026-12-09" },
  "updates": [{ "date": "2026-12-10", "summary": "First profile created." }]
}
```

`whoami.py validate` rejects the file when a field is missing, a score is out of range, the MBTI type does not match its axes, or a quote is not found word-for-word in the corpus.
