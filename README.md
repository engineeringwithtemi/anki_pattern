# anki_pattern

Use [study instructions](INSTRUCTIONS.md) for prompt-driven practice and [the standard](CARD_STANDARD.md) for card decisions. The Basic publisher uses Python 3 and Bash on Linux/macOS. PDF intake and the full test suite also require Poppler's `pdftotext` on PATH.

## Stage A · intake and provisional drafts

Use the [agent runbook](STAGE_A.md) for local notes, code, HTML, text PDFs, supplied timed transcripts, HTTP(S) articles and YouTube captions. It covers private manifests, citations, coverage and read-only overlap with exports, scoped AnkiConnect searches and pending drafts. Check [verification and parent live acceptance](STAGE_A_CHECKPOINT.md).

```bash
python3 card_creation/intake.py status
python3 card_creation/intake.py intake tests/fixtures/lesson.vtt
```

For an isolated, reproducible offline run use `bash tests/trace_stage_a.sh` instead. It leaves private synthetic results under a fresh temporary directory. Intake does not publish. The same CLI continues through review and staging. The original Basic wrapper remains available for legacy batches.

## Render, review, stage and sync

Follow the [agent playbook](skills/anki-pattern/SKILL.md) and [sync checkpoint](SYNC_CHECKPOINT.md). The [earlier rendering checkpoint](STAGE_B_CHECKPOINT.md) covers the original staging implementation. The new path accepts Basic, Cloze, PNG diagrams, tables, MathJax and Greg-highlighted code together. It uses a disposable native Anki collection and a separate headless Chrome profile for previews. Every target mutation goes through the reviewed batch and receipt commands.

Install on Linux or macOS in a dedicated Python 3.11+ environment with approved packages. A wheel can be built from this checkout. The video extra is optional.

```bash
umask 077
python3 -m venv .venv
.venv/bin/python -m pip install '.[rich,video]'
.venv/bin/anki-pattern --help
```

Use an existing private `TMPDIR` and set an absolute `ANKI_PATTERN_STATE_DIR` before starting. Reuse it across upgrades. A script checkout defaults to ignored `.anki-private` and a wheel in site-packages defaults to `~/.anki-pattern`. Back up the complete store. Each job has a manifest, imported images and immutable preview directories. `checked-receipts/<token>.json` records the original decks, exact authorized plan, review, attempts, verified IDs and normal sync progress. Keep a single writer and store per collection.

| Dependency | Discovery and override |
| --- | --- |
| Anki and formatting libraries | The rich extra installs native anki 26.11, Pygments and Beautiful Soup. Use the same interpreter for the command and the tests. |
| Greg’s Code Highlighter | For code only. Uses the installed `codehighlighterv2` formatter and Solarized CSS. Looks in `~/Library/Application Support/Anki2/addons21` or `~/.local/share/Anki2/addons21`. Set `ANKI_PATTERN_GREG` to the trusted absolute directory containing `manifest.json`, `pygments_highlighter.py` and `assets/`. Tested with 26.11.0. |
| MathJax | Set `ANKI_PATTERN_MATHJAX` to Anki’s trusted MathJax directory containing `tex-chtml-full.js` and its fonts. Discovery checks Anki.app resources and AnkiProgramFiles under macOS Application Support or Linux user data. The bundle is copied into each preview. |
| Browser | Install Node.js 20+ on PATH and Chrome or Chromium. Set `ANKI_PATTERN_CHROME` to the absolute executable path if needed. The Mac fallback is `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`. One task-owned tab uses private DevTools pipes. |
| Target | AnkiConnect v6 on loopback, default port 8765. Supply `--port` for an authorized private tunnel. Confirm profile and template deck overrides first. |
| Normal sync | Existing Anki MCP Server add-on 124672614 (0.42.0), stateless streamable HTTP at `http://127.0.0.1:3141/`. Use `--sync-port` on publish for a private loopback tunnel. Both ports must lead to the same desktop and open profile. |

For a local create preview, run the Stage A example, use its job path and run `anki-pattern preview "$job" --select final units`. Resolve deferred coverage before recording review. For staging use a fresh read-only target preview with `--profile`. The CLI supports stock Basic and Cloze templates and a limited safe CSS subset. Unsupported target metadata, missing dependencies or failed render checks block the operation. The code block links the original content-addressed Greg stylesheet with a scoped contrast adjustment. Templates and global CSS stay unchanged.

The new path deliberately excludes raw HTML attributes, custom scripts, embedded links, sound, arbitrary TeX extensions and unverified remote media. Use one local PNG and one structured code snippet per draft as needed. See the playbook for supported updates and explicit staging authorization. Preview checks cannot certify accuracy, novelty, device rendering or sync.

### Finish an authorized batch

Only `publish` runs sync. Authorization covers staging the reviewed selection and a normal AnkiWeb sync of the **whole open profile**. Keep the profile open and avoid other edits during the run. See the [playbook](skills/anki-pattern/SKILL.md) for the separate update permission.

```bash
anki-pattern publish "$job" "$token" --authorize "$authorizationDigest"
```

For tunnels, use the same `--port` as the target preview and add `--sync-port` for the MCP forward. Keep both local ports stable across retries. The receipt pins the ports and the plan identifies the profile. AnkiConnect checks the active profile before sync and after success. The MCP response does not identify the desktop, so verify the tunnel pairing before use.

The command verifies the notes and media, journals sync intent, starts one normal job and saves the returned job ID before polling. It allows up to 60 polls per invocation with one second between polls and a five-second socket timeout. A successful publish returns `ok: true`, `publicationVerified: true`, `sync.confirmed: true` and the note and card IDs. The job must report `success` and `done`, no error or full-sync request, and `NORMAL_SYNC` or `NO_CHANGES` with explicit null `media_error`. Phone delivery stays unverified (`phoneVerified: false`).

| Receipt or CLI result | Recovery |
| --- | --- |
| Interrupted publication or uncertain note/media write | Stop writes and use `anki-pattern reconcile "$job" "$token"` with the same AnkiConnect port. Follow the playbook for verified progress. Reconciliation never calls MCP. |
| `sync_pending` or `sync_incomplete` | The command exits nonzero. Preserve the receipt and IDs. An authorized replay of the exact publish command can start a job if no start was attempted or poll only the saved `sync.job_id`. It never republishes verified notes or media. |
| Start requested but no job ID | Stop and investigate with the owner. A lost reply can mean the job already ran. Replays cannot start another job. |
| Authentication failure, conflict, cancellation, missing job, media error or invalid result | Report incomplete sync and the sanitized error code. Resolve with the owner. Never force a direction, remove a receipt or change the batch to bypass a block. |
| Old publication-only `complete` | Recheck publication and use the same authorized publish command to finish sync. Old IDs and events are retained. |
| Confirmed `complete` | Replay returns `already_complete` with saved evidence. Read-only reconciliation checks the publication and reports `verified_complete` using the saved sync confirmation. |

Run `python3 -m unittest discover -s tests` for the default suite. With the rich dependencies and trusted asset overrides, set `ANKI_PATTERN_NATIVE_TEST=1` for the disposable native tracer. Tests use explicit loopback servers for AnkiConnect and MCP, with no live AnkiWeb sync.

## Legacy Basic wrapper · offline by default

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

## Legacy Basic publication

Only after owner authorization for the reviewed batch, with the intended profile open and AnkiConnect v6 available, use the private draft path.

```bash
card_creation/add_anki_cards.sh .anki-private/drafts/approved.json --publish
```

The destination is always **AI Staging**. The client uses `127.0.0.1:8765` with a five-second socket timeout. For a private SSH tunnel, forward a loopback-only local port to the remote host's `127.0.0.1:8765` and pass the local port with `--port`. Keep both ends private. If required, supply `ANKICONNECT_API_KEY` through the environment only.

The client checks version, Basic fields and template count, discovers decks, creates staging if absent, checks `canAddNotes` and sends `addNotes` once with `allowDuplicate=false`. It checks note IDs, exact fields, tags regardless of order, card linkage and decks. No sync is requested. The wrapper reports `publicationOnly: true` and `syncVerified: false` on publication. Its `complete` refers only to the Basic write and readback. Use the checked workflow from the outset for agent publication.

## Legacy results and recovery

Read one JSON result on stdout. Success has `ok:true` and phase `preview`, `complete` or `already_complete`. Failures have `ok:false`, an error code and nonzero exit status. Keep the private, ignored `.anki-private/receipts/<sha256>.json` and its lock in this checkout. Each write is preceded by a durable receipt. A completed replay returns the saved IDs without a fresh collection check.

If `reconciliationNeeded` is true or a run stops mid-write, **stop**. Let any active process finish. Compare the receipt's IDs and the exact draft against the collection via supported read-only APIs, including possible successes with missing IDs. Verify decks, tags and fields. Preserve successful notes and the receipt. Report uncertainties to the owner. Only prepare a new, separately authorized batch for confirmed gaps. If nothing was written, the owner can privately archive the reconciled receipt before authorizing another attempt. Never edit input to bypass a block.

The digest ignores JSON formatting and object key order. Array order and field content matter. Protection is local to this checkout and receipt history. Use one checkout per collection and keep the history private and backed up.
