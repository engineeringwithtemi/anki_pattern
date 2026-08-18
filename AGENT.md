# AGENT.md - Instructions for AI Coding Agents

This file contains instructions for AI coding agents (like Claude Code) working with the Anki Learning System.

---

## 🎯 System Overview

This repository contains two complementary Anki-based learning systems:

1. **Pattern Recognition Practice** (`pattern_creation/`) - Generates practice problems from Anki cards
2. **Card Creation** (`card_creation/`) - Creates high-quality flashcards from study material

---

## 📋 Pattern Recognition Practice System

### When to Use

User requests like:
- "Generate a new practice problem set"
- "Create practice problems for [topic]"
- "Give me problems on trigonometry"
- "I want to practice calculus"

### What to Do

1. **Reference the prompt**: Read `pattern_creation/PROMPT.md` for detailed instructions
2. **Access Anki decks**: Use AnkiConnect to read cards from "Maths" and "Maths Revision" decks
3. **Generate 40 problems**:
   - 10 Trigonometry (Pythagorean identity, special angles, finding cos/sin)
   - 10 Probability (addition law, multiplication law, conditional probability)
   - 10 Calculus (limits, derivatives, integrals, accumulation functions)
   - 10 Absolute Value Inequalities (solving patterns, edge cases)
4. **Include revision targets**: Generate extra problems for concepts in "Maths Revision" deck
5. **Create HTML file**: Save to `/Users/to/Documents/math-practice-problems.html`
6. **Start HTTP server**: Run on `http://localhost:8080/math-practice-problems.html`
7. **Provide submission format**: Tell user how to submit answers

### Problem Requirements

- **Multiple choice format** (A, B, C, D options)
- **Test pattern recognition** - Which formula/identity to use, not just calculation
- **Randomized values** - Use templates with realistic random values
- **Plausible distractors** - Wrong answers should be tempting but incorrect
- **Clear formatting** - Clean HTML with problem numbers and sections

### After User Submits Answers

1. **Grade answers**: Compare submitted answers to correct answers
2. **Calculate scores**: Overall score + score per section
3. **Analyze mistakes**:
   - Identify which pattern was missed
   - Explain step-by-step solution
   - Show which formula/identity should have been recognized
4. **Create revision cards**: Add failed concepts to "Maths Revision" deck using card creation standards
5. **Save session report**: Create `pattern_creation/session-XXX.md` with:
   - All problems and correct answers
   - User's submitted answers
   - Score breakdown
   - Detailed mistake analysis
   - Cards created in "Maths Revision"
   - Recommendations for next session
6. **Provide next steps**: Tell user what to focus on next

### Key Files

- `pattern_creation/PROMPT.md` - Complete problem generation instructions
- `pattern_creation/README.md` - Quick reference
- `pattern_creation/session-XXX.md` - Session records

---

## 📝 Card Creation System

### When to Use

User requests like:
- "Create Anki cards for [topic]"
- "Make flashcards from this material"
- "Add cards about [concept]"
- "Convert these notes to Anki cards"

### What to Do

1. **ALWAYS reference the guide**: Read files in `card_creation/` folder BEFORE creating cards:
   - `card_creation/anki-card-creation-guide.md` - Comprehensive guide (PRIMARY REFERENCE)
   - `card_creation/anki-card-prompt.md` - Quick prompt template
   - `card_creation/anki-card-example-usage.md` - Example usage

2. **Follow card quality standards**:
   - **Atomic**: One concept per card
   - **Contextual**: Include "When:", "Why:", or "How:" sections
   - **Application-focused**: Test understanding, not just recall
   - **Efficient**: 8-12 cards per major topic (quality over quantity)
   - **Well-formatted**: Proper HTML, LaTeX, color highlights

3. **Use the correct card patterns**:
   - **Definition cards**: "What is X?" with context
   - **Formula cards**: "What is the formula?" + application card
   - **Application cards**: Real problems requiring the concept
   - **Procedural cards**: "How do you X?" with numbered steps
   - **Contextual cards**: "Which X does Y?" with explanation
   - **Cloze cards**: For related lists or sequential steps

4. **Format correctly**:
   - **HTML**: Use `<b>bold</b>`, `<div>sections</div>`, `<ul><li>lists</li></ul>`
   - **Colors**: Yellow (255,255,0) for key terms, Green (0,170,0) for processes, Red (170,0,0) for warnings
   - **LaTeX**: `\[formula\]` for display math, `\(formula\)` for inline
   - **NO bullet symbols** (•) - use `<ul><li>` or dashes `-`

5. **Output in JSON format**:
```json
{
  "deckName": "Maths",
  "cards": [
    {
      "type": "Basic",
      "front": "What is sin(45°)?",
      "back": "\\(\\frac{\\sqrt{2}}{2}\\) or \\(\\frac{1}{\\sqrt{2}}\\)<div><br></div><b>Why:</b> In a 45-45-90 triangle, opposite and adjacent sides are equal"
    },
    {
      "type": "Cloze",
      "text": "The kernel handles {{c1::process management}}, {{c2::memory management}}, {{c3::system calls}}, and {{c4::device drivers}}"
    }
  ]
}
```

6. **Use AnkiConnect** to add cards to the specified deck

### Card Quality Checklist

Before creating ANY card, verify:

- [ ] Is this essential for problem-solving? (If no, skip it)
- [ ] Does it test ONE specific concept? (Atomic)
- [ ] Does it include when/why/how context? (Contextual)
- [ ] Is the question specific and unambiguous? (Clear)
- [ ] Does it include mnemonic/example/pattern? (Memorable)
- [ ] Is it formatted correctly (HTML/LaTeX)? (Well-formatted)
- [ ] Is it NOT redundant with other cards in the set? (Efficient)

### What NOT to Create

❌ **Avoid these card types**:
- Pure notation explanations ("Why do we use variable t?")
- Geometric interpretations without problem-solving value
- Redundant cards (both "What is X?" + cloze card for same concept)
- Meta-knowledge about the topic's history
- Multiple cards testing the same fact differently
- Pure theory cards that don't enable problem-solving

### Target Decks

- **"Maths"** - Mastered concepts (user's main deck)
- **"Maths Revision"** - Concepts being learned (staging area)
- Create cards in "Maths Revision" when user is learning new material
- Create cards in "Maths" when user has mastered the concept

### Key Files

- `card_creation/anki-card-creation-guide.md` - PRIMARY REFERENCE (read this first)
- `card_creation/anki-card-prompt.md` - Quick template
- `card_creation/anki-card-example-usage.md` - Examples
- `card_creation/add_anki_cards.sh` - AnkiConnect script

---

## 🔄 System Integration

### When Pattern Practice Reveals Weak Areas

If user fails problems during pattern practice:

1. Identify the concept/pattern that was missed
2. Reference `card_creation/anki-card-creation-guide.md`
3. Create revision cards following the guide's standards
4. Add cards to "Maths Revision" deck via AnkiConnect
5. Include in session report which cards were created

### When Creating Cards for New Topics

If user wants to add new topics to their practice:

1. Create cards using card creation system → "Maths Revision" deck
2. User practices in Anki until comfortable
3. Generate pattern practice problems including the new topic
4. User demonstrates mastery → Cards graduate to "Maths" deck

---

## 🛠️ Technical Details

### AnkiConnect Integration

**Check if Anki is running:**
```bash
curl http://localhost:8765 -X POST -d '{"action": "version", "version": 6}'
```

**Get cards from deck:**
```bash
curl http://localhost:8765 -X POST -d '{
  "action": "findNotes",
  "version": 6,
  "params": {"query": "deck:Maths"}
}'
```

**Add card to deck:**
```bash
curl http://localhost:8765 -X POST -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Maths Revision",
      "modelName": "Basic",
      "fields": {
        "Front": "Question",
        "Back": "Answer with <b>formatting</b>"
      },
      "tags": ["pattern-recognition"]
    }
  }
}'
```

### File Paths

- **Practice problems HTML**: `/Users/to/Documents/math-practice-problems.html`
- **Session reports**: `pattern_creation/session-XXX.md`
- **Card creation docs**: `card_creation/*.md`

### HTTP Server

For serving practice problems:
```bash
cd /Users/to/Documents
python3 -m http.server 8080
```

Then open: `http://localhost:8080/math-practice-problems.html`

---

## 📊 Decision Tree for Agents

```
User Request
│
├─ Contains "practice problems" or "generate problems"
│  └─ Use Pattern Recognition Practice System
│     1. Read pattern_creation/PROMPT.md
│     2. Access Anki decks via AnkiConnect
│     3. Generate 40 problems (10 per category)
│     4. Create HTML file
│     5. Start HTTP server
│
├─ Contains "create cards" or "make flashcards"
│  └─ Use Card Creation System
│     1. Read card_creation/anki-card-creation-guide.md (MANDATORY)
│     2. Follow card quality standards
│     3. Use appropriate card patterns
│     4. Format with HTML/LaTeX
│     5. Output JSON
│     6. Add via AnkiConnect
│
└─ User submits answers to practice problems
   └─ Grade and Analyze
      1. Calculate scores
      2. Analyze mistakes
      3. Create revision cards (using card creation guide)
      4. Save session report
      5. Provide recommendations
```

---

## ✅ Agent Checklist

### For Pattern Recognition Practice:

- [ ] Read `pattern_creation/PROMPT.md` before generating problems
- [ ] Generate exactly 40 problems (10 per category)
- [ ] Include problems targeting "Maths Revision" weak spots
- [ ] Test pattern recognition, not just calculation
- [ ] Create HTML file at correct path
- [ ] Start HTTP server
- [ ] Provide clear submission format

### For Card Creation:

- [ ] **MANDATORY**: Read `card_creation/anki-card-creation-guide.md` first
- [ ] Follow all quality standards (atomic, contextual, application-focused)
- [ ] Use correct card patterns (definition, formula, application, etc.)
- [ ] Format with proper HTML/LaTeX/colors
- [ ] Target 8-12 cards per major topic
- [ ] Avoid redundant or theory-only cards
- [ ] Output in correct JSON format
- [ ] Use AnkiConnect to add cards

### For Grading and Analysis:

- [ ] Calculate overall score and per-section scores
- [ ] Identify patterns that were missed
- [ ] Provide step-by-step solutions for mistakes
- [ ] Create revision cards using card creation guide
- [ ] Save session report with all details
- [ ] Provide specific recommendations for next session

---

## 🎯 Quality Standards

### Pattern Practice Problems

**Good Problem:**
```
Q: If sin(θ) = 3/5 and 0 < θ < 90°, find cos(θ)
A) 4/5  ✓ (correct - Pythagorean triple 3-4-5)
B) 3/4  (tempting - wrong ratio)
C) 5/3  (inverted ratio)
D) 4/3  (incorrect triple)

Pattern tested: Pythagorean identity recognition
```

**Bad Problem:**
```
Q: What is sin²θ + cos²θ equal to?
A) 1  ✓
B) 0
C) 2
D) -1

Issue: Tests memorization, not pattern recognition
```

### Flashcard Quality

**Good Card:**
```json
{
  "type": "Basic",
  "front": "What is the formula for the law of cosines?",
  "back": "\\[c^2 = a^2 + b^2 - 2ab\\cos(C)\\]<div><br></div><b>When:</b> Finding third side of triangle when you know two sides and included angle<div><br></div><b>Pattern:</b> Like Pythagorean theorem with correction term \\(-2ab\\cos(C)\\)"
}
```

**Bad Card:**
```json
{
  "type": "Basic",
  "front": "What is the law of cosines?",
  "back": "c² = a² + b² - 2ab·cos(C)"
}

Issues:
- No context (when to use)
- No formatting (no LaTeX, no bold, no colors)
- No mnemonic or pattern
```

---

## 🚨 Common Mistakes to Avoid

### Pattern Practice

❌ **DON'T**: Create problems that just test formula recall
✅ **DO**: Create problems that test which formula to apply

❌ **DON'T**: Make wrong answers obviously incorrect
✅ **DO**: Make distractors plausible (common mistakes)

❌ **DON'T**: Ignore user's "Maths Revision" deck
✅ **DO**: Generate extra problems for revision topics

### Card Creation

❌ **DON'T**: Create cards without reading the guide first
✅ **DO**: ALWAYS reference `card_creation/anki-card-creation-guide.md`

❌ **DON'T**: Create multiple cards testing the same fact
✅ **DO**: Create ONE best card per concept

❌ **DON'T**: Use bullet symbols (•) in formatting
✅ **DO**: Use proper `<ul><li>` or dashes `-`

❌ **DON'T**: Create 20+ cards for a single topic
✅ **DO**: Target 8-12 essential cards per major topic

---

## 📖 Example Agent Interactions

### Example 1: Generate Practice Problems

**User:** "Generate a new practice problem set"

**Agent:**
1. Reads `pattern_creation/PROMPT.md`
2. Accesses "Maths" and "Maths Revision" decks via AnkiConnect
3. Identifies weak areas from "Maths Revision" deck
4. Generates 40 problems:
   - 10 Trigonometry (includes extra on Pythagorean identity if in revision)
   - 10 Probability
   - 10 Calculus
   - 10 Absolute Value Inequalities
5. Creates `/Users/to/Documents/math-practice-problems.html`
6. Starts server: `python3 -m http.server 8080`
7. Tells user to open `http://localhost:8080/math-practice-problems.html`

### Example 2: Create Flashcards

**User:** "Create Anki cards for logarithm rules from this material: [material]"

**Agent:**
1. **MANDATORY**: Reads `card_creation/anki-card-creation-guide.md`
2. Identifies key concepts:
   - Product rule: log(ab) = log(a) + log(b)
   - Quotient rule: log(a/b) = log(a) - log(b)
   - Power rule: log(aⁿ) = n·log(a)
3. Creates cards following patterns:
   - 3 formula cards (one per rule)
   - 3 application cards (practice problems)
   - 2 contextual cards (when to use which rule)
4. Formats with proper HTML/LaTeX
5. Outputs JSON
6. Adds to "Maths Revision" deck via AnkiConnect

### Example 3: Grade and Analyze

**User:** "Section 1: 1.A, 2.B, 3.C, ..." (submits answers)

**Agent:**
1. Compares to correct answers
2. Calculates: Overall 36/40 (90%), Trig 8/10, Prob 10/10, Calc 10/10, Ineq 8/10
3. Analyzes mistakes:
   - Problem 3: Missed Pythagorean identity simplification
   - Problem 7: Didn't recognize sin²(45°) = 1/2
4. **Reads `card_creation/anki-card-creation-guide.md`**
5. Creates revision cards for failed concepts
6. Saves `pattern_creation/session-002.md`
7. Recommends: "Focus on trig squared values and absolute value edge cases"

---

## 🎓 Final Notes

- **ALWAYS** reference the appropriate documentation files before taking action
- **Card creation guide** is MANDATORY reading before creating any cards
- **Pattern practice prompt** contains all problem generation requirements
- **Quality over quantity** - Better to create fewer high-quality cards than many mediocre ones
- **User feedback** - Pay attention to which problems they found confusing
- **Iterative improvement** - Track progress across sessions and adjust difficulty

---

**When in doubt:**
1. Read the relevant documentation file
2. Follow the quality checklists
3. Ask the user for clarification
4. Prioritize problem-solving ability over theoretical knowledge
