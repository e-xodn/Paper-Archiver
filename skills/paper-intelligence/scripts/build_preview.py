#!/usr/bin/env python3
"""Render paper summary to a standalone, offline file://-compatible HTML page.

All CSS/JS is inline; paper images and PDF are local relative paths. No network
or web server is required. This is read-only and never includes private notes.
"""
import argparse
from datetime import datetime
from html import escape
from pathlib import Path
import re

import yaml
from research_profiles import registry, assignments
from markdown_it import MarkdownIt


def idify(text, counter):
    label = re.sub(r'[^a-z0-9\uac00-\ud7a3]+', '-', text.casefold()).strip('-')
    return f'section-{counter}-{label[:40]}'


def create_html(paper):
    meta = yaml.safe_load((paper / 'metadata.yaml').read_text(encoding='utf-8'))
    md_source = (paper / meta['files']['summary']).read_text(encoding='utf-8')
    renderer = MarkdownIt('commonmark', {'html': False, 'linkify': False}).enable('table')
    tokens = renderer.parse(md_source)
    menu = []
    count = 0
    for i, tok in enumerate(tokens):
        if tok.type == 'heading_open' and tok.tag == 'h2':
            count += 1
            name = tokens[i+1].content
            id_ = idify(name, count)
            tok.attrSet('id', id_)
            menu.append((name, id_))
    content = renderer.renderer.render(tokens, renderer.options, {})
    # Keep wide research tables readable without allowing raw HTML in summaries.
    content = re.sub(
        r'<table>(.*?)</table>',
        r'<div class="table-wrap"><table>\1</table></div>',
        content,
        flags=re.DOTALL,
    )
    esc = lambda v: escape(str(v), quote=True)
    bib = meta['bibliography']
    link = meta['files']['pdf']
    pdf_link = (f'<a class="link-button" href="{esc(link)}" target="_blank" rel="noopener">PDF 원문 보기 <span>↗</span></a>'
                if link else '<span class="pill muted">PDF 미보관</span>')
    profiles = registry(Path(__file__).resolve().parents[1] / "references")
    groups = assignments(meta, profiles)
    tags = [tag for key, values in groups.items() for tag in
            [profiles[key]["label"], *[profiles[key]["axes"][axis].get("terms", {}).get(v, v)
                                      for axis, terms in values.items() for v in terms]]]
    tags_html = ''.join(f'<span class="pill">{esc(tag)}</span>' for tag in tags[:11])
    toc_html = ''.join(f'<a href="#{esc(id_)}" class="toc-link">{esc(label)}</a>' for label,id_ in menu)
    status = esc(meta['analysis']['status'])
    source_access = '원문 전체' if meta['source']['access']=='full_text' else '초록만'
    rights = esc(meta['source']['rights_status'])
    figures = meta['figures']
    figure_note = (f'{len(figures)}개 Figure 기록 · 권리 확인 전 외부 재배포 금지'
                   if figures else '추출된 Figure 없음 · 원문 페이지 참조')
    # Escape user-controlled content at all HTML template injection points; Markdown is html=False.
    result=f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{esc(bib['title'])} · Paper Intelligence</title>
<style>
:root{{--ink:#122338;--soft:#526273;--border:#dbe5ed;--nav:#f2f6fa;--accent:#174f77;--bg:#f8fafc;--card:#fff}}
*{{box-sizing:border-box}} html{{scroll-behavior:smooth}} body{{margin:0;font-family:system-ui,-apple-system,'Malgun Gothic','Segoe UI',sans-serif;background:var(--bg);color:var(--ink);line-height:1.75}}
header{{border-bottom:1px solid var(--border);background:#fff}} .top{{max-width:1280px;margin:auto;padding:15px 35px;display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}}
.logo{{font-size:13px;font-weight:800;letter-spacing:.12em;color:var(--accent)}} .trace{{font-size:12px;color:#667789}} .hero{{max-width:1280px;margin:auto;padding:40px 35px 34px}}
.eyebrow{{color:var(--accent);font-size:12px;font-weight:750;letter-spacing:.15em;text-transform:uppercase}} h1{{font-size:clamp(26px,3vw,38px);line-height:1.28;letter-spacing:-.03em;margin:12px 0 10px;max-width:950px}}
.subtitle{{color:var(--soft);font-size:14px;margin:0 0 18px}} .tagline{{display:flex;gap:7px;flex-wrap:wrap;margin-top:20px}}.pill{{display:inline-block;background:#edf3f7;color:#34546d;border-radius:6px;padding:4px 10px;font-size:11px;font-weight:600}}.muted{{color:#8a9ba7}}
.link-button{{display:inline-flex;gap:12px;align-items:center;background:var(--accent);color:#fff!important;border-radius:8px;padding:8px 16px;text-decoration:none;font-size:12px;font-weight:700}} .action-row{{display:flex;align-items:center;gap:18px;flex-wrap:wrap;margin-top:23px}}
.layout{{display:grid;grid-template-columns:260px minmax(0,1fr);gap:30px;max-width:1280px;margin:0 auto;padding:22px 35px 70px}} .sidebar{{align-self:start;position:sticky;top:15px;background:#fff;border:1px solid var(--border);border-radius:12px;padding:22px 14px}}
.toc-title{{padding:0 10px 12px;font-size:11px;text-transform:uppercase;letter-spacing:.14em;color:#7b8b99;font-weight:800}} .toc-link{{font-size:12px;display:block;padding:9px 10px;color:#50657a;text-decoration:none;border-radius:6px;line-height:1.4}}.toc-link:hover{{background:#edf5fa;color:#174f77}}
.article{{min-width:0;background:white;border:1px solid var(--border);border-radius:14px;padding:30px clamp(22px,4vw,58px);box-shadow:0 10px 35px #1c45620a}}.article h1{{display:none}} .article h2{{scroll-margin-top:25px;font-size:21px;line-height:1.42;padding-top:28px;margin:30px 0 16px;border-top:1px solid var(--border);color:#102f49}} .article h2:first-of-type{{border-top:0;margin-top:0}} .article h2+ p{{font-size:15px;line-height:1.82;color:#29465d}} .article h3{{font-size:15px;color:#174f77;margin:20px 0 0;padding:12px 15px;background:#edf5f8;border:1px solid #d8e8ef;border-radius:9px 9px 0 0}} .article h3+ p{{margin-top:0;padding:14px 16px;border:1px solid #d8e8ef;border-top:0;border-radius:0 0 9px 9px;background:#fbfdfe}}
.article p,.article li{{font-size:14px;line-height:1.85}} .article ul{{padding-left:0;display:grid;gap:9px;list-style:none}} .article ul>li{{position:relative;padding:11px 14px 11px 31px;background:#fbfcfd;border:1px solid #e4ebf0;border-radius:8px}} .article ul>li::before{{content:'•';position:absolute;left:14px;color:#26799d;font-weight:900}} .article blockquote{{margin:0 0 24px;background:#eaf4f8;border-left:4px solid #16739c;border-radius:0 9px 9px 0;padding:11px 17px;color:#29465d}} .article blockquote p{{margin:3px 0}}
.article img{{display:block;max-width:100%;height:auto;margin:17px auto;background:#fff;border-radius:8px;border:1px solid #e5eaf0}}.article code{{font-size:.88em;background:#f1f5f8;padding:2px 4px;border-radius:4px;overflow-wrap:anywhere}}
.article a{{color:#165d85;overflow-wrap:anywhere}} .article strong{{color:#133a58}}.table-wrap{{width:100%;overflow-x:auto;border:1px solid var(--border);border-radius:10px;margin:18px 0 22px}}.article table{{border-collapse:collapse;width:100%;min-width:680px;font-size:12px;white-space:nowrap}}.article th,.article td{{border-right:1px solid #dbe5ed;border-bottom:1px solid #dbe5ed;padding:8px 10px;text-align:right}}.article th:first-child,.article td:first-child{{text-align:left;position:sticky;left:0;background:#fff;font-weight:700}}.article thead th{{background:#edf4f8;color:#173f5c;font-weight:750}}.article tbody tr:nth-child(even) td{{background:#f8fafc}}.article tbody tr:nth-child(even) td:first-child{{background:#f8fafc}}.article tr:last-child td{{border-bottom:0}}.article th:last-child,.article td:last-child{{border-right:0}} .foot{{font-size:11px;color:#7c8c9a;max-width:1280px;margin:0 auto;padding:12px 35px 36px}}
@media(max-width:830px){{.layout{{grid-template-columns:1fr;padding:10px 14px 50px}}.sidebar{{position:static}}.hero{{padding:28px 18px}}.top{{padding:12px 18px}}.article{{padding:18px 20px}}}}
@media print{{.sidebar,.link-button{{display:none}}body{{background:#fff}}.layout{{display:block}}.article{{border:0;box-shadow:none}}}}
</style></head><body>
<header><div class="top"><div class="logo">PAPER INTELLIGENCE<span style="color:#a0b6c7"> / RESEARCH ATLAS</span></div><div class="trace">OFFLINE VIEW · local file · read only</div></div></header>
<div class="hero"><div class="eyebrow">Research paper / {esc(bib['year'])}</div><h1>{esc(bib['title'])}</h1>
<p class="subtitle">{esc(', '.join(bib['authors']))}</p>
<div class="tagline">{tags_html}</div><div class="action-row">{pdf_link}<span class="trace">{esc(source_access)} · {status} · rights: {rights}</span></div></div>
<div class="layout"><aside class="sidebar"><div class="toc-title">Contents</div>{toc_html}</aside>
<main class="article">{content}</main></div>
<div class="foot">{esc(meta['paper_id'])} · schema {esc(meta['schema_version'])} · {esc(figure_note)} · Generated locally. For research review, not peer verification.</div>
</body></html>'''
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--paper', type=Path, required=True)
    args=p.parse_args()
    target=args.paper/'preview.html'
    target.write_text(create_html(args.paper), encoding='utf-8')
    print(f'Created offline HTML: {target}')


if __name__=='__main__':
    main()
