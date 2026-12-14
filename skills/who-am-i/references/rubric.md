# Personality Behavior Rubric (25 + 20 Checklist)

All Big Five and MBTI numbers MUST be derived mechanically from observable chat behaviors — never guessed.

## 1. Big Five (5 dimensions × 5 items = 25 checks)

Score each item against the user's real chat logs:
- `0` = not observed / consistently opposite behavior
- `1` = occasionally observed in specific situations
- `2` = repeatedly observed across multiple conversations with clear evidence

**Formula per dimension:** `score = sum(5 items) × 10` (`0`–`100`).

### `openness`
1. Cross-domain curiosity (jumps across unrelated fields like engineering, design, gear, macro, art).
2. Questions conventional defaults ("why do it this way?", seeks first-principles reasons).
3. Experiments with new tools, workflows, or custom setups instead of sticking to stock options.
4. Connects patterns across domains (uses metaphors or structural parallels from other crafts).
5. Enjoys speculative or big-picture "what if" explorations beyond immediate tasks.

### `conscientiousness`
1. Defines specs, constraints, or acceptance criteria before starting execution.
2. Enforces visual alignment, clean structure, and consistency across related screens/files.
3. Turns repeated chores or past mistakes into scripts, checklists, or permanent rules.
4. Verifies outputs personally on real devices/views before calling work complete.
5. Rejects half-done workarounds and prefers fixing the underlying root structure.

### `extraversion`
1. Seeks social brainstorming, group consensus, or external validation before moving.
2. Energized by frequent social gatherings, team chatter, or community banter.
3. Prefers collaborative back-and-forth talk over quiet solo research blocks.
4. Actively brings up social relationships, parties, or group activities in logs.
5. Processes thoughts aloud in chatty, socially expressive tangents rather than solo execution.

### `agreeableness`
1. Uses polite cushioning, disclaimers, or softening language when disagreeing or critiquing.
2. Smooths over tension or seeks middle-ground compromise over pressing blunt facts.
3. Defers easily to AI suggestions without challenging weak logic or unsupported claims.
4. Expresses warmth, patience, or empathetic framing even when frustrated by mistakes.
5. Prioritizes keeping harmony over stating uncomfortable truths directly.

### `emotional_stability`
1. Stays calm when tools/assistants fail repeatedly without sharp profanity or venting bursts.
2. Separates process errors cleanly from immediate personal frustration.
3. Maintains steady pacing when plans break mid-way or require a full redo.
4. Rarely uses all-caps/repeated punctuation or heated exclamations during debugging.
5. Recovers composure immediately once root cause is explained or fixed.

---

## 2. MBTI (4 axes × 5 items = 20 checks)

For each axis `(FirstPole, SecondPole)`, score each item from real logs:
- `-1` = clearly leans toward `FirstPole` (`E`, `S`, `T`, `J`)
- `0` = balanced or context-dependent
- `+1` = clearly leans toward `SecondPole` (`I`, `N`, `F`, `P`)

**Formulas per axis:**
- `total = sum(5 items)` (`-5` to `+5`)
- `lean = FirstPole` if `total < 0`, else `SecondPole` if `total > 0`
- `strength = 50 + abs(total) × 10` (`50`–`100`)

### `EI` (`-1 = E`, `+1 = I`)
1. Recharges and solves hard problems alone (deep-work sprints, solo trips, solo hobbies).
2. Prefers concise execution and clear output over small talk or social banter.
3. Shares private frustrations mainly in private logs rather than seeking crowd comfort.
4. Works steadily during quiet/late hours with minimal need for external company.
5. Protects personal boundaries and autonomy against uninvited social intrusion.

### `SN` (`-1 = S`, `+1 = N`)
1. Frames problems from root patterns, abstractions, or long-term system models (`+1`) vs. concrete sensory specs and step-by-step facts (`-1`).
2. Draws cross-domain structural analogies (`+1`) vs. sticking strictly to hands-on precedent (`-1`).
3. Jumps quickly to future scenarios and "what breaks in 6 months" (`+1`) vs. immediate tangible details (`-1`).
4. Wants underlying "why" before acting (`+1`) vs. "just show me exact steps/specs that worked" (`-1`).
5. Prefers conceptual redesigns from scratch (`+1`) vs. incremental physical/hands-on tuning (`-1`).

### `TF` (`-1 = T`, `+1 = F`)
1. Evaluates decisions by logic, leverage, cost, or structural cleanliness (`-1`) vs. personal harmony and emotional resonance (`+1`).
2. Calls out flawed reasoning directly, even when blunt (`-1`) vs. cushions feedback to protect feelings (`+1`).
3. Values truth/accuracy over politeness or neutral hedging (`-1`) vs. prioritizes empathy first (`+1`).
4. Cuts favorite features or sunk work coldly once proven ineffective (`-1`) vs. keeps things out of attachment (`+1`).
5. Treats rules and accountability symmetrically regardless of intent/apologies (`-1`) vs. weighs emotional intent heavily (`+1`).

### `JP` (`-1 = J`, `+1 = P`)
1. Locks goals, order of steps, and formatting specs before starting (`-1`) vs. improvises direction on the fly (`+1`).
2. Tracks closure explicitly ("finish the current item before jumping") (`-1`) vs. leaves parallel threads open (`+1`).
3. Codifies lessons into standing checklists and permanent guardrails (`-1`) vs. relies on intuition each time (`+1`).
4. Dislikes vague open-ended ambiguity without concrete plan (`-1`) vs. enjoys keeping options fluid (`+1`).
5. Drives projects cleanly to shipped deployment/verification before moving on (`-1`) vs. explores endlessly without closing (`+1`).
