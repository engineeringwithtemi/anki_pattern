# Generate and grade a practice session

> Build a practice set for [time available] on [goal]. Use [authorized sources] and [recent mistakes or uncertainties]. Give me the problems first, then grade my answers and explain the next useful practice step. Keep Anki unchanged.

## Before showing questions

Read the [standard](../CARD_STANDARD.md). Use supplied material or authorized read-only collection access. State what you could inspect. Use Maths as a source of topics and use recent reasoning to identify gaps. Adjust length to allow time for feedback. Respect a requested count or format.

Choose questions that require spotting which relationship applies. Vary one feature at a time to expose a misconception, then try a different setting. Mix free response and choice where useful. Solve each generated version, verify units and conditions, and remove equivalent distractors. Keep a numbered key separate until submission.

## Worked patterns for the author

- **Quadrant and sign.** Given `\(\sin\theta=3/5\)` and `\(0^\circ<\theta<90^\circ\)`, find `\(\cos\theta\)`. Choices A `4/5`, B `−4/5`, C `3/5`, D `3/4`. Answer A. The Pythagorean identity gives `\(\cos^2\theta=16/25\)`. The quadrant selects the positive root. For a variation use the 5–12–13 triple or specify quadrant II.
- **Union or intersection.** Given `P(A)=0.5`, `P(B)=0.3` and `P(A∩B)=0.1`, find `P(A∪B)`. Answer **0.7** by subtracting the overlap once. Multiplying the marginals for an intersection requires independence.
- **Conditioning.** Draw uniformly without replacement from four red and three blue balls. The probability of red then blue is `(4/7)(3/6)=2/7`. After red, only six balls remain. With replacement and independent draws the second factor would be `3/7`.
- **Product or chain.** For radians, `\((x^2\sin x)'=2x\sin x+x^2\cos x\)`. Compare `\((\sin(x^2))'=2x\cos(x^2)\)`. Ask what changed in the expression's structure.
- **Absolute value.** Over the reals, `|2x+4| ≥ 6` gives `x ≤ −5` or `x ≥ 1`. For `|x+1| > 0`, exclude just `x = −1`. Contrast `|x| ≤ 0`, which allows only zero.

## Delivery and feedback

Give numbered questions in chat or use the [private HTML preview](README.md) when requested. Escape literal inequalities in HTML. Ask for numbered answers, reasoning, guesses and skips.

Grade equivalent answers fairly. Show correct/attempted and correct/total with skips explicit, by topic when useful. For an ambiguous item, explain the missing condition and exclude it from scoring until repaired. For a miss, show the learner's answer, the key step, a concise solution and a targeted retry. Distinguish a confirmed gap from a hypothesis.

Save requested reports under `.anki-private/sessions/` with date, sources, questions, key, submissions, scoring, uncertainties and next exercises. Apply the standard's error analysis before suggesting drafts or repairs. Keep all results separate from Anki. No automatic publishing, ratings or deck moves.
