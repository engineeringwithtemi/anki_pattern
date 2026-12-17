# anki_pattern

Use [study instructions](INSTRUCTIONS.md) for prompt-driven practice and [the standard](CARD_STANDARD.md) for card decisions. The Basic publisher uses Python 3 and Bash on Linux/macOS. PDF intake and the full test suite also require Poppler's `pdftotext` on PATH.

## Stage A · intake and provisional drafts

Use the [agent runbook](STAGE_A.md) for local notes, code, HTML, text PDFs, supplied timed transcripts, HTTP(S) articles and YouTube captions. It covers private manifests, citations, coverage and read-only overlap with exports, scoped AnkiConnect searches and pending drafts. Check [verification and open live checks](STAGE_A_CHECKPOINT.md).

```bash
python3 card_creation/intake.py status
python3 card_creation/intake.py intake tests/fixtures/lesson.vtt
```

For an isolated, reproducible offline run use `bash tests/trace_stage_a.sh` instead. It leaves private synthetic results under a fresh temporary directory. Intake does not publish. Rich previews and rich publishing remain Stage B. The existing Basic publisher has a separate authorization boundary below.

## Offline by default

From the repo root, validate the example and run the tests.

```bash
card_creation/add_anki_cards.sh card_creation/accumulation.json
python3 -m unittest discover -s tests
bash -n card_creation/add_anki_cards.sh
python3 -m py_compile card_creation/publish.py card_creation/anki_publish.py
git diff --check
```

The wrapper also works by absolute path from another directory. Preview returns count and SHA-256 with zero API calls. Missing input is an error. Use one UTF-8 JSON object with precisely these keys. Each note makes one card.

```json
{"deckName":"AI Staging","cards":[{"type":"Basic","front":"Solve \\(x+2 &lt; 5\\) over the reals.","back":"\\(x &lt; 3\\)","tags":["inequalities"]}]}
```

Use a nonempty array, distinct fronts, nonblank text fields and an array of unique tags (letters, digits, underscore, dot, colon or hyphen, or use `[]`). Use plain text or the [limited HTML subset](card_creation/anki-card-creation-guide.md). Cloze, media, arbitrary API actions and other decks are rejected. Human review covers mathematical correctness, semantic overlap and actual phone and desktop rendering.

## Explicit publication

Only after owner authorization for the reviewed batch, with the intended profile open and AnkiConnect v6 available, use the private draft path.

```bash
card_creation/add_anki_cards.sh .anki-private/drafts/approved.json --publish
```

The destination is always **AI Staging**. The client uses `127.0.0.1:8765` with a five-second socket timeout. For a private SSH tunnel, forward a loopback-only local port to the remote host's `127.0.0.1:8765` and pass the local port with `--port`. Keep both ends private. If required, supply `ANKICONNECT_API_KEY` through the environment only.

The client checks version, Basic fields and template count, discovers decks, creates staging if absent, checks `canAddNotes` and sends `addNotes` once with `allowDuplicate=false`. It checks note IDs, exact fields, tags regardless of order, card linkage and decks. No sync is requested.

## Results and recovery

Read one JSON result on stdout. Success has `ok:true` and phase `preview`, `complete` or `already_complete`. Failures have `ok:false`, an error code and nonzero exit status. Keep the private, ignored `.anki-private/receipts/<sha256>.json` and its lock in this checkout. Each write is preceded by a durable receipt. A completed replay returns the saved IDs without a fresh collection check.

If `reconciliationNeeded` is true or a run stops mid-write, **stop**. Let any active process finish. Compare the receipt's IDs and the exact draft against the collection via supported read-only APIs, including possible successes with missing IDs. Verify decks, tags and fields. Preserve successful notes and the receipt. Report uncertainties to the owner. Only prepare a new, separately authorized batch for confirmed gaps. If nothing was written, the owner can privately archive the reconciled receipt before authorizing another attempt. Never edit input to bypass a block.

The digest ignores JSON formatting and object key order. Array order and field content matter. Protection is local to this checkout and receipt history. Use one checkout per collection and keep the history private and backed up.
