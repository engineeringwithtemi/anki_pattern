# Instructions for study agents

Read [CARD_STANDARD.md](CARD_STANDARD.md) first. Use the [agent playbook](skills/anki-pattern/SKILL.md) for source-linked drafting, rendering and checked staging. Follow the user's requested scope and keep the following actions separate.

- **Generate or grade practice** using [the practice prompt](pattern_creation/PROMPT.md). Use authorized sources, distinguish guesses and skips, and explain why each method applies. Keep results private and outside Anki scheduling.
- **Draft cards** using [the drafting guide](card_creation/anki-card-creation-guide.md). Compare the collection and pending drafts, report unresolved checks, and give the owner a reviewable local batch. Never infer publication permission from a request for practice, edits to a draft or an acknowledgement.
- **Publish new notes** only for a specifically authorized batch using [the checked command](README.md). Only AI Staging is eligible. The command must verify publication and normal AnkiWeb sync. Preserve the receipt, report unfinished sync and leave phone arrival unverified. The legacy Basic wrapper cannot finish this workflow.
- **Repair existing notes** only under separate authorization and the standard's private ledger and return rules. Use an explicit update plan, original-deck ledger and separate staging approval.

Respect Git approval boundaries. Keep private materials out of Git and obtain explicit approval before staging, committing or pushing. Tests use loopback doubles and opt-in disposable native collections.
