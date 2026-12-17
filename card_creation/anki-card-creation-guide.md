# Drafting guide

Follow the [standard](../CARD_STANDARD.md). Start with what the learner needs to retrieve. Compare the same idea under different wording in existing notes and pending drafts. For example, “What does the integral of velocity give?” and “How do you recover displacement from velocity?” may test the same relationship. The need to distinguish distance from displacement can justify a different question.

## Choose the cue to fit the gap

- **Definition.** What does Linux expose through `/proc`? A virtual filesystem with process and kernel information. For example, `/proc/self` refers to the process accessing it.
- **Relationship.** Under reflection across `y=x`, where does `(x,y)` go? To `(y,x)`. Thus `(3,5)` maps to `(5,3)`.
- **Formula.** In a triangle, sides `a` and `b` enclose angle `C`. What does the law of cosines give for the opposite side `c`? `\(c^2=a^2+b^2-2ab\cos C\)`. A right angle makes the correction term zero.
- **Choice of method.** How many unordered selections of three distinct objects can be made from five without replacement? **10**. `\(\binom53=5!/(3!2!)=10\)`. Ordering would count each selection six times.
- **Substitution.** Evaluate `\(\int_0^1 6x^2/(3x^3+2)\,dx\)`. **`\(\frac23\ln(5/2)\)`**. Let `\(u=3x^3+2\)`, so `\(du=9x^2\,dx\)`. The new limits are 2 and 5. The transformed integral is `\(\frac23\int_2^5 du/u\)`. Both limits and the entire interval are positive.

See the [worked JSON and graph](anki-card-example-usage.md) and [accumulation examples](accumulation.json). Where the original error was mistaking the endpoint for the integration variable, retain that distinction in the definition or target it directly.

## Write a checkable draft

For source-linked drafts, media and updates use the [checked review playbook](../skills/anki-pattern/SKILL.md). The rest of this section covers the [legacy Basic wrapper](../README.md). The validator accepts balanced XML-style HTML fragments with `<br>` or `<br/>`. Use lowercase tags and double quotes for style. Supported elements are `b strong em i br div span sub sup pre code ul ol li details summary table caption thead tbody tr th td`. Use UTF-8 text and XML entities such as `&amp;`, `&lt;` and `&gt;`. Keep each MathJax expression within a single text run.

The only attribute is `style`. Join these literal declarations with semicolons and no added spaces, as in the table example.

```css
margin:auto
max-width:100%
border-collapse:collapse
padding:0.5em
text-align:center
white-space:pre-wrap
font-family:monospace
```

The validator checks a restricted syntax. Inspect the rendered answer, including the smallest screen. Preserve code indentation and verify what it does independently of Greg's highlighting. Keep any draft needing media separate. Do not strip a necessary diagram to pass validation.
