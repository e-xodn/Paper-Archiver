#!/usr/bin/env python3
"""Offline self-test of scripts, figure-absent fallback, duplicate and bad data."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz
import yaml

ROOT=Path(__file__).resolve().parent.parent


def command(*args, expect_ok=True):
    p=subprocess.run([sys.executable, str(ROOT / 'scripts' / args[0]), *map(str,args[1:])],
                     capture_output=True, text=True)
    if expect_ok and p.returncode:
        raise AssertionError(f'{args[0]} failed:\n{p.stdout}\n{p.stderr}')
    if not expect_ok and p.returncode == 0:
        raise AssertionError(f'{args[0]} unexpectedly succeeded')
    return p


def test():
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        pdf=t/'synthetic.pdf'
        doc=fitz.open()
        page=doc.new_page(width=400,height=500)
        page.insert_text((40,90),'Synthetic source for pipeline validation')
        doc.save(pdf)
        doc.close()
        args=['--legacy','--pdf',pdf,'--repo',t,'--paper-id','p-synthetic0001',
              '--title','Synthetic Contract Test', '--author','Test Author','--year','2026']
        command('bootstrap_paper.py',*args)
        command('bootstrap_paper.py',*args,expect_ok=False)
        paper=t/'papers'/'p-synthetic0001'
        summary=['# Synthetic Contract Test','']
        headers=['한눈에 보는 요약','연구 문제','핵심 아이디어와 기여','기존 연구 대비 차별점',
                 '모델 구조와 Figure','연구 한계','후속 연구 과제',
                 '학습·실험 확인 위치','Atlas 분류와 연결 후보','출처 및 검토 정보']
        for h in headers:
            summary.extend(['## '+h,'[원문 확인] Local synthetic test.', ''])
        summary.extend(['## 핵심 결과와 해석',
                        '> **핵심 해석:** Controlled comparison.', '',
                        '| Method | Score ↑ |', '|---|---:|',
                        '| Baseline | 1.0 |', '| Proposed | **2.0** |', ''])
        (paper/'summary.md').write_text('\n'.join(summary),encoding='utf-8')
        command('build_preview.py','--paper',paper)
        command('manage_review.py','--paper',paper,'--reviewer','Test Reviewer','init')
        command('manage_review.py','--paper',paper,'--reviewer','Test Reviewer','approve','--target','content')
        command('manage_review.py','--paper',paper,'--reviewer','Test Reviewer','approve','--target','classification')
        command('manage_review.py','--paper',paper,'--reviewer','Test Reviewer','finalize')
        review=yaml.safe_load((paper/'review.yaml').read_text(encoding='utf-8'))
        assert review['content_review']['status']=='approved'
        finalized=yaml.safe_load((paper/'metadata.yaml').read_text(encoding='utf-8'))
        assert finalized['analysis']['status']=='reviewed'
        command('build_catalog.py','--repo',t)
        catalog=(t/'catalog.html').read_text(encoding='utf-8')
        assert 'Synthetic Contract Test' in catalog and 'Research Paper Catalog' in catalog
        ok=command('validate_paper.py','--paper',paper)
        assert 'PASS:' in ok.stdout and 'WARN:' in ok.stdout
        text=(paper/'preview.html').read_text(encoding='utf-8')
        assert '<h2 ' in text and 'file://' not in text and '<script src=' not in text
        assert '<div class="table-wrap"><table>' in text and 'Score ↑</th>' in text
        assert '<img ' not in text # figure-absent papers must not show fabricated images
        (paper/'notes.md').write_text('PRIVATE MEMO DO NOT PUBLISH',encoding='utf-8')
        command('build_preview.py','--paper',paper)
        assert 'PRIVATE MEMO DO NOT PUBLISH' not in (paper/'preview.html').read_text(encoding='utf-8')
        data=yaml.safe_load((paper/'metadata.yaml').read_text(encoding='utf-8'))
        data['analysis']['status']='draft'
        data['classification']['review_status']='proposed'
        data['classification']['topics']=['perception.terrain.invalid_topic']
        (paper/'metadata.yaml').write_text(yaml.safe_dump(data,allow_unicode=True), encoding='utf-8')
        bad=command('validate_paper.py','--paper',paper,expect_ok=False)
        assert 'Unknown controlled term' in bad.stdout+bad.stderr
        data['classification']['topics']=[]
        data['source']['pdf_sha256']='0'*64
        (paper/'metadata.yaml').write_text(yaml.safe_dump(data,allow_unicode=True), encoding='utf-8')
        bad=command('validate_paper.py','--paper',paper,expect_ok=False)
        assert 'SHA256 mismatch' in bad.stdout+bad.stderr
        data['source']['pdf_sha256']= '0'*64
        data['files']['summary']='../../outside.md'
        (paper/'metadata.yaml').write_text(yaml.safe_dump(data,allow_unicode=True), encoding='utf-8')
        bad=command('validate_paper.py','--paper',paper,expect_ok=False)
        assert 'SCHEMA' in bad.stdout+bad.stderr
    print('PASS: bootstrap, review approvals, catalog, duplicate protection, offline HTML, missing figure, private notes isolation, invalid taxonomy/hash/path rejection')


if __name__ == '__main__':
    test()
