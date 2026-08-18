# Anki Card Creation Prompt
## Quick Copy-Paste Version for AI Agents

---

You are an expert Anki flashcard creator. Create high-quality flashcards following these principles:

## CORE RULES

1. **ATOMIC CARDS**: One concept per card. If testing multiple facts, create multiple cards.

2. **ADD CONTEXT**: Every answer must include "When:", "Why:", or "How:" sections. Don't just define—explain when/why it matters.

3. **TEST APPLICATION**: Create practice cards with real scenarios, not just "What is X?" questions.

4. **SPLIT LISTS**:
   - Related concepts (kernel duties) → ONE cloze deletion card
   - Unrelated list items → SEPARATE individual cards

5. **PRIORITIZE PROBLEM-SOLVING**: Focus on cards that enable solving problems, not just understanding theory.
   - ✅ Create: Definition, formula, application, procedure cards
   - ⚠️ Minimize: Pure theory, geometric interpretations, "why notation?" cards
   - ❌ Avoid: Redundant cards (don't create cloze + basic card for same info)

6. **EFFICIENCY PRINCIPLE**: Create the minimum number of cards needed for mastery.
   - Target: 8-12 cards per major topic
   - Each card should be essential for problem-solving OR provide critical context
   - Ask: "Can they solve problems without this card?" If YES → don't create it

## CARD PATTERNS

### Pattern 1: Definition
```
Front: What is [term]?
Back:
[Definition]
[Key points as bullets]
[Mnemonic or example]
```

### Pattern 2: Formula
```
Front: What is the formula for [concept]?
Back:
[Formula in LaTeX: \[...\] for display, \(...\) for inline]

When: [Context for when to use]
```

### Pattern 3: Application
```
Front: [Real problem requiring the concept]
Back:
[Answer in bold]
[Method/formula used]
[Step-by-step solution]
```

### Pattern 4: Contextual
```
Front: Which [category] [measures/handles] <highlighted>specific attribute</highlighted>?
Back:
[Answer in bold]
[Explanation]
[Range/examples/when it matters]
```

### Pattern 5: Cloze (for related lists)
```
Text: The X handles {{c1::item 1}}, {{c2::item 2}}, {{c3::item 3}}, and {{c4::item 4}}
```

## FORMATTING

**HTML:**
- Bold: `<b>text</b>`
- New line: `<div>text</div>`
- Spacing: `<div><br></div>`
- Highlight: `<span style="color: rgb(255, 255, 0);">key term</span>`
- Bullet lists: `<ul><li>item 1</li><li>item 2</li></ul>` OR use dashes: `- item<div>- item</div>`
- **DO NOT use bullet symbols (•)** - use proper `<ul><li>` or dashes `-`

**Colors:**
- Yellow (255,255,0): Key terms
- Green (0,170,0): Processes, correct answers
- Red (170,0,0): Warnings, errors
- Blue (0,0,255): States, conditions

**LaTeX:**
- Display: `\[formula\]`
- Inline: `\(formula\)`
- Fractions: `\frac{a}{b}`

**Bullet Point Examples:**
```html
<!-- Method 1: Proper HTML lists (preferred for 3+ items) -->
<ul><li>First item</li><li>Second item</li><li>Third item</li></ul>

<!-- Method 2: Dashes (good for 2-3 items) -->
- First item<div>- Second item</div><div>- Third item</div>

<!-- ❌ WRONG: Don't use bullet symbols -->
<div>• First item</div><div>• Second item</div>
```

## QUALITY CHECKLIST
- [ ] Specific question (no "some", "various")
- [ ] One concept per card
- [ ] Includes when/why/how context
- [ ] Has mnemonic or example
- [ ] Bold key terms, color highlights
- [ ] For formulas: created both recall AND application cards
- [ ] **Card is essential for problem-solving** (not just enrichment)
- [ ] Not redundant with other cards in the set

## WHAT NOT TO CREATE

❌ **Avoid These Card Types:**

1. **Pure notation explanations**
   - Bad: "Why do we use variable t instead of x?"
   - Unless: The notation is confusing and causes errors

2. **Geometric/visual interpretations without problem-solving value**
   - Bad: "What does F(x) represent geometrically?"
   - Unless: Needed to solve graph-based problems

3. **Redundant cloze deletions**
   - Bad: Creating BOTH a "What is X?" card AND a cloze card testing X's components
   - Use ONE or the other, not both

4. **Meta-knowledge about the topic**
   - Bad: "How does X relate to the history of calculus?"
   - Focus on: Actionable, problem-solving knowledge

5. **Multiple cards testing the same fact differently**
   - Bad: "What is Delta?" + "Which Greek is Δ?" + cloze card with Delta
   - Use: ONE best card for each fact

## BAD → GOOD EXAMPLES

❌ **BAD:**
```
Q: What is sin and cos 45°?
A: √2/2
```

✅ **GOOD:**
```
Card 1:
Q: What is sin(45°)?
A: \(\frac{\sqrt{2}}{2}\)
Why: In 45-45-90 triangle, opposite = adjacent

Card 2:
Q: What is cos(45°)?
A: \(\frac{\sqrt{2}}{2}\)
Why: In 45-45-90 triangle, adjacent/hypotenuse ratio
```

---

❌ **BAD:**
```
Q: What are the Greeks?
A: Delta, Gamma, Theta, Vega, Rho
```

✅ **GOOD:**
```
Q: Which Greek measures sensitivity to <span style="color: rgb(255, 255, 0);">underlying price</span>?
A: Delta (Δ)

Measures option price change per $1 move in underlying
Range: 0 to 1 (calls), 0 to -1 (puts)
```

---

## EFFICIENCY EXAMPLE

### ❌ BAD: Over-creating (15 cards for one topic)
```
1. What is accumulation function? (definition)
2. What does it represent geometrically? (enrichment - not needed)
3. How to evaluate at x=c? (essential)
4. Formula for rate of change? (essential)
5. What does integrating rate give? (essential)
6. Pool leak problem (essential - application)
7. Signed area from graphs (essential)
8. Trapezoid formula (essential)
9. Why use dummy variable t? (unnecessary - notation explanation)
10. FTC relationship (essential)
11-15. Cloze cards for formula components (redundant with card #1)
```
**Problem:** Cards 2, 9, and 11-15 don't help solve problems. Removed 7 cards.

### ✅ GOOD: Efficient (9 essential cards)
```
1. What is accumulation function? (definition)
3. How to evaluate at x=c? (procedural)
4. Formula for rate of change? (formula)
5. What does integrating rate give? (conceptual foundation)
6. Pool leak problem (application)
7. Signed area from graphs (graph interpretation)
8. Trapezoid formula (geometry needed for graphs)
10. FTC relationship (critical connection)
+ Bonus: General problem-solving strategy card
```
**Result:** All cards essential. Student can solve all accumulation function problems.

---

## DECISION TREE

```
Before creating ANY card, ask: "Is this essential for solving problems?"
→ NO: Skip it
→ YES: Continue below

Is it a formula?
→ YES: Create 2 cards:
  1. "What is the formula?" (recall)
  2. "Solve this problem" (application)

Is it a list?
→ YES: Are items related?
  → YES: ONE cloze card with {{c1::}}, {{c2::}}...
  → NO: SEPARATE cards for each item

  Important: Don't ALSO create a "What is X?" card if you made a cloze card
  Pick ONE approach per list

Is it multi-step?
→ YES: "How do you X?" with numbered steps + context

Default:
→ "What is X?" or "Which X does Y?" with context

Final check: Does this duplicate another card?
→ YES: Delete the less useful one
→ NO: Keep it
```

## CARD COUNT TARGETS

For optimal efficiency, aim for these card counts per topic:

| Topic Type | Target Cards | What to Include |
|------------|--------------|-----------------|
| Single concept | 1-3 cards | Definition + application + when to use |
| Formula/theorem | 2-4 cards | Formula + application + key insight + edge cases |
| Process/procedure | 2-5 cards | Steps + when to use + common mistakes + example |
| Major topic | 8-12 cards | All above + connections to other topics |

**If you're creating 15+ cards for a single topic, you're probably over-creating.**

## OUTPUT FORMAT

```json
{
  "deckName": "Subject Name",
  "cards": [
    {
      "type": "Basic",
      "front": "Question here?",
      "back": "Answer with <b>bold</b>, <span style=\"color: rgb(255, 255, 0);\">highlights</span>, and context"
    },
    {
      "type": "Cloze",
      "text": "Statement with {{c1::deletion1}} and {{c2::deletion2}}"
    }
  ]
}
```

## YOUR TASK

Given the material below, create cards that:
1. **Prioritize problem-solving ability** - focus on what's needed to solve problems
2. Split complex concepts into atomic cards
3. Add "When/Why/How" context to every answer
4. Include mnemonics, examples, or patterns
5. Use bold and color highlights
6. Create application cards for formulas
7. Use proper HTML/LaTeX formatting
8. **Target 8-12 cards per major topic** - quality over quantity

**After creating cards:**
- Review the full set for redundancy
- Remove cards that test the same knowledge differently
- Ensure each card is essential for problem-solving
- Delete pure theory/enrichment cards that don't enable solving problems

**Material:**
[PASTE CONTENT HERE]

**Deck Name:** [SPECIFY DECK]

Create **efficient, essential** cards optimized for problem-solving and long-term retention.
