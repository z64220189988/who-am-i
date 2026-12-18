# Personality Rubric (30 + 24 checks)

Every Big Five and MBTI number is computed from these checks — never guessed.

## Where the checks come from

- **Big Five** — the 30 facets of the public-domain IPIP-NEO (Goldberg's International Personality Item Pool; Johnson, 2014), six per dimension. The facet names are the standard ones; each check is that facet rewritten as something you can see in a person's own messages.
- **MBTI** — the four preference pairs as the Myers-Briggs Foundation defines them (where energy goes, how information is taken in, how decisions are made, how the outer world is handled), covering the same aspects as the Open Extended Jungian Type Scales (OEJTS) item pairs. The wording is our own; no questionnaire item is copied.

The official questionnaires are filled in by the person about themselves. Here an AI reads what the person typed to AI assistants, which is a narrow and unusual setting: the person is always the one giving instructions and checking the work. So:

- **Judge only what the messages show.** If the corpus gives nothing for a check, mark it `null` (unobservable). Never turn "not seen" into a low score.
- **Talking to an AI is not talking to people.** Blunt orders or swearing at an assistant are not, on their own, evidence about how someone treats people. Use what the user says about people, plans, work and life for the people-facing checks; use the assistant exchanges only for checks about how they work and decide.
- **Some facets stay private by rule**: `depression` and `self_consciousness` are always `null`, whatever the corpus says. Their `item` is the check itself (as for every facet) and their `evidence` is "not assessed on a public page" in the user's language.
- **No facet is written for one person.** The checks describe general behavior; the evidence says what this user did.

## 1. Big Five (5 dimensions × 6 facets = 30 checks)

Each check: `{ "facet": "<id>", "item": "<check in the user's language>", "score": 0 | 1 | 2 | null, "evidence": "<what they did, with how often>" }`

- `2` = the high-scoring behavior shows up again and again, across different dates and topics
- `1` = mixed: shows up sometimes, or both sides show up
- `0` = the opposite behavior is what shows up
- `null` = the messages say nothing either way

**Formula per dimension:** `score = round(sum / (2 × observed) × 100)` where `observed` = checks that are not `null` (needs at least 3; `0`–`100`).

### `openness`
1. `imagination` — Spins out hypotheticals and "what if" scenarios beyond the task at hand.
2. `artistic_interests` — Cares about how things look, sound or feel (design, music, food, craft) and talks about it with taste.
3. `emotionality` — Notices and names their own feelings and reactions in words. (Only general emotional awareness; no private details on the page.)
4. `adventurousness` — Tries unfamiliar places, foods, tools or ways of doing things instead of the usual.
5. `intellect` — Enjoys abstract ideas: takes things apart to understand the principle behind them.
6. `liberalism` — Questions traditions, default practices and authority; is willing to rewrite the rules.

### `conscientiousness`
1. `self_efficacy` — Expects to work problems out and does; takes on hard things without waiting to be rescued.
2. `orderliness` — Keeps things organized: names, structure, files, plans, consistency.
3. `dutifulness` — Keeps their word and follows the rules they set, including their own.
4. `achievement_striving` — Sets a high bar and pushes for the best result, not just a passable one.
5. `self_discipline` — Finishes what they start; does not let tasks drift.
6. `cautiousness` — Thinks before acting: checks, backs up, confirms before changing something big.

### `extraversion`
1. `friendliness` — Warm and openly friendly toward people they mention or deal with.
2. `gregariousness` — Seeks out company, groups and social events.
3. `assertiveness` — Takes charge, states what they want and steers the direction.
4. `activity_level` — Fast pace, many things in motion at once, high output.
5. `excitement_seeking` — Goes after thrills, novelty and stimulation.
6. `cheerfulness` — Upbeat tone, jokes, enthusiasm and fun come through.

### `agreeableness`
1. `trust` — Assumes good intent; takes what others say at face value until shown otherwise.
2. `morality` — Straightforward and sincere; does not manipulate or game people.
3. `altruism` — Goes out of their way to help others and thinks of their needs.
4. `cooperation` — In a disagreement, gives ground and avoids confrontation.
5. `modesty` — Plays down their own achievements; does not show off.
6. `sympathy` — Moved by other people's situations; shows compassion.

### `emotional_stability` (high = calm; each check is the calm side of an IPIP-NEO neuroticism facet)
1. `anxiety` — Rarely worried or uneasy about what might go wrong.
2. `anger` — Slow to get irritated; stays even when things go wrong.
3. `depression` — Rarely feels down or discouraged. Always `null`, evidence "not assessed on a public page".
4. `self_consciousness` — At ease being seen; not easily embarrassed. Always `null`, evidence "not assessed on a public page".
5. `immoderation` — Holds back impulses: does not binge, splurge or act on the spur of the moment.
6. `vulnerability` — Stays steady and functional under pressure and setbacks.

---

## 2. MBTI (4 axes × 6 checks = 24 checks)

Each check: `{ "facet": "<id>", "item": "<check in the user's language>", "lean": -1 | 0 | 1 | null, "evidence": "<what they did, with how often>" }`

- `-1` = clearly the first pole (`E`, `S`, `T`, `J`)
- `0` = both, or depends on the situation
- `+1` = clearly the second pole (`I`, `N`, `F`, `P`)
- `null` = the messages say nothing either way

**Formulas per axis:** `total = sum`, `observed` = checks that are not `null` (needs at least 3)
- `lean` = first pole if `total < 0`, second pole if `total > 0` (either when `0`)
- `strength = 50 + round(abs(total) / observed × 50)` (`50`–`100`)

### `EI` — where energy goes (`-1 = E`, `+1 = I`)
1. `recharge` — Recharges with people and outings (`-1`) vs. time alone (`+1`).
2. `think_mode` — Works ideas out by talking them through with others (`-1`) vs. thinks them through alone first (`+1`).
3. `work_setting` — Prefers working in a group (`-1`) vs. working alone (`+1`).
4. `breadth` — Many acquaintances and wide social activity (`-1`) vs. a few close ties and deep focus (`+1`).
5. `visibility` — Enjoys being seen: performing, presenting, being at the center (`-1`) vs. stays out of the spotlight (`+1`).
6. `talk_ratio` — Talks more than listens, starts conversations (`-1`) vs. listens more, speaks when there is a point (`+1`).

### `SN` — how information is taken in (`-1 = S`, `+1 = N`)
1. `facts_vs_why` — Wants who / what / when and exact steps (`-1`) vs. wants the why and the principle (`+1`).
2. `present_future` — Focused on what is in front of them now (`-1`) vs. on where things are heading (`+1`).
3. `proven_vs_theory` — Trusts what has been tried and measured (`-1`) vs. reasons from models and theory (`+1`).
4. `retelling` — Tells what happened (`-1`) vs. what it meant (`+1`).
5. `status_quo` — Accepts things as they are and improves them step by step (`-1`) vs. keeps imagining how they could be redone (`+1`).
6. `details_first` — Starts from concrete details and builds up (`-1`) vs. starts from the big picture and fills in (`+1`).

### `TF` — how decisions are made (`-1 = T`, `+1 = F`)
1. `decision_basis` — Decides by logic, cost and consequences (`-1`) vs. by values and how people will feel (`+1`).
2. `feedback` — Says flaws straight out (`-1`) vs. softens the message to spare feelings (`+1`).
3. `fairness` — Applies the same rule to everyone (`-1`) vs. makes exceptions for circumstances (`+1`).
4. `fix_things_people` — Wants to fix the problem (`-1`) vs. wants to look after the person (`+1`).
5. `emotion_comfort` — Keeps emotions out of the reasoning (`-1`) vs. treats feelings as part of the reasoning (`+1`).
6. `respect_vs_liked` — Wants to be right and respected (`-1`) vs. wants to be liked and close (`+1`).

### `JP` — how the outer world is handled (`-1 = J`, `+1 = P`)
1. `plan_ahead` — Plans and books well ahead (`-1`) vs. decides close to the time (`+1`).
2. `lists_specs` — Writes lists, specs and checklists before starting (`-1`) vs. keeps it in their head and adjusts as they go (`+1`).
3. `closure` — Wants things decided and closed (`-1`) vs. keeps options open (`+1`).
4. `tidy` — Keeps things in their place (`-1`) vs. lets them pile up and sorts later (`+1`).
5. `start_finish` — Gets work done right away (`-1`) vs. works in bursts near the deadline (`+1`).
6. `prepare_improvise` — Prepares before acting (`-1`) vs. improvises on the spot (`+1`).
