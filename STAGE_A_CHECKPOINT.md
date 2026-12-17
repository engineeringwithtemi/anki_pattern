# Stage A checkpoint · local intake and job state

Linux card `t_62645a91` on `anki-workflow` · base `872426f4ace072079b6dbcb5a2f20353ed8d1af0` · 2026-12-17

This slice is green. Stage A remains open. Python 3.14.9 and Poppler `pdftotext` 26.01.0 were already available. No packages were installed. All sources and inventories used for verification were synthetic. The publisher tests used their existing local fake.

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

## Scope and gaps

- **Overlap** currently compares words from the source with lines in supplied local text. Collection and staging inventory adapters, comparison against pending drafts and the batch, and review of equivalent cues, answers and purposes remain unresolved. Empty matches do not establish novelty.
- **Transcripts** have no adapter, timestamps or speaker attribution. Supplied plain text gets line references only. There is no audio or video transcription.
- **URLs** have no retrieval or provenance adapter. HTML input is a local UTF-8 file. Escape literal inequalities in HTML. Extraction preserves text and source lines, without rendering scripts, diagrams or math layout.
- **PDF limits** include no OCR and no guarantee of complete reading order, equations or image content on pages with a text layer. A page without text fails the whole intake.
- **Job scope** uses the full SHA-256 of the input bytes. The preliminary 16-character directories are neither loaded nor migrated. Coverage is an agent decision. Drafts remain provisional. No publishing, owner Anki access or visual review was performed.
