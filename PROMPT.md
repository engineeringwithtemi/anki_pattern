# Prompt for Claude: Generate Anki Pattern Recognition Practice Problems

Use this prompt to have Claude generate new practice problem sets.

---

## Standard Prompt:

```
Generate a new practice problem set based on my Anki cards.

Requirements:
- 40 total problems (10 per category)
- Categories:
  1. Trigonometry (Pythagorean identity, special angles, finding cos from sin)
  2. Probability (addition law, multiplication law, conditional probability, total probability)
  3. Calculus (derivatives, integrals, limits, accumulation functions, optimization)
  4. Absolute Value Inequalities (solving patterns, edge cases)

- Problem format: Multiple choice (A, B, C, D)
- Focus on PATTERN RECOGNITION (which formula/identity to use)
- Include problems targeting concepts in "Maths Revision" deck
- Difficulty: Mix of straightforward and challenging problems
- Create HTML file and start server

When done solving, I'll submit answers for grading and analysis.
```

---

## Customization Options:

### Focus on Specific Weakness:
```
Generate 40 problems with extra focus on [topic/concept].
Include 15 problems on [specific area] and 25 mixed from other categories.
```

### Adjust Difficulty:
```
Generate 40 problems at [difficulty level: easy/medium/hard/mixed].
Make [category] problems significantly harder than last session.
```

### Target Revision Deck:
```
Generate 40 problems, with 20 specifically targeting concepts in my "Maths Revision" deck.
The other 20 should be mixed from my main "Maths" deck.
```

### Change Distribution:
```
Generate problems with this distribution:
- 15 Trigonometry
- 10 Probability
- 15 Calculus
- 0 Absolute Value Inequalities (mastered)
```

### Add New Category:
```
Generate 50 problems:
- 10 Trigonometry
- 10 Probability
- 10 Calculus
- 10 Absolute Value Inequalities
- 10 [New Category: e.g., Logarithms, Vectors, Matrices]
```

---

## What Claude Will Do:

1. **Analyze your Anki decks:**
   - Read cards from "Maths" deck
   - Read cards from "Maths Revision" deck
   - Identify formulas, identities, and concepts

2. **Generate problems:**
   - Create 40 problems using templates with randomized values
   - Test pattern recognition (not just memorization)
   - Include problems targeting revision deck topics
   - Ensure problems require identifying which formula/identity applies

3. **Create deliverables:**
   - HTML file: `/Users/to/Documents/math-practice-problems.html`
   - Start HTTP server: `http://localhost:8080/math-practice-problems.html`
   - Provide instructions for submitting answers

4. **After you submit answers:**
   - Grade all answers
   - Calculate score by section and overall
   - Analyze pattern recognition gaps
   - Explain each mistake in detail
   - Create new cards in "Maths Revision" for failed concepts
   - Save session report to `anki_pattern/session-XXX.md`
   - Provide recommendations for next session

---

## Example Problem Types by Category:

### Trigonometry:

**Pattern Recognition Focus:** Identifying which identity applies

- "Simplify: 1 - cos²(θ)" → Tests Pythagorean identity (sin²θ + cos²θ = 1)
- "If sin(θ) = 3/5, find cos(θ)" → Tests applying Pythagorean identity
- "Simplify: sin²(45°) + cos²(45°)" → Tests identity + special angles
- "What is sin(30°) + sin(60°)?" → Tests special angle values

**Key Patterns:**
- sin²θ + cos²θ = 1 (and rearrangements)
- Special angle values (30°, 45°, 60°, 90°)
- Pythagorean triples (3-4-5, 5-12-13)
- Complementary angle relationships

---

### Probability:

**Pattern Recognition Focus:** Identifying which law/formula applies

- "If P(A) = 0.5, P(B) = 0.3, P(A∩B) = 0.1, find P(A∪B)" → Tests addition law
- "If P(A) = 0.6, P(B) = 0.4, A and B independent, find P(A∩B)" → Tests multiplication law
- "If P(A|B) = 0.8, P(B) = 0.5, find P(A∩B)" → Tests conditional probability
- "Given P(B) = 0.6, P(A|B) = 0.5, P(A|B') = 0.2, find P(A)" → Tests total probability

**Key Patterns:**
- P(A ∪ B) = P(A) + P(B) - P(A ∩ B) [addition law]
- P(A ∩ B) = P(A) × P(B) [independent events]
- P(A ∩ B) = P(A|B) × P(B) [conditional probability]
- P(A) = P(A|B)P(B) + P(A|B')P(B') [total probability]
- Mutually exclusive: P(A ∪ B) = P(A) + P(B)

---

### Calculus:

**Pattern Recognition Focus:** Identifying which rule/technique applies

**Limits:**
- "Evaluate: lim(x→3) 5" → Tests constant rule
- "If lim(x→a) f(x) = 4 and lim(x→a) g(x) = 7, find lim(x→a) [f(x) + g(x)]" → Tests sum rule
- "Evaluate: lim(h→0) [(e^h - 1)/h]" → Tests special limit recognition

**Derivatives:**
- "Find d/dx[x⁵]" → Tests power rule
- "Find d/dx[x² · sin(x)]" → Tests product rule
- "Find d/dx[x²/cos(x)]" → Tests quotient rule
- "Find d/dx[sin(x³)]" → Tests chain rule
- "Find d/dx[e^(2x)]" → Tests chain rule + exponential

**Integration:**
- "Evaluate: ∫ 3x² dx" → Tests basic integration
- "Evaluate: ∫[0 to 2] (x² + 3) dx" → Tests definite integral
- "If F'(x) = 2x + 1, find F(x)" → Tests antiderivative concept

**Accumulation Functions:**
- "If F(x) = ∫[0 to x] t² dt, find F'(x)" → Tests FTC Part 1
- "Evaluate: d/dx[∫[0 to x] sin(t) dt]" → Tests accumulation function derivative

**Key Patterns:**
- Limit rules (constant, sum, difference, product, quotient)
- Derivative rules (power, product, quotient, chain)
- Integration techniques (power rule, substitution)
- Fundamental Theorem of Calculus

---

### Absolute Value Inequalities:

**Pattern Recognition Focus:** Identifying which solving pattern applies

- "Solve: |x| < 5" → Tests basic "less than" pattern (becomes -5 < x < 5)
- "Solve: |x| > 3" → Tests basic "greater than" pattern (becomes x < -3 or x > 3)
- "Solve: |x - 2| < 4" → Tests shifted "less than" pattern
- "Solve: |2x + 4| ≥ 6" → Tests coefficient handling + "greater than" pattern
- "Solve: |x| ≤ 0" → Tests edge case (only x = 0)
- "Solve: |x + 1| > 0" → Tests edge case (x ≠ -1)

**Key Patterns:**
- |x| < a → -a < x < a (compound inequality)
- |x| > a → x < -a or x > a (disjunction)
- |x - h| < a → h - a < x < h + a (shift)
- |ax + b| → Factor out |a|, solve, then divide
- Edge cases: |x| ≤ 0 (x=0), |x| > 0 (x≠0), |x| < 0 (no solution)

---

## Problem Generation Strategy:

### Hybrid Approach (Template + Randomization):

1. **Create templates** for each pattern type
2. **Randomize values** within realistic ranges
3. **Ensure variety** - no duplicate problem types

**Example Template:**

```javascript
// Template: Finding cos from sin using Pythagorean identity
{
  pattern: "pythagorean_triple",
  template: "If sin(θ) = {a}/{c} and 0 < θ < 90°, find cos(θ)",
  triples: [[3,4,5], [5,12,13], [8,15,17], [7,24,25]],
  generateProblem: () => {
    const [a, b, c] = randomChoice(triples);
    return {
      question: `If sin(θ) = ${a}/${c} and 0 < θ < 90°, find cos(θ)`,
      correctAnswer: `${b}/${c}`,
      wrongAnswers: [`${a}/${b}`, `${c}/${b}`, `${a}/${c}`]
    };
  }
}
```

---

## Grading Rubric:

### Scoring:
- Each correct answer: 1 point
- Total: X/40 (percentage)
- By section: X/10 per category

### Analysis Focus:

**For each mistake:**
1. Show the problem
2. Show user's answer vs correct answer
3. **Explain the pattern that was missed**
4. Provide step-by-step solution
5. Identify which formula/identity should have been recognized

**For skipped problems:**
1. Show the problem and correct answer
2. Explain the concept being tested
3. Provide detailed step-by-step solution
4. Mark as high-priority for revision cards

### Recommendations:

After grading, provide:
- Section-by-section strengths/weaknesses
- Specific patterns that need practice
- Concepts to add to "Maths Revision" deck
- Focus areas for next session

---

## Session Documentation:

Save each session as: `anki_pattern/session-XXX.md`

**Template:**

```markdown
# Practice Session XXX

Date: YYYY-MM-DD
Topics: [List categories]
Total Questions: 40

## Problems
[All 40 problems with correct answers]

## Performance Summary
Your Answers: [submitted answers]
Score Breakdown: [by section]
Overall: X/40 (Y%)

## Mistakes Analysis
[Detailed breakdown of each mistake]

## Questions Not Answered
[Explanation of skipped problems]

## Strengths
[What you did well]

## Weaknesses / Areas to Improve
[What needs work]

## Cards Created in "Maths Revision" Deck
[List of new cards with note IDs]

## Next Session Focus
[Recommendations for next practice]
```

---

## Revision Card Creation:

For each failed concept, create a card in "Maths Revision" with:

**Front:** Clear question about the concept

**Back:**
- **Bold answer**
- **Why:** Explanation of the concept
- **How:** Step-by-step method
- **Example:** Worked example with numbers
- **Mnemonic/Pattern:** Memory aid
- **When to use:** Application context

**Tags:**
- Pattern type (e.g., "pythagorean-identity")
- Category (e.g., "trigonometry")
- "pattern-recognition"

---

## Next Session Integration:

When generating the next problem set:

1. **Check "Maths Revision" deck** for active concepts
2. **Generate extra problems** (5-10) targeting those concepts
3. **Mix with regular problems** from main deck
4. **Track mastery:** If user gets revision problems correct, mark for graduation

**Graduation Criteria:**
- Get 3+ problems on the same concept correct in a row
- Card moves to "Maths" deck (if not duplicate)
- Card removed from "Maths Revision"

---

## Quality Checklist:

Before delivering problem set, verify:

- [ ] Exactly 40 problems (or specified count)
- [ ] Correct distribution across categories
- [ ] Problems test pattern recognition (not just recall)
- [ ] Multiple choice answers are plausible
- [ ] Only one correct answer per problem
- [ ] HTML file created and formatted properly
- [ ] HTTP server started successfully
- [ ] Extra problems for "Maths Revision" topics included

---

**Ready to start? Just say:**
```
Generate a new practice problem set
```
