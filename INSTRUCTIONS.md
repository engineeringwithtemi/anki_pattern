# Anki Learning System - Instructions

This repository contains two complementary systems for Anki-based learning:

1. **Pattern Recognition Practice** - Generate and solve practice problems from your Anki cards
2. **Card Creation** - Create high-quality flashcards from study material using AnkiConnect

---

## 📚 System 1: Pattern Recognition Practice

### 🎯 Goal

Improve pattern recognition across multiple math topics by:
1. Generating practice problems from Anki cards
2. Solving problems and identifying which formulas/identities to apply
3. Analyzing mistakes and creating focused revision cards
4. Iteratively practicing weak areas until mastery

### 📋 Overview

### Decks:

1. **"Maths" deck** - Your main collection of mastered concepts
2. **"Maths Revision" deck** - Staging area for concepts you haven't mastered yet

### Workflow:

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Generate Practice Problems                               │
│    - Based on Anki cards + revision topics                  │
│    - 40 problems across 4 categories                        │
│    - Multiple choice format                                 │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. Solve Problems                                           │
│    - Answer all questions                                   │
│    - Note which ones are confusing                          │
│    - Submit answers to Claude                               │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. Grade & Analyze                                          │
│    - Claude grades answers                                  │
│    - Identifies pattern recognition gaps                    │
│    - Explains each mistake                                  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. Create Revision Cards                                    │
│    - Failed concepts → "Maths Revision" deck                │
│    - Detailed explanations with examples                    │
│    - Tagged for tracking                                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. Next Practice Session                                    │
│    - Includes problems on revision topics                   │
│    - If you pass → Move card to "Maths" deck                │
│    - If you pass → Remove from "Maths Revision"             │
│    - Repeat until mastery                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📝 How to Use This Repository

### Starting a New Practice Session:

1. **Tell Claude:**
   ```
   Generate a new practice problem set
   ```

2. **Claude will:**
   - Analyze your Anki cards (Maths deck + Maths Revision deck)
   - Generate 40 problems:
     - 10 Trigonometry
     - 10 Probability
     - 10 Calculus (derivatives, integrals, limits, accumulation functions)
     - 10 Absolute Value Inequalities
   - Include extra problems targeting your "Maths Revision" weak spots
   - Create HTML file at: `/Users/to/Documents/math-practice-problems.html`
   - Start HTTP server on `http://localhost:8080/math-practice-problems.html`

3. **You solve the problems** and submit answers in format:
   ```
   Section 1 (Trig): 1.A, 2.C, 3.B, 4.A, 5.D, 6.C, 7.B, 8.A, 9.A, 10.B
   Section 2 (Prob): 11.B, 12.A, ...
   Section 3 (Calc): 21.C, 22.B, ...
   Section 4 (Ineq): 31.A, 32.D, ...
   ```

4. **Claude will:**
   - Grade your answers
   - Show score breakdown by section
   - Analyze pattern recognition gaps
   - Explain each mistake in detail
   - Create cards in "Maths Revision" for failed concepts
   - Save session report to `anki_pattern/session-XXX.md`

---

## 🎓 Problem Categories

### 1. Trigonometry
- Pythagorean identity applications (sin²θ + cos²θ = 1)
- Special angle values (30°, 45°, 60°, 90°)
- Finding cos from sin (or vice versa)
- Simplifying trig expressions
- Identifying which identity to use

**Example Problems:**
- "Simplify: 1 - cos²(θ)" → Tests Pythagorean identity recognition
- "If sin(θ) = 3/5, find cos(θ)" → Tests ability to apply identity

### 2. Probability
- Addition law: P(A ∪ B) = P(A) + P(B) - P(A ∩ B)
- Multiplication law: P(A ∩ B) = P(A) × P(B) [independent events]
- Conditional probability: P(A|B) = P(A ∩ B) / P(B)
- Total probability: P(A) = P(A|B)P(B) + P(A|B')P(B')
- Experimental vs theoretical probability
- With/without replacement scenarios

**Example Problems:**
- "If P(A) = 0.5, P(B) = 0.3, P(A∩B) = 0.1, find P(A∪B)" → Tests addition law
- "Draw 2 balls without replacement, find P(red then blue)" → Tests conditional probability

### 3. Calculus
- **Limits:**
  - Constant rule, sum rule, difference rule, product rule
  - Special limits (lim(h→0) (e^h-1)/h = 1)
  - Limits at infinity

- **Derivatives:**
  - Power rule, product rule, quotient rule, chain rule
  - Derivatives of trig, exponential, log functions

- **Integration:**
  - Indefinite integrals
  - Definite integrals
  - Fundamental Theorem of Calculus

- **Accumulation Functions:**
  - F(x) = ∫[a to x] f(t) dt
  - Finding F'(x) = f(x)

**Example Problems:**
- "Find d/dx[x³ sin(x)]" → Tests product rule
- "Evaluate ∫[0 to 2] (3x² + 2x) dx" → Tests definite integral
- "If F(x) = ∫[0 to x] t² dt, find F'(x)" → Tests accumulation function concept

### 4. Absolute Value Inequalities
- |x| < a → -a < x < a
- |x| > a → x < -a or x > a
- |x - h| < a → h - a < x < h + a
- Edge cases: |x| ≤ 0, |x| > 0, |x| = 0

**Example Problems:**
- "Solve: |x - 3| < 5" → Tests basic pattern
- "Solve: |x| ≤ 0" → Tests edge case recognition

---

## 📊 Session Tracking

Each practice session is saved as `session-XXX.md` with:

- Date and topics covered
- All 40 problems with correct answers
- Your submitted answers
- Score breakdown by section
- Detailed mistake analysis
- Concepts added to "Maths Revision" deck
- Focus areas for next session

---

## 🔄 Revision Card Lifecycle

### When a card is created in "Maths Revision":

1. **Card contains:**
   - The concept you struggled with
   - Detailed explanation with "Why" and "How"
   - Worked examples
   - Mnemonics/patterns to remember
   - Tags for tracking

2. **Next practice session:**
   - Extra problems generated for this concept
   - You must demonstrate mastery (get problems correct)

3. **When you master it:**
   - Card moves to "Maths" deck (if similar card doesn't exist)
   - Card removed from "Maths Revision"
   - No longer targeted in practice sessions

---

## 💡 Tips for Maximum Effectiveness

### During Problem Solving:

1. **Focus on pattern recognition**, not just calculation
   - Ask yourself: "Which formula/identity applies here?"
   - Don't just solve - identify the pattern first

2. **Note confusing problems**
   - Even if you get it right, note any uncertainty
   - Tell Claude which ones confused you for extra explanation

3. **Don't skip problems**
   - Skipped problems indicate knowledge gaps
   - These become revision cards

### After Grading:

1. **Understand WHY you made mistakes**
   - Don't just memorize the right answer
   - Understand the pattern you missed

2. **Review revision cards immediately**
   - Open Anki and review new cards
   - Make sure you understand before next session

3. **Track your progress**
   - Note which categories improve over time
   - Celebrate when cards leave "Maths Revision"!

---

## 🚀 Quick Start Commands

### Generate New Practice Session:
```
Claude, generate a new practice problem set
```

### Submit Answers:
```
Section 1: 1.A, 2.C, 3.B, 4.A, 5.D, 6.C, 7.B, 8.A, 9.A, 10.B
Section 2: 11.B, 12.A, 13.C, 14.A, 15.B, 16.D, 17.D, 18.A, 19.A, 20.B
Section 3: 21.C, 22.B, 23.C, 24.B, 25.D, 26.B, 27.B, 28.B, 29.A, 30.D
Section 4: 31.C, 32.D, 33.A, 34.A, 35.B, 36.B, 37.A, 38.B, 39.B, 40.A
```

### View Revision Cards:
```
Claude, show me what's in my "Maths Revision" deck
```

### Generate Problems for Specific Topic:
```
Claude, generate 20 problems focusing on [topic]
```

---

## 📈 Success Metrics

Track these over time:

- **Overall accuracy** (target: 90%+ consistently)
- **Section-specific accuracy** (identify weak categories)
- **Revision deck size** (should decrease as you master concepts)
- **Pattern recognition speed** (how quickly you identify which formula to use)
- **Confidence** (fewer skipped problems over time)

---

## 🎯 Current Status

**Decks:**
- Maths: 305 cards (mastered concepts)
- Maths Revision: 7 cards (concepts being learned)

**Latest Session:** session-001.md
- Score: 36/40 (90%)
- Weaknesses: Trig squared values, Pythagorean identity simplification, absolute value edge cases

**Next Session Focus:**
- Harder calculus (derivatives, integrals, accumulation functions)
- Targeted practice on revision deck topics
- Mastery verification for current weak spots

---

## 📁 File Structure

```
anki_pattern/
├── INSTRUCTIONS.md          # This file
├── PROMPT.md               # Prompt for Claude to generate problems
├── session-001.md          # First practice session
├── session-002.md          # Second practice session
├── ...                     # Future sessions
└── README.md              # Quick reference guide
```

---

## 🔧 Customization

### To adjust difficulty:
Tell Claude: "Make [category] problems harder/easier"

### To focus on specific topic:
Tell Claude: "Generate extra problems on [topic]"

### To change problem distribution:
Tell Claude: "Give me 15 trig, 15 calculus, 10 probability problems"

### To add new categories:
Tell Claude: "Add [category] problems to future sessions"

---

## 📞 Support

If you encounter issues or want to modify the system:
1. Describe the problem/desired change to Claude
2. Claude will update the workflow and instructions
3. Changes are tracked in git commits

---

## 📝 System 2: Card Creation

This system enables you to create high-quality Anki flashcards from study material using AnkiConnect.

### 🎯 Goal

Create efficient, well-structured flashcards optimized for:
- Long-term retention
- Deep understanding
- Problem-solving ability
- Pattern recognition

### 📋 Overview

The card creation system follows strict quality standards to ensure flashcards are:
- **Atomic** (one concept per card)
- **Contextual** (includes "when/why/how" context)
- **Application-focused** (tests understanding, not just memorization)
- **Well-formatted** (proper HTML/LaTeX, color highlights, mnemonics)

### 📁 Card Creation Files

All card creation documentation is in the `card_creation/` folder:

- **anki-card-creation-guide.md** - Comprehensive guide on card structure, patterns, and best practices
- **anki-card-prompt.md** - Quick copy-paste prompt for AI agents to create cards
- **anki-card-example-usage.md** - Examples of card creation in practice
- **add_anki_cards.sh** - Script for adding cards via AnkiConnect

### 🚀 How to Create Cards

1. **Provide study material** (textbook chapter, notes, lecture content)
2. **Reference the card creation guide** at `card_creation/anki-card-creation-guide.md`
3. **Follow the formatting standards** (HTML, LaTeX, color highlights)
4. **Output cards in JSON format** compatible with AnkiConnect

**Example command:**
```
Using the card creation guide in ./card_creation, create flashcards from [topic/material].
Deck: [Deck Name]
```

### ✅ Card Quality Standards

Every card must:
- Test ONE specific concept (atomic)
- Include context (when/why/how to use)
- Use proper formatting (bold, colors, LaTeX)
- Include mnemonics or examples
- Prioritize problem-solving over pure theory
- Be essential for mastery (8-12 cards per major topic)

### 🔄 Integration with Pattern Practice

Cards created using this system can be added to your "Maths" or "Maths Revision" decks, where they'll be used to generate pattern recognition practice problems.

**Workflow:**
1. Study new material
2. Create flashcards using card creation system → Add to "Maths Revision" deck
3. Generate practice problems → Test pattern recognition
4. Master concepts → Cards graduate to "Maths" deck

---

## 📁 Complete File Structure

```
anki_pattern/
├── INSTRUCTIONS.md              # This file - Complete system documentation
├── AGENT.md                     # Instructions for AI coding agents
│
├── pattern_creation/            # Pattern Recognition Practice System
│   ├── PROMPT.md               # How to generate practice problem sets
│   ├── README.md               # Quick reference
│   └── session-XXX.md          # Practice session records
│
└── card_creation/               # Card Creation System
    ├── anki-card-creation-guide.md   # Comprehensive card creation guide
    ├── anki-card-prompt.md           # Quick prompt for AI agents
    ├── anki-card-example-usage.md    # Usage examples
    └── add_anki_cards.sh             # AnkiConnect integration script
```

---

## 🔧 System Integration

### Creating Cards for Pattern Practice

When you want to add new topics to your pattern recognition practice:

1. **Create cards** using the card creation system
2. **Add to "Maths Revision" deck** via AnkiConnect
3. **Generate practice problems** that include the new topics
4. **Practice and master** the patterns
5. **Graduate cards** to "Maths" deck once mastered

### Example Workflow

```
Step 1: Study logarithms
Step 2: Create 10 flashcards on logarithm rules → Add to "Maths Revision"
Step 3: Generate practice problems including logarithm problems
Step 4: Solve problems, get 9/10 correct on logarithms
Step 5: Logarithm cards graduate to "Maths" deck
Step 6: Continue practicing other weak areas
```

---

**Good luck with your Anki learning system! 🚀** 