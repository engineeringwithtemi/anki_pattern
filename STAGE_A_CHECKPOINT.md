# Stage A checkpoint · adapters and overlap

Linux card `t_62645a91` on `anki-workflow` · 2026-12-17 · accepted intake HEAD `2d15eef48612c2b4c0875c52bc57cb6d9d84d254`

Local implementation and offline verification complete. Parent live acceptance remains open. See the [agent runbook](STAGE_A.md) and [card standard](CARD_STANDARD.md). No packages were installed. No owner collection, live AnkiConnect, article server or YouTube service was accessed. No Stage B work or Git write.

## Adapter coverage

| Source or inventory | Exercised locally | Limits |
| --- | --- | --- |
| Notes, code, HTML, PDF | Original tests unchanged, real Poppler 26.01.0 | Physical lines and PDF pages. No OCR or guarantee of formula, diagram or layout fidelity |
| Supplied transcript | SRT, WebVTT voice and settings, timed JSON. Invalid timing, malformed and empty sources fail | Ordered `cue:N` with start and duration in seconds. Only explicit speakers. No speech recognition |
| HTTP(S) article | Synthetic redirect, timeout, HTTP errors, malformed and oversized replies, login and JS gates, HTML, text and real PDF bytes. Standard-library chunked HTTP parser exercised in memory | Final/requested URLs with private queries, UTC time, content type and response byte SHA-256. No live network verification. Gate detection needs agent review |
| YouTube | Installed `youtube-transcript-api` 1.2.4 interface and synthetic timed snippets. Wrong track, empty, disabled, inaccessible and missing dependency fail | Video ID, language code, generated flag, UTC time and canonical segment SHA-256. No live caption verification |
| Overlap | Mapped JSON export, current and other jobs, unsaved batch, scoped AnkiConnect v6 request/response doubles, missing IDs, broad query and mutation rejection | Only `findNotes` and `notesInfo`. Stable IDs, original fields, matched terms and unmatched inventory for review. No semantic verdict |

Local jobs keep their byte-based IDs and original manifest format. No migration required. Optional draft `purpose` and typed remote provenance extend validation. Remote IDs include origin and fingerprint, excluding fetch time. Re-fetching identical content from the same origin preserves first-fetch attribution, drafts and coverage. A changed URL, track or content can produce a separate pending job. Extraction and retrieval failures occur before job creation. Coverage and mathematical correctness remain agent decisions.

## Verification on Python 3.14.9

| Command | Observed result |
| --- | --- |
| `python3 -m unittest discover -s tests` before changes | All 44 passed |
| `python3 -m unittest tests.test_sources` before implementation | 8 tests, 4 failures and 20 errors including subtests |
| `python3 -m unittest tests.test_overlap` before implementation | 7 tests, 3 failures and 4 errors |
| `python3 -m unittest tests.test_sources tests.test_overlap` and same with `python3 -S` | All 18 passed in each run, including additional edge cases |
| `python3 -m unittest discover -s tests` | All 62 passed including the 44 existing tests |
| `python3 -m py_compile card_creation/*.py tests/*.py` | Exit 0 |
| `python3 card_creation/intake.py --help` and help loop below | Exit 0 |
| `python3 card_creation/intake.py status` and same with `python3 -S` | Poppler available, video 1.2.4 available normally and unavailable without site packages. Both reported `network_checked=false` |
| `bash -n tests/trace_stage_a.sh` and `bash tests/trace_stage_a.sh` | Exit 0. Also ran the individual example block in STAGE_A.md through Bash with error checking |
| `git diff --check` | Exit 0 |

```bash
for sub in intake status url video show coverage drafts overlap; do
  python3 card_creation/intake.py "$sub" --help >/dev/null
done
```

The executable offline trace left synthetic results in `/tmp/anki-stage-a.I40Jn6cO/` on this host. Inspect `manifest.json` and `overlap.json` before temporary cleanup or rerun the tracer for a fresh path. Both files were mode 0600. Two WebVTT cues retained their times (1.25 and 64 seconds), with Sam only on cue 1. Two provisional drafts, one SRT pending draft and two exported notes produced five inventory records and six directed lexical matches. The batch comparison agreed before and after import. Repeat intake resumed with cue 1 covered and cue 2 deferred. The unrelated exported note remained available for review.

## Parent-only live acceptance still needed

Only on an authorized network with approved test sources. These are example public targets to check, with no claim about their current availability. Run from the checkout root in a fresh Bash session. Keep manifests private. Check each retrieval separately, recording any unavailable result instead of treating it as acceptance.

```bash
umask 077
export ANKI_PATTERN_STATE_DIR="$(mktemp -d /tmp/anki-live-acceptance.XXXXXXXX)"
cli=(python3 card_creation/intake.py)
"${cli[@]}" status
"${cli[@]}" url 'https://www.iana.org/help/example-domains'
"${cli[@]}" video aircAruvnKk --language en
```

For each successful command, substitute the returned job path in `python3 card_creation/intake.py show JOB`. Check the article's final URL, fingerprint and line references against the actual response, and compare several caption texts and times with the requested track. Repeat the commands to check resume for unchanged data. Inspect a redirect and a blocked or absent resource on a controlled test host if available. Failed fetches must exit nonzero without creating a successful job.

The following separate check requires an explicitly authorized AnkiConnect test collection with existing synthetic notes, including known staging examples. Do not create probes or use owner cards. Reuse the isolated state and Bash array above.

```bash
"${cli[@]}" intake tests/fixtures/lesson.vtt
job=$(sha256sum tests/fixtures/lesson.vtt | cut -d' ' -f1)
"${cli[@]}" drafts "$job" --file tests/fixtures/batch.json
"${cli[@]}" overlap "$job" --query '"deck:AI Staging" quantity'
"${cli[@]}" overlap "$job" --query 'quantity'
```

Compare IDs and fields with the known inventory. Verify only scoped reads reached loopback. If test access is missing, keep the live check unresolved. Rich previews and publishing remain Stage B.

---

# Historical local intake verification

The accepted intake slice below started from `872426f4ace072079b6dbcb5a2f20353ed8d1af0`. Its text-only overlap command remains available for legacy input.

## RED to GREEN

| Command | Observed result |
| --- | --- |
| `python3 -m unittest tests.test_intake -v` before edits | 5 ran, 2 failures and 2 errors. First intake reported resume, coverage was unknown, and two tests could not open relative job paths. Missing input passed. Draft import was also absent. |
| Same command after implementing the commands, before extending the suite | All 5 passed |
| `python3 -m unittest tests.test_intake -v` with regressions | All 17 passed |
| `python3 -m unittest tests.test_cli tests.test_examples -v` | All 27 original tests passed unchanged |
| `python3 -m unittest discover -s tests` | All 44 passed |
| `python3 -m py_compile card_creation/intake.py card_creation/publish.py card_creation/anki_publish.py tests/test_intake.py tests/test_cli.py tests/test_examples.py` | Exit 0 |
| `python3 card_creation/intake.py --help` and `--help` for each subcommand | Exit 0 |
| `git diff --check` | Exit 0. New files also checked separately for whitespace errors. |

## Direct CLI verification

Ran from a temporary owner-only directory inside the checkout with `cli` set to the absolute script path and `ANKI_PATTERN_STATE_DIR` set to a fresh absolute path there. The PDF fixtures came from `tests.test_intake.two_page_pdf` with and without an image-only second page. Removed the temporary sources and state after verification.

```bash
for f in notes.md sample.py math.html two.pdf; do
  python3 "$cli" intake "$f"
  id=$(sha256sum "$f" | cut -d' ' -f1)
  python3 "$cli" show "$id"
done
python3 "$cli" coverage "$id" page:2 covered
python3 "$cli" drafts "$id" --file batch.json
python3 "$cli" drafts "$id" '[{"id":"sample","front":"Fixture?","back":"Second page","source_refs":["page:2"]}]'
python3 "$cli" intake two.pdf
python3 "$cli" show "$id"
python3 "$cli" overlap "$id" notes.md
python3 "$cli" intake scan.pdf
```

All four first intakes reported `resumed=false`. Notes retained lines 1 and 3, code retained indentation, HTML yielded `α < 3` at line 2 without script or style text, and the PDF yielded separate first and second pages. Both draft operations reported one import and one total. Repeating PDF intake reported `resumed=true` and preserved the updated draft and page 2 disposition. The lexical check returned no matches. The scan exited 1 with `page 2 has no extractable text (OCR unavailable)` and no job. Directory modes were 0700 and the manifest was 0600.
