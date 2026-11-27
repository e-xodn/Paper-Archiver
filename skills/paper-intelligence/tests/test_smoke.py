#!/usr/bin/env python3
"""Offline self-test of scripts, figure-absent fallback, duplicate and bad data."""
import json
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz
import yaml

ROOT=Path(__file__).resolve().parent.parent


def test_figure_links():
    sys.path.insert(0, str(ROOT/'scripts'))
    from build_preview import link_evidence
    from markdown_it import MarkdownIt

    class ImageLinks(HTMLParser):
        def __init__(self):
            super().__init__()
            self.href = None
            self.targets = []

        def handle_starttag(self, tag, attrs):
            if tag == 'a':
                assert self.href is None, 'nested image link'
                self.href = dict(attrs)['href']
            if tag == 'img':
                self.targets.append(self.href)

        def handle_endtag(self, tag):
            if tag == 'a':
                self.href = None

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        pdf = 'source paper.pdf'
        with fitz.open() as doc:
            doc.new_page().insert_text((36, 72), 'See Figure 2 in the results.')
            doc.new_page().insert_text((36, 72), 'Figure 2: Overview')
            doc.save(root/pdf)
        image = '![diagram](figures/test.png)'
        original = dict(path='figures/test.png', label='Fig. 2', kind='original_extract', locator='Figure 2, PDF p.2')
        def targets(figures, source=image, name=pdf):
            md = MarkdownIt()
            tokens = md.parse(source)
            link_evidence(tokens, root, name, figures)
            parsed = ImageLinks()
            parsed.feed(md.renderer.render(tokens, md.options, {}))
            return parsed.targets
        assert targets([original]) == ['source%20paper.pdf#page=2']
        assert targets([dict(original, locator='PDF p.2')]) == ['source%20paper.pdf#page=2']
        assert targets([original], f'[{image}](elsewhere.html)') == ['elsewhere.html']
        for change in [dict(locator='PDF p.1'), dict(locator='Fig. 3, PDF p.2'),
                       dict(locator='PDF p.3'), dict(kind='redrawn'), dict(path='other.png')]:
            assert targets([dict(original, **change)]) == [None]
        assert targets([original, original]) == [None]
        assert targets([original], name='missing.pdf') == [None]


def test_claim_links():
    sys.path.insert(0, str(ROOT/'scripts'))
    from build_preview import claim_sources, link_evidence
    from markdown_it import MarkdownIt

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with fitz.open() as doc:
            doc.new_page().insert_text((36, 72), 'Unrelated introduction')
            doc.new_page().insert_text((36, 72), 'Assume strictly positive density.')
            doc.save(root/'source.pdf')
        summary = 'General discussion.\n\nThe key **conclusion**.\n'
        spec = dict(ends_with='**conclusion**.', label='Assumption', page=2, quote='strictly positive density.')
        def render(source=summary, entry=spec, ref=summary):
            md = MarkdownIt()
            tokens = md.parse(source)
            (root/'claim-evidence.json').write_text(json.dumps(dict(
                summary_sha256=hashlib.sha256(ref.encode()).hexdigest(), links=[entry])))
            link_evidence(tokens, root, 'source.pdf', [], claim_sources(root, source, tokens))
            return md.renderer.render(tokens, md.options, {})
        html = render()
        assert html.count('class="claim-source"') == 1 and 'href="source.pdf#page=2"' in html
        assert '<p>General discussion.</p>' in html
        for entry in [dict(spec, page=1), dict(spec, page=99), dict(spec, quote='absent text')]:
            assert '#page=' not in render(entry=entry)
        assert '#page=' not in render(source=summary+'Changed.')
        repeated = summary + '\n' + summary
        assert '#page=' not in render(source=repeated, ref=repeated)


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
        page.insert_text((40,120),'Table I: Controlled comparison')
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
                        'Source: `Table I (p.1)`', '',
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
        assert 'href="paper.pdf#page=1"' in text and 'Source: Table I · p.1' in text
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
        summary_path = paper/'summary.md'
        data['files']['summary']='summary.md'
        (paper/'metadata.yaml').write_text(yaml.safe_dump(data), encoding='utf-8')
        source = summary_path.read_text()
        for locator in ['Table I (p.2)', 'Table II (p.1)']:
            summary_path.write_text(source.replace('Table I (p.1)', locator))
            command('build_preview.py','--paper',paper)
            preview = (paper/'preview.html').read_text()
            assert locator in preview and '#page=' not in preview
    print('PASS: bootstrap, review approvals, catalog, duplicate protection, offline HTML, missing figure, private notes isolation, invalid taxonomy/hash/path rejection')


if __name__ == '__main__':
    test_figure_links()
    test_claim_links()
    test()
