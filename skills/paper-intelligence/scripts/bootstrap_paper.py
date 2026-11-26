#!/usr/bin/env python3
"""Create a safe local paper workspace, never altering an existing paper record.

The agent, not this deterministic utility, must read the paper and verify facts.
"""
import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import shutil

import fitz
import yaml
from research_profiles import DEFAULT, registry


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace('+00:00', 'Z')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--repo", type=Path, required=True, help="Workspace root containing papers/")
    parser.add_argument("--paper-id", required=True, help="Immutable ID, e.g. p-arxiv-2509-11964")
    parser.add_argument("--title", required=True)
    parser.add_argument("--author", action="append", required=True, dest="authors")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--arxiv-id", default=None)
    parser.add_argument("--doi", default=None)
    parser.add_argument("--url", default=None)
    parser.add_argument("--venue", default=None)
    parser.add_argument("--origin", choices=("user_pdf", "arxiv", "openalex", "other"), default="user_pdf")
    parser.add_argument("--profile", action="append", help="Versioned profile key; repeat for interdisciplinary work")
    parser.add_argument("--legacy", action="store_true", help="Write the original autonomous-driving 0.2.0 format")
    args = parser.parse_args()
    keys = args.profile or [DEFAULT]
    available = registry(Path(__file__).resolve().parents[1] / "references")
    if (args.legacy and args.profile) or any(k not in available for k in keys):
        parser.error("Use --legacy alone, or choose --profile from: " + ", ".join(available))

    if not re.fullmatch(r'p-[a-z0-9][a-z0-9-]{5,63}', args.paper_id):
        parser.error("Invalid paper ID")
    pdf = args.pdf.resolve(strict=True)
    if pdf.suffix.lower() != '.pdf':
        parser.error('Input is not a PDF')
    with fitz.open(pdf) as document:
        if not document.page_count:
            parser.error('PDF contains no pages')
    output = args.repo / 'papers' / args.paper_id
    if output.exists():
        parser.error(f'Paper already exists; never overwrite: {output}')
    output.mkdir(parents=True)
    (output / 'figures').mkdir()
    shutil.copy2(pdf, output / 'paper.pdf')
    sha256 = hashlib.sha256(pdf.read_bytes()).hexdigest()
    now = utcnow()
    metadata = {
        'schema_version': '0.2.0', 'paper_id': args.paper_id,
        'bibliography': {
            'title': args.title, 'authors': args.authors, 'year': args.year,
            'venue': args.venue, 'url': args.url,
            'identifiers': {'doi': args.doi, 'arxiv_id': args.arxiv_id}
        },
        'classification': {
            'fields': ['perception'], 'topics': [], 'environments': ['unknown'],
            'methods': [], 'paradigms': ['unknown'], 'modalities': ['unknown'],
            'topic_candidates': [], 'review_status': 'proposed'
        },
        'source': {
            'origin': args.origin, 'access': 'full_text', 'retrieved_at': now,
            'pdf_sha256': sha256, 'rights_status': 'unknown',
            'rights_note': 'Review license and redistribution rights before team publication.'
        },
        'analysis': {
            'language': 'ko', 'terminology_policy': 'ko_with_english_terms',
            'status': 'draft', 'skill_version': '0.1.0',
            'model_id': None, 'analyzed_at': now,
            'training_reference': None, 'experiment_reference': None
        },
        'files': {'summary': 'summary.md', 'preview': 'preview.html',
                  'pdf': 'paper.pdf', 'team_notes': None},
        'figures': [],
        'revision': {'number': 1, 'parent': None, 'updated_at': now}
    }
    if not args.legacy:
        metadata["schema_version"] = "0.3.0"
        metadata["analysis"]["skill_version"] = "0.3.0"
        metadata["classification"] = {"profiles": {k: {} for k in keys},
                                      "topic_candidates": [], "review_status": "proposed"}
    (output / 'metadata.yaml').write_text(
        yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False, width=95),
        encoding='utf-8'
    )
    template = Path(__file__).resolve().parent.parent / 'assets' / 'summary_template.md'
    shutil.copy2(template if args.legacy else template.with_name('research_summary.md'), output / 'summary.md')
    print(f'Created: {output}')
    print('Next: analyze the PDF, replace placeholders in summary.md, classify metadata.yaml, and extract verified figures.')


if __name__ == '__main__':
    main()
