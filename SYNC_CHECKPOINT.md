# Verified normal sync · Linux checkpoint

17 December 2026. The implementation extends `32faa9f11c002921b9c1809492433de392fab64e` in the existing checked workflow. Package version 0.3.0. Linux testing used disposable collections and explicit loopback fixtures. No owner collection access, live sync, target installation, Git write or board action occurred in this run.

## Behavior to review

- The existing lock and atomic, checksummed receipt span publication and sync. A `published` checkpoint follows readback of every operation. A durable `sync_requested` precedes the empty-argument MCP call. The client records the provider job ID before polling. Success requires a matching ID, terminal success, no errors or requested direction, a normal outcome, explicit null media error and a final profile check. Phone arrival stays unverified.
- A lost start response leaves the receipt blocked. A known ID permits only polling that job. Unfinished sync returns JSON with the publication IDs, sanitized error and nonzero exit status. Reconciliation performs collection reads only and reports pending sync separately. Pre-upgrade publication receipts keep their original IDs and events. See [recovery guidance](README.md#finish-an-authorized-batch).
- The client uses the existing stateless MCP root on loopback. Verify that any private forwards lead to the same Anki instance. The job snapshot does not expose the desktop identity. The reviewed target binds the AnkiConnect port for new previews. The receipt pins both ports and the plan binds the profile.

## Verification

The new tests initially failed against the original signature. Exercising the original implementation without the new port argument also showed that read-only recovery reported `complete` before sync. Further negative cases exposed missing conflict fields and a top-level media error. Both now block completion.

| Check | Observed result |
| --- | --- |
| Default discovery | 95 passed, two opt-in native tests skipped, 18.419 s |
| Native-enabled discovery | 97 passed, 34.202 s, including all 79 existing cases and 18 additional cases |
| Stage A tracer | Six lexical matches, with the provisional overlap warning intact |
| Offline wheel | Built and installed in a new private Linux venv. CLI help and offline status worked. All 27 checked tests and both native tests passed against the installed package in 20.710 s |
| Provider capture replay | The supplied sanitized START and POLL JSON-RPC responses passed through the loopback fixture as JSON and SSE with request IDs matched to the client. Both produced `NO_CHANGES` with null media error. This only verifies compatibility with recorded responses |
| Static checks | Python compilation, Node syntax, both Bash syntax checks and Git whitespace check passed |

The native tracer used real Anki 26.11, Greg assets, MathJax and isolated Chrome. It rendered 48 screenshots for six cards, created three notes and revised one two-card Cloze note in place. It verified scheduling, history, tags, IDs and media. The synthetic MCP trace showed one start, a lost poll reply, read-only reconciliation, then a running poll and terminal `NORMAL_SYNC` on the same ID across CLI processes. No note or media mutation repeated. The retained evidence directories and files passed mode checks of 0700 and 0600 respectively.

### Reproduce on the prepared Linux host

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

The optional evidence variable retains synthetic output under a fresh private scratch directory. The wheel check used the same exports and the following commands outside the source tree after copying the package and tests.

```bash
out=$(mktemp -d "$TMPDIR/anki-sync-wheel.XXXXXXXX")
mkdir "$out/src"
cp -r card_creation pyproject.toml "$out/src"
cp -r tests "$out"
export UV_OFFLINE=1
uv build --offline --wheel -o "$out/dist" "$out/src"
uv venv --offline --python "$TMPDIR/anki-native-helper/bin/python" "$out/venv"
uv pip install --offline --python "$out/venv/bin/python" --no-deps "$out"/dist/*.whl
cd "$out"
export PATH="$out/venv/bin:$PATH" ANKI_PATTERN_STATE_DIR="$out/state"
anki-pattern publish --help
anki-pattern status
export PYTHONPATH=$("$TMPDIR/anki-native-helper/bin/python" -c 'import site;print(site.getsitepackages()[0])')
ANKI_PATTERN_NATIVE_TEST=1 python - <<'PY'
from pathlib import Path
from importlib.metadata import version
import unittest
from card_creation import anki_sync
from tests import test_native, test_checked
assert version("anki-pattern") == "0.3.0"
assert Path(anki_sync.__file__).is_relative_to(Path.cwd() / "venv")
test_native.ROOT = Path(anki_sync.__file__).parents[1]
unittest.main(module=None, argv=['wheel', 'tests.test_checked', 'tests.test_native'])
PY
```

## Changed paths and remaining gates

- Runtime and packaging include `card_creation/anki_sync.py` (new), `card_creation/checked.py`, `card_creation/anki_publish.py`, `card_creation/workflow.py`, `card_creation/intake.py`, `card_creation/publish.py` and `pyproject.toml`.
- Tests include `tests/sync_fixture.py` (new), `tests/test_checked.py`, `tests/test_cli.py` and `tests/test_native.py`.
- Guidance includes `AGENT.md`, `CARD_STANDARD.md`, `INSTRUCTIONS.md`, `README.md`, `skills/anki-pattern/SKILL.md` and this new `SYNC_CHECKPOINT.md`.

Parent owns independent review and mechanical Git actions. The owner handles pushes. Infra retains target installation on the same card, preserving MacPDF/output and the private state store. Compare the installed artifact against the reviewed source and verify the endpoint pairing. Parent and Infra still need to exercise the installed normal-sync adapter without adding owner notes and independently read back the actual job ID, terminal status, outcome and media result. Deployment and live completion remain unverified.
