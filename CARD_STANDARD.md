# Card and practice standard

Use this as the single reference for drafting, checking and handling notes. [Commands and recovery](README.md) are separate from the decision to publish.

## Choose a retrieval target

- Ask one direct, concrete question that can be graded from the front alone. Write down the expected answer and acceptable equivalents. Preserve the requested named concept, assumptions, units, domain and conditions that determine the answer. Theory, notation and geometric meaning can each be the point.
- Keep a meaningful relationship or procedure together. Separate independent targets only when that improves retrieval. There is no card quota, automatic reverse, mandatory recall/application pair or rule to split every list.
- Before proposing additions, inspect the existing collection across relevant decks, including **AI Staging**, and pending drafts, including the rest of the batch. Compare the cue, expected answer and purpose, searching synonyms and equivalent notation. Rewording creates no new purpose. Prefer reuse or a separately proposed repair. If access or evidence is missing, mark overlap unresolved and keep work provisional.
- Lead with the answer. Keep necessary formulas, symbols and conditions visible. Add a short explanation, example or memory aid only if it helps. Put optional detail in `<details>` with a useful `<summary>`. Avoid textbook-length backs. Independently solve the prompt and check the first answer against the working.

## Learn from practice

Adapt topics, difficulty, length and format to the requested time, recent errors and uncertainty. Include transfer questions when useful. Give multiple-choice questions one defensible answer and plausible distractors. Record skips separately and explain the scoring denominator. Ask how a learner reasoned before inferring a cause.

| Evidence | Useful response |
| --- | --- |
| Missing prerequisite | Teach it and try a short diagnostic. |
| Unclear prompt or missing condition | Fix the question and revisit the grade. |
| Misconception | Contrast a worked case with a counterexample, then vary the context. |
| Careless slip | Identify a quick check and retry. |
| Genuine new retrieval target | Check collection and draft overlap, then propose a draft if still needed. |

A miss or skip never triggers an automatic card. Keep private practice reports separate from Anki review history. Never submit invented ratings, reset progress or simulate reviews. Acknowledgement, MCQ scores and a streak of three correct answers do not establish mastery or trigger moves. **Maths** is a subject deck. **Maths Revision** was merged into Maths and is retired.

## Make the answer readable

- Use `\(...\)` or `\[...\]` with complete mathematical units. Escape literal inequalities **once** at the HTML boundary. For example JSON `"\\(0 &lt; x &lt; 3\\)"` renders as `\(0 < x < 3\)`. Keep the decoded mathematics unchanged. Escape literal ampersands as `&amp;`. Double backslashes for JSON.
- In numerical integration, `\(\Delta x\)` is the **horizontal step size** (horizontal width). For `n` equal subintervals from `a` to `b` with `a < b`, use `\(\Delta x=(b-a)/n\)` and `\(y_i=f(a+i\Delta x)\)`. Preserve the composite trapezoidal weights **1, 2, …, 2, 1**. For example with four intervals, keep both complete rows visible.

  \[
  T_4=\frac{\Delta x}{2}S
  \]
  \[
  S=y_0+2y_1+2y_2+2y_3+y_4
  \]

  Here `S` is the weighted sum and `T_4` estimates the integral. Keep unrelated height `h` in geometry and displacement `\(\Delta x\)` in motion in their own context.
- Write complete calculation rows. For the pool, `\(\Delta V=-25\)` gallons and `\(V(5)=100-25=75\)` gallons are distinct quantities. Avoid dangling operators and equality chains joining different quantities.
- Use real, centered, responsive HTML tables with headers, padded cells, readable type and wrapping. Keep meaningful math chunks intact. Reorganize long work into complete rows instead of shrinking type, clipping content or hiding the main formula.
- Use accurate labeled graphs or images on backs when they aid recall. Check axes, scale, signs, units and alt text. A front image belongs only where needed to state the question. Check local media exists and renders. The checked workflow accepts local PNGs. The legacy wrapper rejects media.
- Preserve code indentation, line breaks and monospace type with `<pre><code>`. Escape HTML characters. Check code examples independently. Greg's syntax highlighting changes presentation only. It neither runs nor judges algorithms.
- **Human review** requires phone and desktop screenshots of both sides, including light and dark modes for code. Inspect the rendered math, line breaks, table spacing, labels, contrast, scrolling and optional sections. Revise and recheck. Keep screenshots private. Missing screenshots mean visual review is pending. Source checks cannot certify learning value, correctness, novelty or layout.

See [worked examples](card_creation/anki-card-example-usage.md) and [accumulation drafts](card_creation/accumulation.json).

## Keep actions separate

1. Draft locally. Practice, access checks, previews and tests authorize no writes. Use supplied exports or authorized read-only access. Never create probe notes or decks.
2. Only publish the exact batch the owner has authorized after review. Every new agent-created card goes to **AI Staging** exactly. Create it with a supported API only if absent during that publish. Do not use a subject deck as fallback. Check the selected profile, model and any template deck overrides first. Stop on partial or uncertain writes and reconcile using the receipt.
3. Existing-note repair needs a separately authorized [update plan](skills/anki-pattern/SKILL.md). Before authorized edits, keep a private before/deck ledger of original note and card IDs, fields, media references, tags, each card's deck and scheduling/history. Record proposed changes, approvals and verification. Edit in place through supported APIs, preserving IDs, media, tags, scheduling and history. Avoid template or global CSS changes. If temporarily moved with authorization, return the **original cards** to their recorded decks only after owner approval. Verify each result. Never delete and recreate to repair.
4. Use supported Anki APIs over local or private access. Never mutate SQLite. Keep any preview server bound to loopback and serve only the intended preview directory. Checked publication requires verified normal AnkiWeb sync after verifying all writes. Preserve the job ID and receipt. Report incomplete sync and never force a direction. Verify phone arrival separately.
