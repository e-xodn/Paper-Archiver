#!/usr/bin/env python3
"""Build one searchable, offline HTML catalog from papers/*/metadata.yaml."""
import argparse
import html
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate_paper  # noqa: E402
from research_profiles import assignments, registry, display_assignments


def load_review(paper, paper_id):
    path = paper / "review.yaml"
    if not path.is_file():
        return {"content": "pending", "classification": "pending", "open_issues": 0}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if data.get("paper_id") != paper_id:
            raise ValueError("paper_id mismatch")
        return {
            "content": data.get("content_review", {}).get("status", "pending"),
            "classification": data.get("classification_review", {}).get("status", "pending"),
            "open_issues": len(data.get("open_issues", [])),
        }
    except Exception as exc:
        return {"content": "invalid", "classification": "invalid", "open_issues": 1,
                "error": str(exc)}


def record(paper):
    metadata = yaml.safe_load((paper / "metadata.yaml").read_text(encoding="utf-8"))
    errors, warnings = validate_paper.run(SimpleNamespace(paper=paper, relations=None))
    rights_warnings = [warning for warning in warnings if
                       warning.startswith("Rights are not confirmed") or
                       (warning.startswith("Figure ") and "rights" in warning.lower())]
    workflow_warnings = [warning for warning in warnings if warning not in rights_warnings]
    bibliography = metadata["bibliography"]
    classification = metadata["classification"]
    profiles = registry(ROOT / "references")
    groups = display_assignments(assignments(metadata, profiles), ROOT / "references")
    dimensions = {"profile": "Classification Profile"}
    facet_values = {"profile": list(groups)}
    names = {"profile": {k: profiles[k]["label"] for k in groups}}
    badges = []
    for key, values in groups.items():
        spec = profiles[key]
        for axis, definition in spec["axes"].items():
            dim = key + "/" + axis
            dimensions[dim] = spec["label"] + " · " + definition["label"]
            facet_values[dim] = values.get(axis, [])
            names[dim] = {v: definition.get("terms", {}).get(v, v) for v in facet_values[dim]}
            if axis == spec["topic_axis"]:
                badges.extend(names[dim].values())
    identifiers = bibliography.get("identifiers", {})
    files = metadata["files"]
    return {
        "paper_id": metadata["paper_id"],
        "folder": paper.name,
        "title": bibliography["title"],
        "authors": bibliography["authors"],
        "year": bibliography["year"],
        "venue": bibliography.get("venue") or "Unknown",
        "arxiv_id": identifiers.get("arxiv_id"),
        "doi": identifiers.get("doi"),
        "dimensions": dimensions, "facet_values": facet_values, "names": names,
        "badges": badges, "topic_candidates": classification["topic_candidates"],
        "analysis_status": metadata["analysis"]["status"],
        "classification_status": classification["review_status"],
        "rights_status": metadata["source"]["rights_status"],
        "updated_at": metadata["revision"]["updated_at"],
        "has_figure": bool(metadata["figures"]),
        "has_relations": (paper / "relations.jsonl").is_file() and bool((paper / "relations.jsonl").read_text(encoding="utf-8").strip()),
        "preview": f"papers/{paper.name}/{files['preview']}",
        "pdf": f"papers/{paper.name}/{files['pdf']}" if files.get("pdf") else None,
        "warnings": warnings,
        "workflow_warnings": workflow_warnings,
        "rights_warnings": rights_warnings,
        "errors": errors,
        "review": load_review(paper, metadata["paper_id"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    papers_dir = repo / "papers"
    if not papers_dir.is_dir():
        raise ValueError(f"Missing papers directory: {papers_dir}")
    records, load_errors = [], []
    for metadata_path in sorted(papers_dir.glob("*/metadata.yaml")):
        try:
            records.append(record(metadata_path.parent))
        except Exception as exc:
            load_errors.append({"folder": metadata_path.parent.name, "error": str(exc)})
    records.sort(key=lambda item: (-item["year"], item["title"].casefold()))
    payload = json.dumps({"papers": records, "load_errors": load_errors}, ensure_ascii=False).replace("<", "\\u003c")
    output = (args.output or repo / "catalog.html").resolve()
    if output != repo and repo not in output.parents:
        raise ValueError("Output must remain inside repository")
    output.write_text(render(payload, len(records)), encoding="utf-8")
    print(f"Created: {output} ({len(records)} papers, {len(load_errors)} load errors)")


def render(payload, count):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Research Paper Catalog</title>
<style>
:root{{--bg:#f4f6f8;--panel:#fff;--ink:#17202a;--muted:#64748b;--line:#d9e0e7;--brand:#145c53;--brand2:#0e7490;--warn:#9a6700;--bad:#b42318}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Noto Sans KR",sans-serif}}
.wrap{{width:min(1760px,calc(100vw - 32px));margin:auto;padding:28px 0 60px}} h1{{font-size:29px;margin:0}} .lead{{color:var(--muted);margin:5px 0 22px}}
.stats{{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));gap:10px;margin-bottom:16px}} .stat{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px}} .stat b{{display:block;font-size:22px}} .stat span{{color:var(--muted)}}
.tools{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:15px;position:sticky;top:8px;z-index:3;box-shadow:0 3px 14px #2233440d}}
.row{{display:grid;grid-template-columns:2fr repeat(4,1fr);gap:10px}} input:not([type=checkbox]),select{{width:100%;border:1px solid var(--line);border-radius:9px;padding:9px;background:white;color:var(--ink)}}
.checks{{display:grid;grid-template-columns:1fr 2.2fr 1fr 1.7fr 1fr 1fr;gap:8px;margin-top:10px;align-items:start}} details{{border:1px solid var(--line);border-radius:9px;background:#fafbfc;min-width:0;overflow:hidden}} summary{{padding:7px 10px;cursor:pointer;font-weight:600}} .options{{padding:0 10px 8px;max-height:220px;overflow-y:auto;overflow-x:hidden}} .options label{{display:grid;grid-template-columns:16px minmax(0,1fr);align-items:start;gap:7px;white-space:normal;overflow-wrap:anywhere;padding:3px 0}} .options input[type=checkbox]{{width:16px;height:16px;margin:2px 0 0;padding:0}}
.quick{{display:flex;gap:7px;flex-wrap:wrap;margin-top:10px}} button{{border:1px solid var(--line);border-radius:999px;background:white;padding:6px 10px;cursor:pointer}} button.active{{background:var(--brand);border-color:var(--brand);color:white}}
.result{{margin:18px 1px 8px;color:var(--muted)}} .grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:17px;display:flex;flex-direction:column;gap:10px}} .card h2{{font-size:18px;line-height:1.35;margin:0}} .meta{{color:var(--muted)}}
.tags{{display:flex;gap:5px;flex-wrap:wrap}} .tag{{font-size:12px;border-radius:999px;padding:3px 8px;background:#e8f2f0;color:#134e4a}} .tag.gray{{background:#eef1f4;color:#52606d}} .tag.warn{{background:#fff3cd;color:#7a5200}} .tag.bad{{background:#fee4e2;color:var(--bad)}}
.actions{{margin-top:auto;display:flex;gap:8px}} .actions a{{text-decoration:none;color:white;background:var(--brand);border-radius:8px;padding:7px 10px}} .actions a.secondary{{background:var(--brand2)}}
.empty{{background:white;border:1px dashed var(--line);padding:30px;text-align:center;border-radius:12px;color:var(--muted)}} .load-error{{color:var(--bad)}}
@media(max-width:1200px){{.checks{{grid-template-columns:repeat(3,minmax(0,1fr))}}}} @media(max-width:900px){{.wrap{{width:min(100% - 20px,1760px)}}.stats{{grid-template-columns:repeat(2,1fr)}}.row{{grid-template-columns:1fr 1fr}}.checks{{grid-template-columns:repeat(2,minmax(0,1fr))}}.grid{{grid-template-columns:1fr}}}} @media(max-width:520px){{.row,.checks{{grid-template-columns:1fr}}}}
</style></head><body><main class="wrap">
<h1>Research Paper Catalog</h1><p class="lead">Offline index from metadata.yaml · {count} papers loaded</p>
<section class="stats" id="stats"></section>
<section class="tools"><div class="row">
<input id="search" placeholder="Search title, authors, paper ID, arXiv">
<select id="year"><option value="">All years</option></select><select id="venue"><option value="">All venues</option></select>
<select id="analysis"><option value="">All analysis states</option></select><select id="rights"><option value="">All source-sharing states</option></select>
</div><div class="checks" id="checks"></div><div class="quick">
<button data-quick="all" class="active">All</button><button data-quick="needs-review">Needs review</button><button data-quick="classification">Classification review needed</button><button data-quick="warning">Validation warnings</button>
</div></section>
<div class="result" id="result"></div><section class="grid" id="grid"></section><section id="errors"></section>
</main><script type="application/json" id="data">{payload}</script>
<script>
const data=JSON.parse(document.getElementById('data').textContent), papers=data.papers; let quick='all';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
const unique=k=>[...new Set(papers.flatMap(p=>Array.isArray(p[k])?p[k]:[p[k]]).filter(Boolean))].sort((a,b)=>String(a).localeCompare(String(b),'en'));
function fillSelect(id,values){{const e=document.getElementById(id); values.forEach(v=>e.insertAdjacentHTML('beforeend',`<option value="${{esc(v)}}">${{esc(v)}}</option>`));}}
fillSelect('year',unique('year').sort((a,b)=>b-a)); fillSelect('venue',unique('venue')); fillSelect('analysis',unique('analysis_status')); fillSelect('rights',unique('rights_status'));
const dimensions=Object.entries(Object.assign({{}},...papers.map(p=>p.dimensions)));
const names=Object.create(null);
for(const p of papers) for(const [dim,terms] of Object.entries(p.names)) Object.assign(names[dim]??=Object.create(null),terms);
document.getElementById('checks').innerHTML=dimensions.map(([k,label])=>`<details><summary>${{esc(label)}}</summary><div class="options">${{Object.entries(names[k]).sort(([a],[b])=>a.localeCompare(b)).map(([v,name])=>`<label><input type="checkbox" data-dim="${{esc(k)}}" value="${{esc(v)}}"> ${{esc(name)}}</label>`).join('')||'No terms'}}</div></details>`).join('');
function selected(dim){{return [...document.querySelectorAll('input[data-dim]:checked')].filter(e=>e.dataset.dim===dim).map(e=>e.value)}}
function needsReview(p){{return p.analysis_status==='draft'||p.review.content!=='approved'||p.review.classification!=='approved'||p.review.open_issues>0}}
function passesQuick(p){{if(quick==='needs-review')return needsReview(p);if(quick==='classification')return p.classification_status!=='reviewed';if(quick==='warning')return p.workflow_warnings.length||p.errors.length;return true}}
function render(){{const q=document.getElementById('search').value.trim().toLowerCase(), year=document.getElementById('year').value, venue=document.getElementById('venue').value, analysis=document.getElementById('analysis').value, rights=document.getElementById('rights').value;
const shown=papers.filter(p=>{{const hay=[p.title,p.paper_id,p.arxiv_id,...p.authors].join(' ').toLowerCase();if(q&&!hay.includes(q))return false;if(year&&String(p.year)!==year)return false;if(venue&&p.venue!==venue)return false;if(analysis&&p.analysis_status!==analysis)return false;if(rights&&p.rights_status!==rights)return false;if(!passesQuick(p))return false;return dimensions.every(([k])=>{{const s=selected(k);return !s.length||s.every(v=>(p.facet_values[k]||[]).includes(v))}})}});
document.getElementById('result').textContent=`${{shown.length}} shown / total  ${{papers.length}} papers`;
document.getElementById('grid').innerHTML=shown.length?shown.map(card).join(''):'<div class="empty">No matching papers.</div>';}}
function card(p){{const status=(p.errors.length?`<span class="tag bad">Validation errors ${{p.errors.length}}</span>`:p.workflow_warnings.length?`<span class="tag warn">Validation warnings ${{p.workflow_warnings.length}}</span>`:'<span class="tag">Structure validated</span>');const review=needsReview(p)?'<span class="tag warn">Needs review</span>':'<span class="tag">Human reviewed</span>';
return `<article class="card"><div class="tags"><span class="tag gray">${{esc(p.year)}}</span><span class="tag gray">${{esc(p.venue)}}</span>${{status}}${{review}}<span class="tag gray" title="Informational source-sharing status; does not block local content review.">Source sharing: ${{esc(p.rights_status)}}</span></div><h2>${{esc(p.title)}}</h2><div class="meta">${{esc(p.authors.join(', '))}}<br>${{esc(p.paper_id)}}${{p.arxiv_id?' · arXiv '+esc(p.arxiv_id):''}}</div><div class="tags">${{[...p.facet_values.profile.map(k=>p.names.profile[k]),...p.badges].map(x=>`<span class="tag">${{esc(x)}}</span>`).join('')}}</div><details class="profile-details"><summary>Profile details</summary><ul>${{p.facet_values.profile.map(k=>`<li>${{esc(p.names.profile[k])}} · <code>${{esc(k)}}</code></li>`).join('')}}</ul></details><div class="actions"><a href="${{esc(p.preview)}}">Open preview</a>${{p.pdf?`<a class="secondary" href="${{esc(p.pdf)}}">Open PDF</a>`:''}}</div></article>`}}
document.getElementById('stats').innerHTML=[['All',papers.length],['Needs review',papers.filter(needsReview).length],['Reviewed',papers.filter(p=>!needsReview(p)).length],['Classification review needed',papers.filter(p=>p.classification_status!=='reviewed').length],['Validation errors',papers.filter(p=>p.errors.length).length]].map(([l,n])=>`<div class="stat"><b>${{n}}</b><span>${{l}}</span></div>`).join('');
document.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',render));document.querySelectorAll('[data-quick]').forEach(b=>b.addEventListener('click',()=>{{quick=b.dataset.quick;document.querySelectorAll('[data-quick]').forEach(x=>x.classList.toggle('active',x===b));render()}}));
if(data.load_errors.length)document.getElementById('errors').innerHTML='<h2>Load errors</h2>'+data.load_errors.map(x=>`<p class="load-error">${{esc(x.folder)}}: ${{esc(x.error)}}</p>`).join('');render();
</script></body></html>'''


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
