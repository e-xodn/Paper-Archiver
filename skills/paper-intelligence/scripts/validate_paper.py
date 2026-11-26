#!/usr/bin/env python3
"""Validate structured paper files for v0.8 Research Atlas contract, offline.

Schema and taxonomy checks are deterministic. They do not establish that
research claims, rights or figure identity are factually correct.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from PIL import Image
from research_profiles import SCHEMAS, assignments, registry

SKILL_ROOT = Path(__file__).resolve().parent.parent
RENDERED_HEADINGS = [
    '한눈에 보는 요약', '연구 문제', '핵심 아이디어와 기여',
    '기존 연구 대비 차별점', '모델 구조와 Figure', '연구 한계',
    '후속 연구 과제', '학습·실험 확인 위치', 'Atlas 분류와 연결 후보',
    '출처 및 검토 정보'
]


def safe_relative(base, path):
    """Reject traversal, absolute and symlink escapes."""
    if not isinstance(path, str) or not path or path.startswith('/') or '\\' in path:
        raise ValueError(f'Invalid relative path: {path!r}')
    for component in Path(path).parts:
        if component in ('.', '..'):
            raise ValueError(f'Path traversal: {path!r}')
    resolved_base = base.resolve()
    resolved = (base / path).resolve(strict=False)
    if resolved != resolved_base and resolved_base not in resolved.parents:
        raise ValueError(f'Path escapes paper directory: {path!r}')
    return resolved


def run(args):
    errors, warnings = [], []
    paper = args.paper.resolve()
    meta_path = paper / 'metadata.yaml'
    if not meta_path.is_file():
        raise ValueError('Missing metadata.yaml')
    metadata = yaml.safe_load(meta_path.read_text(encoding='utf-8'))
    refs = SKILL_ROOT / 'references'
    version = metadata.get("schema_version") if isinstance(metadata, dict) else None
    if not isinstance(version,str) or version not in SCHEMAS:
        return [f"Unsupported metadata version: {version}"], []
    schema = json.loads((refs / SCHEMAS[version]).read_text(encoding='utf-8'))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for e in sorted(validator.iter_errors(metadata), key=lambda x: str(x.path)):
        errors.append(f'SCHEMA {".".join(map(str,e.absolute_path))}: {e.message}')
    if errors:
        return errors, warnings

    classif = metadata['classification']
    try:
        profiles = registry(refs)
        groups = assignments(metadata, profiles)
        if not any(g.get(profiles[k]["topic_axis"]) for k, g in groups.items()):
            warnings.append("No assigned topics yet")
    except ValueError as exc:
        errors.append(str(exc))
    if classif['review_status'] == 'proposed':
        warnings.append('Classification is proposed, not human reviewed')
    if metadata['analysis']['status'] == 'draft':
        warnings.append('Paper analysis is still a draft')
    if metadata['source']['rights_status'] != 'permitted':
        warnings.append('Rights are not confirmed: internal review may continue; apply organizational license/access rules before redistributing original PDF/Figure')
    if (paper / 'notes.md').exists():
        warnings.append('Local notes.md found: do NOT copy it into shared bundles')

    review_path = paper / 'review.yaml'
    if review_path.is_file():
        try:
            review = yaml.safe_load(review_path.read_text(encoding='utf-8'))
            review_schema = json.loads((refs / 'review.schema.json').read_text(encoding='utf-8'))
            review_validator = Draft202012Validator(review_schema, format_checker=FormatChecker())
            for e in sorted(review_validator.iter_errors(review), key=lambda x: str(x.path)):
                errors.append(f'REVIEW SCHEMA {".".join(map(str,e.absolute_path))}: {e.message}')
            if review.get('paper_id') != metadata['paper_id']:
                errors.append('REVIEW PAPER ID differs from metadata.paper_id')
            if metadata['analysis']['status'] == 'reviewed':
                if review.get('content_review', {}).get('status') != 'approved':
                    errors.append('REVIEWED analysis requires approved content review')
                if review.get('classification_review', {}).get('status') != 'approved':
                    errors.append('REVIEWED analysis requires approved classification review')
                if review.get('open_issues'):
                    errors.append('REVIEWED analysis cannot have open review issues')
        except Exception as exc:
            errors.append(f'INVALID REVIEW FILE: {exc}')
    elif metadata['analysis']['status'] in ('reviewed', 'published'):
        warnings.append('Reviewed/published metadata has no review.yaml audit record')

    paths = [metadata['files'][x] for x in ('summary','preview','pdf','team_notes')
             if metadata['files'][x] is not None]
    paths += [figure['path'] for figure in metadata['figures']]
    for rel in paths:
        try:
            target = safe_relative(paper, rel)
            if not target.is_file():
                errors.append(f'MISSING FILE: {rel}')
        except Exception as e:
            errors.append(f'INVALID PATH: {rel!r}: {e}')
    if metadata['files']['team_notes'] and Path(metadata['files']['team_notes']).name == 'notes.md':
        errors.append('Personal notes.md must never be submitted as team_notes')

    pdfrel = metadata['files']['pdf']
    if pdfrel:
        pdf = safe_relative(paper, pdfrel)
        if pdf.is_file():
            actual_hash = hashlib.sha256(pdf.read_bytes()).hexdigest()
            if actual_hash != metadata['source']['pdf_sha256']:
                errors.append('PDF SHA256 mismatch')
    elif metadata['source']['access'] == 'full_text':
        warnings.append('Full text source marked but no PDF stored; verify provenance')

    headings = ''
    summary = safe_relative(paper, metadata['files']['summary'])
    if summary.is_file():
        headings = summary.read_text(encoding='utf-8')
        required = RENDERED_HEADINGS if version == "0.2.0" else [
            h for h in RENDERED_HEADINGS if h not in ("모델 구조와 Figure", "학습·실험 확인 위치")
        ] + ["연구 접근과 근거", "핵심 결과와 해석"]
        for head in required:
            if not re.search(r'^##\s+' + re.escape(head), headings, re.MULTILINE):
                errors.append(f'MISSING HEADING: {head}')
        if re.search(r'\{[^\n]{2,80}\}', headings):
            errors.append('SUMMARY PLACEHOLDERS NOT REPLACED')
        if 'notes.md' in headings or 'team_notes.md' in headings:
            warnings.append('Summary mentions notes; verify no personal notes disclosed')

    for fig in metadata['figures']:
        rel = fig['path']
        path = safe_relative(paper, rel)
        if path.is_file():
            try:
                with Image.open(path) as im:
                    im.verify()
                with Image.open(path) as im:
                    if im.width < 300 or im.height < 100:
                        warnings.append(f'LOW RESOLUTION FIGURE: {rel}')
            except Exception as exc:
                errors.append(f'IMAGE CORRUPT: {rel}: {exc}')
        if fig['kind'] == 'original_extract' and fig['rights_status'] != 'permitted':
            warnings.append(f'Figure {fig["label"]} original rights not cleared; local test only')

    relations_file = args.relations or paper / 'relations.jsonl'
    if relations_file.is_file():
        relation_schema = json.loads((refs / 'relations.schema.json').read_text(encoding='utf-8'))
        relation_validator = Draft202012Validator(relation_schema, format_checker=FormatChecker())
        for i, raw in enumerate(relations_file.read_text(encoding='utf-8').splitlines(), 1):
            if not raw.strip():
                continue
            try:
                edge = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f'INVALID JSONL LINE {i}: {exc}')
                continue
            for e in relation_validator.iter_errors(edge):
                errors.append(f'RELATION {i}: {e.message}')
            if edge['source_node'].startswith('paper:') and edge['source_node'] != 'paper:'+metadata['paper_id']:
                warnings.append(f'RELATION {i}: source paper ID differs from record')

    # Not a factual checker; it can only enforce machine-checkable conventions.
    return errors, warnings


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--paper', type=Path, required=True)
    p.add_argument('--relations', type=Path)
    args=p.parse_args()
    try:
        errors, warnings=run(args)
    except Exception as e:
        print(f'FAIL: {e}', file=sys.stderr)
        sys.exit(1)
    for warning in warnings:
        print('WARN:', warning)
    for error in errors:
        print('ERROR:', error, file=sys.stderr)
    if errors:
        print(f'FAIL: {len(errors)} error(s), {len(warnings)} warning(s)')
        sys.exit(1)
    print(f'PASS: structured validation ({len(warnings)} warning(s))')
    print('NOTE: claims, figure identity, copyrights, user approval and SFTP publication were NOT validated.')


if __name__=='__main__':
    main()
