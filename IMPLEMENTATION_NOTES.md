# Linux verification

Base `57dc7c22e63f70da3b5dd35dc6021c5d84fd5503`. Default Codex session shown as GPT-6. No model override or more specific CLI identifier was visible. Python 3.14.9. All changes remain unstaged and uncommitted. No SSH, Anki, live API, sync, push or deployment.

## Test-first record

The requested TDD skill was absent from the local catalog and workspace. Hermes skill access reported that interactive approval was unavailable. The following slices used unittest directly. Unless specified, each run used `python3 -m unittest discover -s tests`.

| Slice | Red | Green |
| --- | --- | --- |
| Offline validation | 2 guard failures on legacy curl, which never ran | 2 passed |
| Preflight, writes and verified replay | 2 failures and 8 subtest errors with publishing disabled | 5 passed |
| Uncertain writes and recovery | 3 failures and 11 errors including absent reconciliation status | 19 passed |
| `python3 -m unittest discover -s tests -p test_examples.py` | Missing accumulation draft and old example deck rejected | 2 passed |
| Markup, templates, deck case, HTTP status and locking | 8 failures on markup, template and case handling | 26 passed |
| `python3 -m unittest` | 0 discovered before adding the tests package | 27 passed in final tree |
| `python3 -m unittest -k partial` | 1 failure and 1 error for unverified partial results | 2 passed |

Final explicit discovery ran 27 tests in 6.366 seconds, all passing. These checks exited 0.

```bash
bash -n card_creation/add_anki_cards.sh
python3 -m py_compile card_creation/publish.py card_creation/anki_publish.py tests/test_cli.py tests/test_examples.py
git diff --check
card_creation/add_anki_cards.sh card_creation/accumulation.json
```

Preview counted seven. No arguments returned JSON `invalid_arguments` and exit 1. Also checked local Markdown links, JSON blocks, SVG XML and the archived responses (34 correct, four incorrect, two skipped).

## Limits for parent review

The sandbox denied both IPv4 socket creation and Unix socket binding. The loopback test escalation returned “approval request failed”. The tests used real subprocesses and HTTP requests/responses through the same `BaseHTTPRequestHandler` over private pipes, adapting only the test client's transport. HTTP disconnects, provider errors and lost replies were exercised. Actual TCP connection and socket timeout behavior remain unverified. Run the same suite on the Mac for its default ephemeral `127.0.0.1` HTTP server.

Basic only, one template, restricted HTML and no media publishing. Replay uses local receipts. Partial results are checked by position only when the full slot count and distinct valid IDs allow it. No rollback. Collection overlap, actual Anki configuration, phone/desktop screenshots and light/dark rendering remain human checks. No live collection was inspected.

## Changed paths

- Root — `.gitignore`, `AGENT.md`, `INSTRUCTIONS.md`, `CARD_STANDARD.md`, `README.md`, `IMPLEMENTATION_NOTES.md`.
- `card_creation/` — `add_anki_cards.sh`, `publish.py`, `anki_publish.py`, `accumulation.json`, `signed-area.svg`, `anki-card-creation-guide.md`, `anki-card-example-usage.md`, `anki-card-prompt.md`.
- `pattern_creation/` — `PROMPT.md`, `README.md`, `session-001.md`.
- `tests/` — `__init__.py`, `test_cli.py`, `test_examples.py`.
