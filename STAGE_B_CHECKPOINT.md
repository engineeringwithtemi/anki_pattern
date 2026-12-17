# Stage B checkpoint · Linux

Card `t_ae7df049` on `anki-workflow`, 17 December 2026. The working tree extends accepted Stage A HEAD `aac6ab5109f277e3a9331a0460c1313a713708b5`. Git confirmed ancestor `2d15eef48612c2b4c0875c52bc57cb6d9d84d254`. Source and tests are uncommitted for parent-controlled exact-artifact review. No board actions, owner collection writes, sync, remote publishing, host changes or general browser cleanup.

## What changed

- [The installable CLI](README.md) extends Stage A jobs and overlap. The original Basic shell entrypoint and all 62 earlier tests remain. The new path takes an explicit ordered selection of draft IDs. One plan covers Basic and Cloze, including local PNGs, padded tables, maths and Greg-highlighted code.
- [The playbook](skills/anki-pattern/SKILL.md) covers target choice, scope, source checks, coverage, overlap, review observations, authorization and recovery. Treat learning quality and semantic novelty as agent judgements.
- Native Anki renders both sides of every generated ordinal in a temporary collection. A task-owned Chrome tab typesets local MathJax, checks layout, code text, contrast and media, and saves screenshots. No preview server is required. The accepted input subset excludes raw styling, scripts, arbitrary URLs, unsupported TeX commands and untrusted file paths.
- The preview token binds the entire manifest, selected compiled fields, source identity, media hashes, formatter provenance, target snapshot when requested, native render report and file hashes. Review requires per-ID source, overlap and visual observations. A separate authorization digest binds that review to the exact token. Updates also require explicit update authorization.
- [Checked publication](card_creation/checked.py) shares AnkiConnect transport, error types, ID checks and atomic receipt persistence with the existing publisher. The same journal handles staging creation, media and CSS, creates and in-place revisions. Each network mutation has a durable pending record. Verified steps survive interruption. A changed plan cannot bypass a previous create identity or unresolved receipt in the same store.
- Updates snapshot original fields, tags, per-card IDs, decks, stored scheduling fields exposed by cardsInfo, review logs and existing media. Inspect the before/after diff in the plan. Original cards move to AI Staging before the field edit when required. Each step checks readback. No automatic return, history edits, template writes, SQLite writes or sync operations are implemented.

## Executed gates

| Gate | Result |
| --- | --- |
| Accepted base before Stage B | 62 tests passed |
| Initial structural tests | Failed with missing rich module before implementation, then passed |
| Receipt corruption regression | Initially accepted a completed receipt with an empty step list. Now rejects corrupted state, plan digest and incomplete step counts |
| Browser contrast regression | Real Greg light tokens failed the 4.5 threshold. Scoped colour adjustment keeps the original CSS asset intact. Minimum sample contrast measured 4.66 light and 5.10 dark at both widths |
| Damaged PNG regression | A damaged IDAT initially passed the signature check. Import now checks PNG chunk CRCs, bounds and animation markers. Browser decode remains mandatory |
| Default discovery | 77 passed and two opt-in native tests skipped, 14.504 s |
| Native-enabled discovery | **79 tests passed**, no skips, 29.496 s. Python 3.14.9, anki 26.11, Greg 26.11.0, Pygments 2.21.0, Beautiful Soup 4.15.0, Node 26.12.1, Chrome 159.0.8154.58 and app-bundled MathJax 3.2.2 |
| Stage A offline trace | Passed under configured TMPDIR with six directed lexical matches. Parent live checks recorded separately in [Stage A checkpoint](STAGE_A_CHECKPOINT.md) |
| Package test | Offline wheel built and installed without dependencies in a fresh Linux venv. The installed command ran outside the checkout and used the prepared helper's site-packages for native preview. Intake, draft import, coverage, export overlap and a 16-screenshot Basic preview passed. Optional video SDK was absent from this venv |
| Static checks | Python compilation, Node syntax, both shell syntax checks, subcommand help and Git diff whitespace check passed |

## Private Linux evidence

The evidence root for this run is `$TMPDIR/anki-pattern-evidence-o_sgpr8z`. From the checkout run `sha256sum -c "$TMPDIR/anki-pattern-evidence-o_sgpr8z/artifact.sha256"` to check the exact changed and new files before committing. The plan token is `53495bdd5e68dc3701e41ae54c410c4d85219ce7648ebc75a4aa0e77d93a9131`. Read `trace.json` for the preview directory, generated IDs, history and HTTP mutations. Read `state/checked-receipts/<token>.json` for the verified ledger and attempt sequence. The tree checked as 0700 directories and 0600 files. Native collections were disposable and closed after tests.

The target in this trace was an explicit **loopback HTTP test double backed by real native Anki**. Three notes were created, one existing two-card Cloze note was revised, one provisional draft was excluded and six total cards were verified. The fixture used native manual scheduling to obtain nonempty history. The update preserved the original IDs, scheduling, history, tags and existing PNG filename and bytes. The test stored and read back a separate PNG and Greg CSS. It simulated an API failure after deck creation and lost responses after a create and an update. Read-only reconciliation verified those outcomes, then continuation completed without repeating the accepted writes.

The test's observation file is deliberately synthetic. Actual agent inspection is recorded separately in `agent-visual-inspection.json`. I inspected all 48 PNGs from the prior full run in `$TMPDIR/anki-pattern-evidence-0fnlg2qv` and compared all 48 final files by SHA-256. Every screenshot matched. The two widths were 375 and 900 pixels in both themes on both sides. The step-size equality remained whole above three padded rows and three equal segments. Height retained its symbol. Each Cloze deletion hid the expected text. The Python return line retained its four-space indentation. These are technical fixtures with overlapping targets.

The separate offline browser test in `$TMPDIR/anki-pattern-evidence-scl8shsy` rejected a malformed fraction and an overwide expression. It displayed literal script markup in code as text and made zero AnkiConnect calls. The installed wheel is in `$TMPDIR/anki-pattern-wheel.TLY8wnjJ/dist/` with SHA-256 `5458e0c9e2b6330121f577dc985a2bce7e59fa28a464c1f5554ac6edbcf4d306`.

## Reproduce from the checkout

Use the prepared private Linux TMPDIR. These are test resource paths only. The native tracer starts a fresh loopback server on an ephemeral port and creates its own disposable collection. Set `ANKI_PATTERN_KEEP_EVIDENCE=1` only to retain synthetic previews and receipts in new private directories.

```bash
set -eu
umask 077
export TMPDIR="$HOME/.hermes/cache/scratch"
export ANKI_PATTERN_GREG="$TMPDIR/anki-native-helper/gch"
export ANKI_PATTERN_MATHJAX="$TMPDIR/anki-pattern-qa/mathjax"
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests
bash tests/trace_stage_a.sh
ANKI_PATTERN_NATIVE_TEST=1 ANKI_PATTERN_KEEP_EVIDENCE=1 \
  "$TMPDIR/anki-native-helper/bin/python" -m unittest discover -s tests
python3 -m py_compile card_creation/*.py tests/*.py
node --check card_creation/render.mjs
bash -n tests/trace_stage_a.sh
bash -n card_creation/add_anki_cards.sh
git diff --check
```

The default suite skips the two opt-in native tests. To rerun only those tests substitute `-m unittest -v tests.test_native` in the native command. On other hosts use the installed rich dependencies and trusted app resources described in the README. A missing dependency or unverified render is a failure when native tests are explicitly enabled.

## Stage C boundary

Parent owns exact-artifact review and mechanical Git actions. Infra owns Mac installation, source hash comparison, local dependency discovery, repeat native tracer and authorized read-only preflight. Use `anki-pattern preflight JOB --profile PROFILE --select ID ...` with the selected IDs and an authorized loopback endpoint. Verify that target AnkiConnect supports the profile, model, media and history calls used here. Stock Basic and Cloze templates, the accepted CSS subset, simple plain Cloze deletions, one PNG and one code attachment per draft are the current scope. Check template deck overrides separately in Anki. Preserve unsupported original media and stop before editing if the plan cannot represent it. The journal is local to one persistent collection store. No claim of Mac verification, live write acceptance, sync completion or phone receipt follows from Linux results.
