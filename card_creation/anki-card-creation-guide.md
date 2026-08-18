# Anki Card Creation Guide

This guide defines the style, structure, and best practices for creating high-quality Anki flashcards optimized for long-term retention and deep understanding.

---

## Core Principles

### 1. **Atomic Cards** (One Concept Per Card)
- Each card tests **ONE** specific piece of knowledge
- If a question requires recalling multiple unrelated facts, split it into separate cards
- Exception: Related concepts that form a single meaningful unit (e.g., "What is the ratio of sides in a 30-60-90 triangle?")

### 2. **Context Over Memorization**
- Don't just test definitions—test **understanding** and **application**
- Include "When:", "Why:", or "How:" sections to provide context
- Add mnemonics, patterns, or examples to aid recall

### 3. **Test Application, Not Just Recall**
- Create practice cards that require using formulas/concepts
- Include real-world scenarios or worked examples
- Ask "Which formula would you use?" rather than just "What is the formula?"

---

## Card Structure Patterns

### Pattern 1: **Definition Cards**
**Use when:** Defining terms, concepts, or components

**Format:**
```
Front: What is [term]?

Back:
[Concise definition]

[Optional: Key characteristics as bullet points]
[Optional: Mnemonic or example]
```

**Example:**
```
Front: What is the purpose of the /proc directory in Linux?

Back:
Virtual filesystem providing system stats and process information

Contains: running process info, kernel parameters
Note: Files here don't actually exist on disk
```

**Formatting:**
- Use **bold** (`<b>`) for the main answer
- Use colored highlights (`<span style="color: rgb(255, 255, 0);">`) for key terms
- Colors: Yellow (255, 255, 0), Green (0, 170, 0), Red (170, 0, 0), Blue (0, 0, 255)

---

### Pattern 2: **Formula Cards**
**Use when:** Testing mathematical formulas, equations, or algorithmic patterns

**Format:**
```
Front: What is the formula for [concept]?

Back:
[Formula in LaTeX]

When: [Context for when to use this formula]
[Optional: Variable definitions]
```

**Example:**
```
Front: What is the formula for integrating an algebraic reciprocal function?

Back:
\[\int \frac{1}{ax+b}\,dx = \frac{1}{a}\ln|ax+b| + C\]

When: integrating 1/(ax+b); linear denominator, constant numerator
```

**LaTeX Guidelines:**
- Use `\[...\]` for display math (centered)
- Use `\(...\)` for inline math
- Common symbols: `\frac{}{}`, `\sqrt{}`, `\sum`, `\int`, `\theta`, `\pi`

---

### Pattern 3: **Application/Practice Cards**
**Use when:** Testing whether the student can USE a formula or concept

**Format:**
```
Front: [Real problem or scenario requiring application]

Back:
[Answer in bold]

[Formula/method used]
[Step-by-step solution or explanation]
```

**Example:**
```
Front: You invest $1000 at 5% simple interest for 3 years. How much will you have?

Back:
$1150

FV = PV(1 + nr)
FV = 1000(1 + 3 × 0.05)
FV = 1000(1.15) = 1150
```

---

### Pattern 4: **Procedural/How-To Cards**
**Use when:** Teaching multi-step processes or procedures

**Format:**
```
Front: How do you [perform action]?

Back:
1. [Step 1]
2. [Step 2]
...

[Optional: When/Why section]
[Optional: Common pitfalls]
```

**Example:**
```
Front: How do you solve a definite integral problem involving like ∫₀¹ 6x²/(3x³+2) dx?

Back:
When: numerator is a constant multiple of the denominator's derivative.

1. Let u = denominator. Find du/dx.
2. Rearrange so the entire numerator·dx becomes k·du.
3. Convert limits: substitute old x values into u. This gives new limit values
4. Integrate: k∫ₐᵇ du/u = k[ln|u|]ₐᵇ
5. Subtract and combine logs: k·ln(b/a)
```

---

### Pattern 5: **Contextual Question Cards**
**Use when:** Testing understanding of when/why to use something

**Format:**
```
Front: Which [category] [does/measures/handles] <highlighted context>?

Back:
[Answer in bold]

[Explanation of what it does]
[Optional: Range, examples, or when it matters]
```

**Example:**
```
Front: Which Greek measures option price sensitivity to <highlighted>time decay</highlighted>?

Back:
Theta (Θ)

Measures how much option value decreases per day

Note: Usually negative for long options (time works against you)
```

---

### Pattern 6: **Comparison/Distinction Cards**
**Use when:** Distinguishing between similar concepts

**Format:**
```
Front: What is the difference between [A] and [B]?
OR
Front: When do you use [A] vs [B]?

Back:
A: [Characteristic]
B: [Characteristic]

When: [Context for choosing between them]
```

---

## When to Use Cloze Deletion Cards

Use **Cloze deletion** for:
1. **Lists where order matters** (e.g., steps in a process)
2. **Related items in a category** (e.g., kernel responsibilities)
3. **Filling in blanks in a sentence or formula**

**Format:**
```
Text: The kernel handles four main responsibilities: {{c1::process management}}, {{c2::memory management}}, {{c3::system calls}}, and {{c4::device drivers}}
```

**DO NOT use cloze for:**
- Unrelated facts just because they're in the same topic
- Lists where items can be learned independently

---

## Card Quality Checklist

Before creating a card, verify:

### ✅ **Specificity**
- [ ] Question is **specific** and **unambiguous**
- [ ] No "some", "various", or vague language
- [ ] Clear what is being asked

**Bad:** "What are some sub directories of root?"
**Good:** "What is the purpose of the /etc directory in Linux?"

### ✅ **Atomicity**
- [ ] Card tests **one** concept or fact
- [ ] If you removed half the answer, would it still be useful? If yes, split it.

**Bad:** "How do you make an OR and XOR gate?"
**Good:** Two separate cards for OR and XOR

### ✅ **Context**
- [ ] Answer includes **why**, **when**, or **how** (not just **what**)
- [ ] Provides enough context to understand the concept
- [ ] Includes examples or mnemonics when helpful

### ✅ **Clarity**
- [ ] Question can be understood without seeing the answer
- [ ] No ambiguous pronouns or references
- [ ] Answer is concise but complete

### ✅ **Memorability**
- [ ] Includes memory aids (mnemonics, patterns, colors, examples)
- [ ] Visual elements (images) where helpful
- [ ] Distinctive formatting for key terms

---

## Formatting Standards

### HTML Structure
```html
<b>Bold Text</b>
<div>New line/section</div>
<div><br></div>  <!-- Extra spacing -->
<span style="color: rgb(255, 255, 0);">Highlighted term</span>
```

### Color Usage
- **Yellow (255, 255, 0)**: Key terms, important concepts
- **Green (0, 170, 0)**: Processes, positive actions, correct answers
- **Red (170, 0, 0)**: Warnings, errors, terminated states
- **Blue (0, 0, 255)**: States, conditions, intermediate steps

### Typography Conventions
- Use **bold** for:
  - The main answer
  - Section headers (When:, Why:, Example:, Note:)
- Use **color highlights** for:
  - Critical terms in questions
  - Key concepts in answers
- Use **italics** sparingly (only for emphasis or technical terms)

### Mathematical Notation
- **Display math (centered):** `\[formula\]`
- **Inline math:** `\(formula\)`
- **Fractions:** `\frac{numerator}{denominator}`
- **Subscripts/Superscripts:** `x^2`, `a_n`

---

## Decision Tree: Choosing Card Type

```
Is it a list of items?
├─ Yes: Are they related concepts forming one idea?
│  ├─ Yes: Create ONE cloze deletion card with multiple deletions
│  └─ No: Create SEPARATE cards for each item
│
└─ No: Is it a formula/equation?
   ├─ Yes: Create TWO cards:
   │  ├─ 1. Formula recall card (what is the formula?)
   │  └─ 2. Application card (solve this problem)
   │
   └─ No: Is it a multi-step process?
      ├─ Yes: Create procedural card with numbered steps
      └─ No: Create definition or contextual question card
```

---

## Examples: Before & After

### Example 1: Multi-Concept Card

**❌ BEFORE:**
```
Front: What is sin and cos 45 deg?
Back: √2/2
```
**Issues:** Tests two concepts, no context, ambiguous

**✅ AFTER:**
```
Card 1:
Front: What is sin(45°)?
Back: \(\frac{\sqrt{2}}{2}\) or \(\frac{1}{\sqrt{2}}\)

Why: In a 45-45-90 triangle, opposite and adjacent sides are equal

Card 2:
Front: What is cos(45°)?
Back: \(\frac{\sqrt{2}}{2}\) or \(\frac{1}{\sqrt{2}}\)

Why: In a 45-45-90 triangle, adjacent and hypotenuse ratio equals this value
```

### Example 2: List Card

**❌ BEFORE:**
```
Front: What are the Greeks of options?
Back: Delta, Gamma, Theta, Vega, Rho
```
**Issues:** Just memorization, no understanding, no context

**✅ AFTER:**
```
Card 1:
Front: Which Greek measures option price sensitivity to <highlighted>underlying asset price</highlighted> changes?
Back: Delta (Δ)

Measures how much the option price changes for a $1 move in the underlying
Range: 0 to 1 for calls, 0 to -1 for puts

Card 2:
Front: Which Greek measures option price sensitivity to <highlighted>time decay</highlighted>?
Back: Theta (Θ)

Measures how much option value decreases per day
Note: Usually negative for long options (time works against you)

[... 3 more cards for Gamma, Vega, Rho with context]
```

### Example 3: Vague Question

**❌ BEFORE:**
```
Front: Reflections across line y = x is what?
Back: (x, y) => (y, x)
```
**Issues:** Awkward wording, no mnemonic, no example

**✅ AFTER:**
```
Front: What transformation does reflection across the line y = x produce?
Back: (x, y) → (y, x)

Mnemonic: You <highlighted>swap</highlighted> x and y coordinates
Example: Point (3, 5) becomes (5, 3)
```

### Example 4: Formula Without Context

**❌ BEFORE:**
```
Front: Formula for combination?
Back: ₙCᵣ = n!/(n - r)!r!
```
**Issues:** No context for when to use, no application

**✅ AFTER:**
```
Card 1 (Formula):
Front: What is the formula for combination?
Back: \[_nC_r = \frac{n!}{(n - r)!r!}\]

When: Selecting r items from n items where order does NOT matter

Card 2 (Application):
Front: Calculate: How many ways can you choose 3 items from 5 items (order does not matter)?
Back: 10 ways

Use Combination formula: nCr = n!/(n-r)!r!
5C3 = 5!/(2! x 3!) = 10

Why: Order does not matter (unlike permutation)
```

---

## Material Processing Guidelines

When given study material to convert into cards:

### Step 1: **Identify Key Concepts**
- Definitions (What is X?)
- Formulas/Equations
- Processes/Procedures (How to do X?)
- Relationships (How does X relate to Y?)
- Applications (When do you use X?)

### Step 2: **Break Down Complex Information**
- Split multi-part definitions into atomic cards
- Create both recall AND application cards for formulas
- Add context cards for "when" and "why"

### Step 3: **Add Value**
For each concept, add:
- **Mnemonics** (memory aids)
- **Examples** (concrete instances)
- **Context** (when/why it matters)
- **Patterns** (relationships to other concepts)
- **Visuals** (if helpful)

### Step 4: **Format Consistently**
- Use the formatting standards above
- Apply color highlights to key terms
- Structure with HTML divs and bold headers
- Use LaTeX for all mathematical notation

### Step 5: **Quality Check**
- Run through the Card Quality Checklist
- Ensure each card is atomic, specific, and contextual
- Verify questions are unambiguous
- Check that answers include "why" or "when" where relevant

---

## Common Mistakes to Avoid

### ❌ Don't Do This:

1. **Testing multiple unrelated facts in one card**
   - Bad: "What do the kernel, shell, and filesystem do?"
   - Good: Three separate cards

2. **Vague or ambiguous questions**
   - Bad: "What are some directories?"
   - Good: "What is the purpose of the /etc directory?"

3. **Answers without context**
   - Bad: "Q: What is Delta? A: Measures price sensitivity"
   - Good: Add range, when it matters, examples

4. **Missing "when" or "why"**
   - Bad: Just stating a formula
   - Good: Formula + when to use it

5. **No memory aids for difficult concepts**
   - Bad: Raw formula with no explanation
   - Good: Formula + pattern/mnemonic + example

6. **Testing recognition instead of recall**
   - Bad: "True or false: Delta measures time decay"
   - Good: "Which Greek measures time decay?"

---

## Card Type Summary Table

| Content Type | Card Pattern | Example Front | Include in Back |
|--------------|-------------|---------------|-----------------|
| Definition | "What is X?" | "What is a thread?" | Definition + characteristics + example |
| Formula | "What is the formula for X?" | "What is the law of cosine?" | Formula + when to use + variable definitions |
| Application | Real scenario | "Triangle has a=5, b=7, C=60°. Find c?" | Answer + formula + solution steps |
| Procedure | "How do you X?" | "How do you make an OR gate?" | Numbered steps + when/why |
| Distinction | "Which X does Y?" | "Which Greek measures time decay?" | Answer + explanation + context |
| List (related) | Cloze deletion | "Kernel handles {{c1::process mgmt}}..." | All items with context |

---

## Output Format Template

When creating cards from material, output in this JSON format:

```json
{
  "deckName": "Computer Science",
  "cards": [
    {
      "type": "Basic",
      "front": "What is a thread?",
      "back": "<ul><li>A separate flow of execution</li><li>Runs within a <span style=\"color: rgb(255, 255, 0);\">process</span></li><li>Shares <span style=\"color: rgb(255, 255, 0);\">memory</span> with other threads</li></ul>"
    },
    {
      "type": "Cloze",
      "text": "The kernel handles {{c1::process management}}, {{c2::memory management}}, {{c3::system calls}}, and {{c4::device drivers}}"
    }
  ]
}
```

---

## Final Quality Standards

Every card must meet these standards:

1. **Atomic**: Tests one concept
2. **Specific**: Clear, unambiguous question
3. **Contextual**: Includes when/why/how
4. **Memorable**: Uses mnemonics, colors, examples
5. **Applicable**: Tests understanding, not just memorization
6. **Well-formatted**: Follows HTML/LaTeX conventions
7. **Complete**: Answer is self-contained and comprehensive

---

## Usage Instructions

To use this guide:

1. **Provide this entire guide** to the AI agent
2. **Provide the study material** (textbook chapter, notes, etc.)
3. **Specify the deck name** and subject area
4. **Request cards in JSON format** for easy import

Example prompt:
```
Using the Anki Card Creation Guide, create flashcards from the following material on [topic].
Output cards in JSON format for the deck "[Deck Name]".

Material:
[paste content here]
```

The agent should produce high-quality, contextual cards optimized for long-term retention and deep understanding.
