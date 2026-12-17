#!/usr/bin/env bash
# Run from the checkout root. Leave only synthetic results in a new private directory.
set -euo pipefail
umask 077
trace=$(mktemp -d "${TMPDIR:?set TMPDIR}/anki-stage-a.XXXXXXXX")
export ANKI_PATTERN_STATE_DIR="$trace/state"
cli=(python3 card_creation/intake.py)
fixtures=tests/fixtures
"${cli[@]}" intake "$fixtures/lesson.srt" > "$trace/pending.json"
pending=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["job"])' < "$trace/pending.json")
"${cli[@]}" drafts "$pending" '[{"id":"prior","front":"Initial quantity plus what?","back":"Net change","source_refs":["cue:1"]}]'

"${cli[@]}" intake "$fixtures/lesson.vtt" > "$trace/intake.json"
job=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["job"])' < "$trace/intake.json")
"${cli[@]}" show "$job" > "$trace/before.json"
"${cli[@]}" overlap "$job" --batch "$fixtures/batch.json" --export "$fixtures/notes.json" > "$trace/preview.json"
"${cli[@]}" drafts "$job" --file "$fixtures/batch.json"
"${cli[@]}" coverage "$job" cue:1 covered
"${cli[@]}" coverage "$job" cue:2 deferred
"${cli[@]}" overlap "$job" --export "$fixtures/notes.json" > "$trace/overlap.json"
"${cli[@]}" intake "$fixtures/lesson.vtt" > "$trace/resume.json"
"${cli[@]}" show "$job" > "$trace/manifest.json"
python3 - "$trace" <<'PY'
import json
from pathlib import Path
import sys
root = Path(sys.argv[1])
data = {p.stem: json.loads(p.read_bytes()) for p in root.glob("*.json")}
assert data["intake"]["resumed"] is False
assert data["resume"] == dict(data["intake"], resumed=True)
assert not data["before"]["drafts"] and len(data["manifest"]["drafts"]) == 2
assert data["before"]["sections"] == data["manifest"]["sections"]
assert [r["disposition"] for r in data["manifest"]["coverage"]] == ["covered", "deferred"]
report = data["overlap"]
assert report == data["preview"] and len(report["targets"]) == 2
assert len(report["candidates"]) == 5
for target in report["targets"]:
    others = {m["candidate"] for m in report["matches"] if m["target"] == target}
    assert others == report["candidates"].keys() - {target, "note:other"}
print(root, len(report["matches"]), "lexical matches.", report["notice"])
PY
