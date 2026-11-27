#!/usr/bin/env python3
"""Render paper summary to a standalone, offline file://-compatible HTML page.

All CSS/JS is inline; paper images and PDF are local relative paths. No network
or web server is required. This is read-only and never includes private notes.
"""
import argparse
import hashlib
import json
from html import escape
from pathlib import Path
import re
import unicodedata
from urllib.parse import quote

import fitz
import yaml
from research_profiles import registry, assignments, display_assignments, display_labels
from markdown_it import MarkdownIt
from markdown_it.token import Token


def idify(text, counter):
    label = re.sub(r'[^a-z0-9\uac00-\ud7a3]+', '-', text.casefold()).strip('-')
    return f'section-{counter}-{label[:40]}'


FIGURE_PREFIX = r'Fig(?:ure|\.)?\s+'
FIGURE_ID = r'(\d+|[IVXLCDM]+)'


def figure_sources(figures):
    """Index only unambiguous, numbered original extracts by their Markdown URL."""
    sources = {}
    for figure in figures:
        path = figure.get('path')
        if not path:
            continue
        key = quote(path)
        if key in sources:
            sources[key] = None
            continue
        sources[key] = None
        if figure.get('kind') != 'original_extract':
            continue
        label = re.match(FIGURE_PREFIX + FIGURE_ID + r'(?=$|[\s:.])', figure.get('label') or '', re.I)
        loc = re.fullmatch(r'(?:' + FIGURE_PREFIX + FIGURE_ID + r',\s*)?PDF\s+p\.\s*([1-9]\d{0,4})(?:,\s*§[^,]+)?',
                           figure.get('locator') or '', re.I)
        if label and loc and (not loc[1] or loc[1].upper() == label[1].upper()):
            sources[key] = (label[1], loc[2])
    return sources


def claim_sources(paper, summary, tokens):
    """Select only author-marked paragraph endings in this revision of the summary."""
    path = paper / 'claim-evidence.json'
    if not path.is_file() or path.is_symlink():
        return []
    try:
        spec = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return []
    digest = hashlib.sha256(summary.encode('utf-8')).hexdigest()
    if not isinstance(spec, dict) or spec.get('summary_sha256') != digest or not isinstance(spec.get('links'), list):
        return []
    paragraphs = [t for prev, t in zip(tokens, tokens[1:])
                  if prev.type == 'paragraph_open' and t.type == 'inline']
    result = []
    for entry in spec['links']:
        if not isinstance(entry, dict):
            continue
        end, label, quote_text = (entry.get(k) for k in ('ends_with', 'label', 'quote'))
        page = entry.get('page')
        if not all(isinstance(x, str) and x.strip() for x in (end, label, quote_text)) or type(page) is not int or page < 1:
            continue
        matches = [t for t in paragraphs if t.content.rstrip().endswith(end)]
        if len(matches) == 1:
            result.append((matches[0], label, page, quote_text))
    return result


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).split())


def link_evidence(tokens, paper, pdf_name, figures, claims=()):
    """Link explicit locators to verified captions on physical PDF pages."""
    if not pdf_name or Path(pdf_name).is_absolute():
        return
    root = paper.resolve()
    pdf = (root / pdf_name).resolve()
    if not pdf.is_relative_to(root) or pdf.suffix.lower() != '.pdf' or not pdf.is_file():
        return
    locator = re.compile(r'(Table (?:\d+|[IVXLCDM]+)) \(p\.\s*([1-9]\d{0,4})\)', re.I)
    candidates = []
    for i, token in enumerate(tokens):
        if (token.type != 'table_open' or i < 3 or
                [t.type for t in tokens[i-3:i]] != ['paragraph_open', 'inline', 'paragraph_close']):
            continue
        matches = [m.groups() for child in tokens[i-2].children or []
                   if child.type == 'code_inline' and (m := locator.fullmatch(child.content))]
        if len(matches) == 1:
            candidates.append((i, *matches[0]))
    sources = figure_sources(figures)
    images = []
    for token in tokens:
        children = token.children or []
        in_link = False
        for j, child in enumerate(children):
            if child.type in ('link_open', 'link_close'):
                in_link = child.type == 'link_open'
            elif child.type == 'image' and not in_link and (source := sources.get(child.attrGet('src'))):
                images.append((children, j, *source))
    if not candidates and not images and not claims:
        return
    try:
        with fitz.open(pdf) as doc:
            pages = {}
            def page_text(page):
                page = int(page)
                if doc.needs_pass or not 1 <= page <= len(doc):
                    return ''
                if page not in pages:
                    pages[page] = doc[page-1].get_text()
                return pages[page]

            pdf_url = quote(pdf.relative_to(root).as_posix())
            def verified_url(caption, page):
                # Require a caption, not just a passing mention elsewhere on this page.
                if re.search(r'^\s*' + caption + r'\s*[:.](?:\s|$)', page_text(page), re.I | re.M):
                    return pdf_url + '#page=' + page
                return None

            for paragraph, label, page, snippet in claims:
                needle = normalized(snippet)
                if not needle or needle not in normalized(page_text(page)):
                    continue
                space, title = Token('text', '', 0), Token('text', '', 0)
                space.content, title.content = ' ', f'Source: {label} · p.{page}'
                anchor = Token('link_open', 'a', 1)
                anchor.attrs.update(href=f'{pdf_url}#page={page}', target='_blank', rel='noopener',
                                    **{'class': 'claim-source', 'title': 'Open local PDF in a new tab'})
                paragraph.children.extend([space, anchor, title, Token('link_close', 'a', -1)])

            for children, j, number, page in reversed(images):
                url = verified_url(FIGURE_PREFIX + re.escape(number), page)
                if url:
                    title = f'Source: Fig. {number} · p.{page}'
                    anchor = Token('link_open', 'a', 1)
                    anchor.attrs.update(href=url, target='_blank', rel='noopener', title=title,
                                        **{'class': 'figure-source', 'aria-label': title + ' (PDF in new tab)'})
                    caption = Token('text', '', 0)
                    caption.content = title + ' ↗'
                    children[j:j+1] = [anchor, children[j], caption, Token('link_close', 'a', -1)]
            for i, label, page in reversed(candidates):
                url = verified_url(re.escape(label), page)
                if not url:
                    continue
                link = Token('html_block', '', 0)
                link.content = (f'<p class="table-source"><a href="{escape(url, quote=True)}" '
                                f'target="_blank" rel="noopener" title="Open local PDF in a new tab">'
                                f'Source: {escape(label)} · p.{page}</a></p>\n')
                tokens.insert(i, link)
    except (RuntimeError, ValueError, OSError):
        return  # Missing/unreadable evidence must not prevent reading the summary.


def translate_classification(tokens, renderer, refs):
    """Translate classification list labels/values in the rendered copy only."""
    labels = {
        "승인 프로필": "Approved Profiles", "AI 연구 영역 / 주제": "AI Areas / Topics",
        "AI 아키텍처": "AI Architectures", "AI 학습·추론 방법": "AI Learning / Inference Methods",
        "학문 분야": "Disciplines", "연구 주제": "Topics", "연구 방법": "Methods",
        "연구 유형": "Study Types", "기능 영역": "Functional Areas", "기능 / 토픽": "Fields / Topics",
        "세부 토픽": "Topics", "접근법 / 환경 / 센서": "Paradigms / Environments / Modalities",
        "분류 후보": "Classification Candidates", "미등록 토픽 후보": "Unregistered Topic Candidates",
    }
    aliases = display_labels(refs)
    profile_names = {key: spec["label"] for key, spec in registry(refs).items()}
    active = False
    for previous, token in zip(tokens, tokens[1:]):
        if previous.type == "heading_open" and previous.tag == "h2":
            active = token.content.startswith("Atlas 분류와 연결 후보") or token.content.startswith("Atlas Classification")
            if active:
                token.content = "Atlas Classification and Relationship Candidates"
                token.children = renderer.parseInline(token.content)[0].children
        if active and token.type == "inline":
            match = re.match(r"^\*\*(.+?):\*\*", token.content)
            if match and match[1] in labels:
                text = token.content.replace(match[1], labels[match[1]], 1)
                # Only the classification value portion is translated.
                for old, new in sorted(aliases.items(), key=lambda item: -len(item[0])):
                    text = text.replace(old, new)
                for key, name in profile_names.items():
                    text = text.replace(f"`{key}`", name)
                token.content = text
                token.children = renderer.parseInline(text)[0].children


def create_html(paper):
    meta = yaml.safe_load((paper / 'metadata.yaml').read_text(encoding='utf-8'))
    md_source = (paper / meta['files']['summary']).read_text(encoding='utf-8')
    renderer = MarkdownIt('commonmark', {'html': False, 'linkify': False}).enable('table')
    tokens = renderer.parse(md_source)
    link_evidence(tokens, paper, meta['files']['pdf'], meta['figures'], claim_sources(paper, md_source, tokens))
    translate_classification(tokens, renderer, Path(__file__).resolve().parents[1] / "references")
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
    pdf_link = (f'<a class="link-button" href="{esc(link)}" target="_blank" rel="noopener">Open source PDF <span>↗</span></a>'
                if link else '<span class="pill muted">PDF not retained</span>')
    profiles = registry(Path(__file__).resolve().parents[1] / "references")
    groups = display_assignments(assignments(meta, profiles), Path(__file__).resolve().parents[1] / "references")
    tags = [tag for key, values in groups.items() for tag in
            [profiles[key]["label"], *[profiles[key]["axes"][axis].get("terms", {}).get(v, v)
                                      for axis, terms in values.items() for v in terms]]]
    tags_html = ''.join(f'<span class="pill">{esc(tag)}</span>' for tag in tags[:11])
    profile_details = '<details class="profile-details"><summary>Profile details</summary><ul>' + ''.join(
        f'<li>{esc(profiles[key]["label"])} · <code>{esc(key)}</code></li>' for key in groups) + '</ul></details>'

    toc_html = ''.join(f'<a href="#{esc(id_)}" class="toc-link">{esc(label)}</a>' for label,id_ in menu)
    status = esc(meta['analysis']['status'])
    source_access = 'Full text' if meta['source']['access']=='full_text' else 'Abstract only'
    rights = esc(meta['source']['rights_status'])
    figures = meta['figures']
    figure_note = (f'{len(figures)} figure records · verify rights before redistribution'
                   if figures else 'No extracted figures · see source pages')
    # Escape user-controlled content at all HTML template injection points; Markdown is html=False.
    result=f'''<!doctype html>
<html lang="en">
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
.article .table-source{{margin:12px 0 0;font-size:13px}}.table-source a{{font-weight:650;text-underline-offset:3px}}.article .table-source+.table-wrap{{margin-top:6px}}
.article .figure-source{{font-size:13px;font-weight:650;text-underline-offset:3px}}.article .figure-source img{{margin-bottom:4px}}
.article .claim-source{{display:inline-block;font-size:.88em;text-underline-offset:3px}}
</style></head><body>
<header><div class="top"><div class="logo">PAPER INTELLIGENCE<span style="color:#a0b6c7"> / RESEARCH ATLAS</span></div><div class="trace">OFFLINE VIEW · local file · read only</div></div></header>
<div class="hero"><div class="eyebrow">Research paper / {esc(bib['year'])}</div><h1>{esc(bib['title'])}</h1>
<p class="subtitle">{esc(', '.join(bib['authors']))}</p>
<div class="tagline">{tags_html}</div><div class="action-row">{pdf_link}<span class="trace">{esc(source_access)} · {status} · rights: {rights}</span></div>{profile_details}</div>
<div class="layout"><aside class="sidebar"><div class="toc-title">Contents</div>{toc_html}</aside>
<main class="article" lang="ko">{content}</main></div>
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
