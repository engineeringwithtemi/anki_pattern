# Study workflow

Start with the [card and practice standard](CARD_STANDARD.md). Provide the topic, what you want to be able to do, time available and any examples where your reasoning broke down. State what material the agent may read.

## Practise

> I have ten minutes. Use my supplied notes and the last session's mistakes to practise choosing between the addition and multiplication rules. Include a question without answer choices.

Use the [practice prompt](pattern_creation/PROMPT.md). Try each problem before opening the key. Send the number, answer and reasoning, for example `1.B (guessed), 2.skip, 3.2/7 because one red was removed`. Ask for a breakdown of attempts, skips and the smallest useful next exercise. Keep the report in the private task cache. [Session 001](pattern_creation/session-001.md) is historical.

## Draft

> I keep forgetting to add the initial quantity after integrating a rate. Check my existing notes and pending drafts for this target. Explain the gap and draft only if useful. Keep this offline.

Use the [drafting prompt](card_creation/anki-card-prompt.md) with an authorized export for offline comparison. Ask for unresolved checks explicitly. Review calculations, assumptions and device screenshots. If the problem is an existing card, request a repair proposal with its original ID.

## Decide separately about publishing

Review the exact draft and its offline digest with the [CLI guide](README.md). Explicitly identify any batch you authorize. New cards go only to AI Staging. The checked publish command also runs normal AnkiWeb sync for the open profile. Keep the receipt, check that sync was confirmed and verify phone arrival separately.
