#!/usr/bin/env python3
"""Create and update auditable human-review state for one paper record."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parent.parent


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def load_paper(paper):
    paper = paper.resolve(strict=True)
    meta_path = paper / "metadata.yaml"
    if not meta_path.is_file():
        raise ValueError("Missing metadata.yaml")
    return paper, meta_path, yaml.safe_load(meta_path.read_text(encoding="utf-8"))


def canonical_hash(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def content_fingerprint(paper, metadata):
    summary = (paper / metadata["files"]["summary"]).read_text(encoding="utf-8")
    value = {
        "summary": summary,
        "bibliography": metadata["bibliography"],
        "source": metadata["source"],
        "figures": metadata["figures"],
        "training_reference": metadata["analysis"]["training_reference"],
        "experiment_reference": metadata["analysis"]["experiment_reference"],
    }
    return canonical_hash(value)


def classification_fingerprint(metadata):
    value = dict(metadata["classification"])
    value.pop("review_status", None)
    return canonical_hash(value)


def blank_check():
    return {"status": "pending", "reviewed_at": None, "reviewer": None, "fingerprint": None}


def load_or_init(paper, metadata, reviewer):
    path = paper / "review.yaml"
    if path.exists():
        review = yaml.safe_load(path.read_text(encoding="utf-8"))
        if review.get("paper_id") != metadata["paper_id"]:
            raise ValueError("review.yaml paper_id differs from metadata.yaml")
        return path, review, False
    stamp = now()
    review = {
        "review_version": "1.0.0",
        "paper_id": metadata["paper_id"],
        "content_review": blank_check(),
        "classification_review": blank_check(),
        "open_issues": [],
        "history": [{"action": "review_started", "target": "record", "at": stamp,
                     "reviewer": reviewer, "note": None}],
    }
    return path, review, True


def save_yaml(path, data):
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")


def history(review, action, target, reviewer, note=None):
    review["history"].append({"action": action, "target": target, "at": now(),
                              "reviewer": reviewer, "note": note})


def validate_structured(paper):
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_paper.py"), "--paper", str(paper)],
        text=True, capture_output=True,
    )
    if proc.returncode:
        raise ValueError("Structured validation failed; fix the record before final review:\n" + proc.stdout + proc.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path, required=True)
    parser.add_argument("--reviewer", required=True, help="Human reviewer name or stable local identifier")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("init")
    changes = sub.add_parser("request-changes")
    changes.add_argument("--target", choices=("content", "classification"), required=True)
    changes.add_argument("--note", required=True)
    resolved = sub.add_parser("resolve-issue")
    resolved.add_argument("--note", required=True, help="Exact open issue text to resolve after human confirmation")
    approve = sub.add_parser("approve")
    approve.add_argument("--target", choices=("content", "classification"), required=True)
    sub.add_parser("finalize")
    args = parser.parse_args()

    paper, meta_path, metadata = load_paper(args.paper)
    review_path, review, created = load_or_init(paper, metadata, args.reviewer)

    if args.action == "init":
        save_yaml(review_path, review)
        print(("Created" if created else "Exists") + f": {review_path}")
        return

    if args.action == "request-changes":
        key = args.target + "_review"
        review[key] = blank_check()
        review[key]["status"] = "changes_requested"
        if args.note not in review["open_issues"]:
            review["open_issues"].append(args.note)
        history(review, "changes_requested", args.target, args.reviewer, args.note)
        metadata["analysis"]["status"] = "draft"
        if args.target == "classification":
            metadata["classification"]["review_status"] = "proposed"
        metadata["revision"]["updated_at"] = now()
        save_yaml(meta_path, metadata)
        save_yaml(review_path, review)
        print(f"Recorded requested {args.target} changes; paper remains draft")
        return

    if args.action == "resolve-issue":
        if args.note not in review["open_issues"]:
            raise ValueError("No matching open issue; use the exact text from review.yaml")
        review["open_issues"].remove(args.note)
        history(review, "issue_resolved", "record", args.reviewer, args.note)
        save_yaml(review_path, review)
        print("Resolved one review issue")
        return

    if args.action == "approve":
        stamp = now()
        key = args.target + "_review"
        fingerprint = (content_fingerprint(paper, metadata) if args.target == "content"
                       else classification_fingerprint(metadata))
        review[key] = {"status": "approved", "reviewed_at": stamp,
                       "reviewer": args.reviewer, "fingerprint": fingerprint}
        action = "content_approved" if args.target == "content" else "classification_approved"
        history(review, action, args.target, args.reviewer)
        save_yaml(review_path, review)
        print(f"Approved: {args.target}")
        return

    validate_structured(paper)
    for target in ("content", "classification"):
        check = review[target + "_review"]
        if check["status"] != "approved":
            raise ValueError(f"Cannot finalize: {target} is not approved")
        actual = (content_fingerprint(paper, metadata) if target == "content"
                  else classification_fingerprint(metadata))
        if actual != check["fingerprint"]:
            raise ValueError(f"Cannot finalize: {target} changed after approval; approve it again")
    if review["open_issues"]:
        raise ValueError("Cannot finalize with open issues; resolve or edit review.yaml after human confirmation")
    metadata["analysis"]["status"] = "reviewed"
    metadata["classification"]["review_status"] = "reviewed"
    metadata["revision"]["updated_at"] = now()
    history(review, "review_finalized", "record", args.reviewer)
    save_yaml(meta_path, metadata)
    save_yaml(review_path, review)
    print("Finalized: analysis reviewed; classification reviewed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
