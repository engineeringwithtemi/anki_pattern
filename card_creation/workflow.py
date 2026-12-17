"""One locked job store for local rendering, review, target planning and receipts."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

if __package__:
    from . import checked, render, rich
    from .anki_publish import Failure, Incomplete, connect, require, save, sync_dir, unique_object
    from .intake import private_dir
else:
    import checked
    import render
    import rich
    from anki_publish import Failure, Incomplete, connect, require, save, sync_dir, unique_object
    from intake import private_dir


def read(path):
    return json.loads(rich.private_bytes(path), object_pairs_hook=unique_object)


def artifacts(folder):
    return {str(path.relative_to(folder)): rich.sha(rich.private_bytes(path))
            for path in folder.rglob("*") if path.is_file() and path != folder / "plan.json"}


def compile_batch(job, manifest, ids):
    require(ids and len(ids) == len(set(ids)), "invalid_selection")
    index = {d["id"]: d for d in manifest["drafts"] if "id" in d}
    require(all(i in index for i in ids), "unknown_draft")
    drafts = [index[i] for i in ids]
    media = {}
    notes = [rich.compile_note(job, d, media) for d in drafts]
    updates = [n["noteId"] for n in notes if n["action"] == "update"]
    require(len(updates) == len(set(updates)), "duplicate_update")
    fronts = [next(iter(n["fields"].values())) for n in notes]
    require(len(set(fronts)) == len(fronts), "duplicate_front")
    return notes, drafts, media


def preview(job, folder, manifest, args):
    notes, drafts, media = compile_batch(job, manifest, args.select)
    target = None
    if args.profile:
        target = checked.plan_target(connect(args.port), notes, args.profile, media)
    else:
        require(all(n["action"] == "create" for n in notes), "update_requires_target_profile")
    temp = Path(tempfile.mkdtemp(dir=folder))
    try:
        report = render.render(temp, notes, drafts, media, target)
        plan = dict(schema=1, job=job.name, source=manifest["fingerprint"], deckName=checked.DECK,
                    sourceName=manifest["source"], provenance=manifest.get("provenance"),
                    manifest=rich.fingerprint(manifest), selection=args.select, notes=notes,
                    target=target, media={k: rich.sha(v) for k, v in media.items()},
                    report=report, artifacts=artifacts(temp))
        render.validate_report(temp, plan)
        token = rich.fingerprint(plan)
        dest = folder / token
        if dest.exists():
            private_dir(dest)
            require(read(dest / "plan.json") == plan and artifacts(dest) == plan["artifacts"],
                    "preview_modified")
        else:
            (temp / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf8")
            os.rename(temp, dest)
            sync_dir(folder)
        return dict(phase="preview", token=token, directory=str(dest), targetChecked=bool(target),
                    cards=sum(len(n["ordinals"]) for n in notes), screenshots=len(report["results"]))
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def reviewed_plan(job, manifest, folder, token):
    preview_dir = folder / token
    private_dir(preview_dir)
    plan = read(preview_dir / "plan.json")
    require(rich.fingerprint(plan) == token and plan["schema"] == 1 and plan["job"] == job.name
            and plan["deckName"] == checked.DECK and rich.fingerprint(manifest) == plan["manifest"],
            "stale_preview")
    require(artifacts(preview_dir) == plan["artifacts"], "changed_render")
    render.validate_report(preview_dir, plan)
    notes, _, media = compile_batch(job, manifest, plan["selection"])
    for item, planned in zip(notes, plan["notes"], strict=True):
        if item["action"] == "update":
            item["tags"] = planned["before"]["tags"]
            for k in ("before", "diff", "originalMedia"):
                item[k] = planned[k]
        require(item == planned, "changed_format")
    require({k: rich.sha(v) for k, v in media.items()} == plan["media"], "changed_media")
    return plan, media


def evidence_valid(data, token, ids):
    require(isinstance(data, dict) and set(data) == {"token", "reviewer", "observations"}
            and data["token"] == token and rich.plain(data["reviewer"])
            and isinstance(data["observations"], dict) and set(data["observations"]) == set(ids),
            "invalid_review")
    for observation in data["observations"].values():
        require(isinstance(observation, dict) and set(observation) == {"source", "overlap", "visual"}
                and all(rich.plain(v) for v in observation.values()), "missing_review_observations")


def operate(args, job, manifest):
    if args.cmd == "media":
        require(args.file.is_file() and args.file.stat().st_size <= 5_000_000, "invalid_image")
        data = args.file.read_bytes()
        name = rich.png_name(data)
        path = job / name
        if path.exists():
            require(rich.private_bytes(path) == data, "changed_image")
        else:
            with tempfile.NamedTemporaryFile(dir=job, delete=False) as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            os.replace(output.name, path)
            sync_dir(job)
        return dict(name=name, sha256=rich.sha(data))
    require(1 <= getattr(args, "port", 8765) <= 65535, "invalid_port")
    if args.cmd == "preflight":
        notes, _, _ = compile_batch(job, manifest, args.select)
        target, exists = checked.target_info(connect(args.port), notes, args.profile)
        return dict(phase="read_only", version=target["version"], models=list(target["models"]),
                    stagingExists=exists)
    folder = job / "previews"
    if args.cmd == "preview":
        private_dir(folder, True)
        return preview(job, folder, manifest, args)
    token = args.token
    require(re.fullmatch("[0-9a-f]{64}", token), "invalid_token")
    receipts = job.parent.parent / "checked-receipts"
    if args.cmd == "reconcile":
        private_dir(receipts)
        require(checked.receipt(receipts / (token + ".json"))["plan"]["job"] == job.name,
                "wrong_job")
        return checked.execute(connect(args.port), receipts, token, reconcile=True)
    private_dir(folder)
    plan, media = reviewed_plan(job, manifest, folder, token)
    coverage = {r["ref"]: r["disposition"] for r in manifest["coverage"]}
    require("unreviewed" not in coverage.values() and all(
        coverage[ref] == "covered" for d in manifest["drafts"] if d.get("id") in plan["selection"]
        for ref in d["source_refs"]), "coverage_incomplete")
    review_path = folder / (token + ".review.json")
    if args.cmd == "review":
        observations = read(args.file)
        evidence_valid(observations, token, plan["selection"])
        review = read(review_path) if review_path.exists() else {}
        if review.get("evidence") != observations:
            require(not (receipts / (token + ".json")).exists(), "attempt_already_recorded")
            review = dict(evidence=observations, at=datetime.now(timezone.utc).isoformat())
            save(review_path, review, "reviewed")
        return dict(phase="reviewed", token=token, authorizationDigest=rich.fingerprint(review))
    require(args.cmd == "publish" and plan["target"], "target_preview_required")
    require(review_path.is_file(), "missing_review")
    review = read(review_path)
    require(review.get("phase") == "reviewed", "invalid_review")
    evidence_valid(review["evidence"], token, plan["selection"])
    require(args.authorize == rich.fingerprint(review), "review_authorization_mismatch")
    updates = any(item["action"] == "update" for item in plan["notes"])
    require(args.authorize_updates == updates, "explicit_update_authorization_required")
    private_dir(receipts, True)
    return checked.execute(connect(args.port), receipts, token, plan, media, review,
                           sync_port=args.sync_port)


def run(args, job, manifest):
    try:
        result = operate(args, job, manifest)
        result.setdefault("ok", True)
        return result
    except Failure as exc:
        return dict(ok=False, error=str(exc), reconciliationNeeded=isinstance(exc, Incomplete))
    except ImportError:
        return dict(ok=False, error="missing_rich_dependency")
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError):
        return dict(ok=False, error="invalid_or_unavailable_artifact",
                    reconciliationNeeded=args.cmd in ("publish", "reconcile"))
    except Exception:
        # Third-party exceptions can contain source text or host paths.
        return dict(ok=False, error="integration_failed",
                    reconciliationNeeded=args.cmd in ("publish", "reconcile"))
