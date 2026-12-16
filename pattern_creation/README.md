# Practice from mistakes

Ask for a session using [PROMPT.md](PROMPT.md). For example, “I have eight minutes. I confused a zero of an expression with a solution of a strict inequality. Give me a short contrast and a transfer question.”

Send numbered answers and uncertainty, such as `1. x ≠ −1, 2. skipped, 3. B (unsure about the sign)`. Ask for the deciding step and a fresh problem. [Session 001](session-001.md) is an archived example only. Follow the [current standard](../CARD_STANDARD.md).

## Optional local preview

From the repo root, create a dedicated private preview directory.

```bash
mkdir -p -m 700 .anki-private/preview
```

After saving just the question page as `.anki-private/preview/index.html`, open it locally or run the following command from the repo root.

```bash
python3 -m http.server 8080 --bind 127.0.0.1 --directory .anki-private/preview
```

Open `http://127.0.0.1:8080/` on the same computer. Stop with Ctrl-C. Keep answer keys, session reports, receipts and collection data outside the served directory.
