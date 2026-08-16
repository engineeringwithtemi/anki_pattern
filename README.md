# Anki Pattern Recognition Practice

A systematic workflow for improving mathematical pattern recognition through practice problems generated from Anki cards.

---

## Quick Start

### Generate New Practice Session:
```
Claude, generate a new practice problem set
```

### Solve Problems:
Open `http://localhost:8080/math-practice-problems.html` in your browser

### Submit Answers:
```
Section 1: 1.A, 2.C, 3.B, 4.A, 5.D, 6.C, 7.B, 8.A, 9.A, 10.B
Section 2: 11.B, 12.A, 13.C, 14.A, 15.B, 16.D, 17.D, 18.A, 19.A, 20.B
Section 3: 21.C, 22.B, 23.C, 24.B, 25.D, 26.B, 27.B, 28.B, 29.A, 30.D
Section 4: 31.C, 32.D, 33.A, 34.A, 35.B, 36.B, 37.A, 38.B, 39.B, 40.A
```

---

## System Overview

**Goal:** Master pattern recognition by identifying which formulas/identities to apply

**Workflow:**
1. Generate problems from Anki cards
2. Solve 40 multiple choice problems (10 per category)
3. Get graded and receive detailed mistake analysis
4. Failed concepts → "Maths Revision" deck
5. Next session includes extra problems on weak spots
6. Pass revision topics → Graduate to "Maths" deck

---

## Categories

1. **Trigonometry** - Pythagorean identity, special angles, finding cos from sin
2. **Probability** - Addition/multiplication laws, conditional probability
3. **Calculus** - Limits, derivatives, integrals, accumulation functions
4. **Absolute Value Inequalities** - Solving patterns and edge cases

---

## Decks

- **"Maths"** - Mastered concepts (305 cards)
- **"Maths Revision"** - Concepts being learned (7 cards)

---

## Files

- **INSTRUCTIONS.md** - Complete system documentation
- **PROMPT.md** - How to generate new problem sets
- **session-XXX.md** - Practice session records with performance analysis
- **README.md** - This file (quick reference)

---

## Current Status

**Latest Session:** session-001
- Score: 36/40 (90%)
- Strengths: Calculus (100%), Probability (100%)
- Weaknesses: Trig squared values, absolute value edge cases

**Next Focus:**
- Harder calculus (derivatives, integrals, accumulation)
- Targeted practice on "Maths Revision" topics

---

## Example Problem

**Q:** If sin(θ) = 3/5 and 0 < θ < 90°, find cos(θ)

**A)** 4/5
**B)** 3/4
**C)** 5/3
**D)** 4/3

**Pattern:** Pythagorean identity (sin²θ + cos²θ = 1)
**Answer:** A (recognize 3-4-5 Pythagorean triple)

---

For full instructions, see **INSTRUCTIONS.md**
