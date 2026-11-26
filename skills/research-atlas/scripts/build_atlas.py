#!/usr/bin/env python3
"""Build a standalone local research atlas from Paper Intelligence records."""
import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from PIL import Image
from research_profiles import SCHEMAS, LEGACY, assignments, registry

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"p-[a-z0-9][a-z0-9-]{5,63}")
FIGURE = re.compile(r"figures/[\w.-]+\.(?:png|jpe?g|webp)", re.ASCII)
AXES = ("fields", "topics", "paradigms", "environments", "modalities", "methods")


def safe_file(base, name):
    path = base / name
    for component in [path, *path.parents]:
        if component.is_symlink():
            raise ValueError("symlink 경로")
    if not path.is_file():
        raise FileNotFoundError
    if path.stat().st_nlink != 1:
        raise ValueError("hardlink 입력")
    return path


class UniqueYAML(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        seen = set()
        for key, _ in node.value:
            value = self.construct_object(key, deep=deep)
            if not isinstance(value, str) or value in seen:
                raise ValueError("YAML 키는 중복 없는 문자열이어야 함")
            seen.add(value)
        return super().construct_mapping(node, deep=deep)


def load_yaml(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueYAML)


def digest(value):
    normalized = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normalized.encode()).hexdigest()


def identifiers(bib):
    ids = bib["identifiers"]
    doi = (ids.get("doi") or "").strip().casefold()
    doi = re.sub(r"^(https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi)
    arxiv = (ids.get("arxiv_id") or "").strip().casefold()
    arxiv = re.sub(r"^(https?://arxiv\.org/(?:abs|pdf)/|arxiv:\s*)", "", arxiv)
    arxiv = re.sub(r"v\d+$", "", arxiv.removesuffix(".pdf"))
    return [(kind, value) for kind, value in (("doi", doi), ("arxiv", arxiv)) if value]


class PreviewCheck(HTMLParser):
    """Allow the passive PI article markup and known same-record links."""
    tags = set("html head meta title style body main header footer section article nav aside div span p h1 h2 h3 h4 h5 h6 ul ol li strong b em i code pre blockquote table thead tbody tr td th hr br a img figure figcaption details summary".split())

    def __init__(self, allowed, bibliography_url=None):
        super().__init__()
        self.allowed = allowed
        self.bibliography_url = bibliography_url
        self.valid = True
        self.style = False

    def handle_starttag(self, tag, attrs):
        self.style = tag == "style"
        if tag not in self.tags:
            self.valid = False
        for key, value in attrs:
            if (key, tag) in {("href", "a"), ("src", "img")}:
                local = value in self.allowed and (tag == "a" or FIGURE.fullmatch(value))
                anchor = tag == "a" and re.fullmatch(r"#[\w-]+", value or "")
                citation = (tag == "a" and value == self.bibliography_url
                            and re.fullmatch(r"https://arxiv\.org/abs/[A-Za-z0-9./-]+", value or ""))
                if not (local or anchor or citation):
                    self.valid = False
            elif key == "style" and re.fullmatch(r"(?:text-align:(?:left|right|center)|color:#[0-9a-fA-F]{6})", value or ""):
                continue
            elif (key, value, tag) in {("target", "_blank", "a"), ("rel", "noopener", "a")}:
                continue
            elif key not in {"lang", "class", "id", "alt", "title", "charset", "name", "content", "width", "height", "colspan", "rowspan", "loading"}:
                self.valid = False

    def handle_endtag(self, tag):
        if tag == "style":
            self.style = False

    def handle_data(self, data):
        if self.style and re.search(r"@|url\s*\(|\\|image-set\s*\(|/\*", re.sub(r"@media\b", "", data), re.I):
            self.valid = False


class Atlas:
    def __init__(self, args):
        self.args = args
        self.repo = args.repo.absolute()
        if ".." in self.repo.parts or any(path.is_symlink() for path in (self.repo, *self.repo.parents)):
            raise ValueError("저장소 경로는 symlink 및 상위 경로 이동을 허용하지 않음")
        self.output = self.repo / ("atlas-draft" if args.include_drafts else
                                   "atlas-share" if args.share else "atlas")
        self.warnings = []
        self.scanned = 0
        refs = args.pi / "references"
        self.schemas = {}
        self.profiles = registry(refs)
        for version, name in SCHEMAS.items():
            self.schemas[version] = Draft202012Validator(json.loads((refs / name).read_text(encoding="utf-8")), format_checker=FormatChecker())
        for kind in ("relations", "review"):
            schema = json.loads((refs / f"{kind}.schema.json").read_text(encoding="utf-8"))
            self.schemas[kind] = Draft202012Validator(schema, format_checker=FormatChecker())


    def warn(self, record, message):
        self.warnings.append({"record": record, "message": message})

    def validate(self, kind, value):
        error = next(self.schemas[kind].iter_errors(value), None)
        if error:
            raise ValueError(f'{kind}: {"/".join(map(str, error.absolute_path)) or "(root)"} [{error.validator}]')

    def eligible(self, folder, m, summary):
        if m["analysis"]["status"] not in ("reviewed", "published") or m["classification"]["review_status"] != "reviewed":
            return False
        try:
            review = load_yaml(safe_file(folder, "review.yaml"))
            self.validate("review", review)
            classification = {k: v for k, v in m["classification"].items() if k != "review_status"}
            content = {k: m[k] for k in ("bibliography", "source", "figures")}
            content.update(summary=summary, training_reference=m["analysis"]["training_reference"],
                           experiment_reference=m["analysis"]["experiment_reference"])
            checks = {"content": content, "classification": classification}
            finalized = [i for i, entry in enumerate(review["history"]) if entry["action"] == "review_finalized"]
            return (summary is not None and review["paper_id"] == m["paper_id"] and not review["open_issues"]
                    and bool(finalized)
                    and all(review[f"{k}_review"]["status"] == "approved"
                            and bool(review[f"{k}_review"]["reviewer"].strip())
                            and review[f"{k}_review"]["reviewed_at"]
                            and review[f"{k}_review"]["fingerprint"] == digest(value)
                            and any(entry["action"] == f"{k}_approved"
                                    and entry["reviewer"] == review[f"{k}_review"]["reviewer"]
                                    and entry["at"] == review[f"{k}_review"]["reviewed_at"]
                                    for entry in review["history"][:finalized[-1]])
                            for k, value in checks.items()))
        except (ValueError, OSError, yaml.YAMLError, AttributeError):
            return False

    def asset(self, folder, name, pattern, label, record):
        status = "not_available" if name is None else "missing"
        if name is not None:
            try:
                if not pattern.fullmatch(name):
                    raise ValueError("허용 경로 아님")
                path = safe_file(folder, name)
                return path, "available"
            except (ValueError, OSError) as exc:
                if isinstance(exc, ValueError):
                    status = "not_available"
        self.warn(record, f"{label}: {status}")
        return None, status

    def normalize(self, folder, expected):
        m = load_yaml(safe_file(folder, "metadata.yaml"))
        version = m.get("schema_version") if isinstance(m, dict) else None
        if not isinstance(version,str) or version not in SCHEMAS or m.get("paper_id") != expected:
            raise ValueError("PI schema version 또는 paper_id 불일치")
        self.validate(version, m)
        c = m["classification"]
        groups = assignments(m, self.profiles)
        path, status = self.asset(folder, m["files"]["summary"], re.compile(r"summary\.md"), "summary", expected)
        summary = path.read_text(encoding="utf-8") if path else None
        approved = self.eligible(folder, m, summary)
        if not approved:
            self.warn(expected, "사람 검토 미확정 또는 fingerprint 불일치")
        sections = {}
        gap = None
        if summary:
            wanted = ("한눈에 보는 요약", "연구 문제", "핵심 아이디어와 기여", "기존 연구 대비 차별점",
                      "연구 한계", "후속 연구 과제", "학습·실험 확인 위치", "연구 접근과 근거", "핵심 결과와 해석")
            parts = re.split(r"^##\s+([^\n]+)\n", summary, flags=re.M)
            for heading, body in zip(parts[1::2], parts[2::2]):
                key = next((label for label in wanted if heading.startswith(label)), None)
                if key:
                    if key == "후속 연구 과제":
                        split = re.split(r"^\*\*Research Gap 후보 \[AI 추론 / 검증 필요\]\*\*\s*$",
                                         body, maxsplit=1, flags=re.M)
                        body = split[0]
                        if len(split) == 2:
                            gap = dict(text=split[1].strip()[:2000], evidence="ai_inferred",
                                       verification="검증 필요", paper_id=expected)
                    sections[key] = body.strip()[:2000]
        return {"paper_id": expected, **{k: m["bibliography"][k] for k in ("title", "authors", "year", "identifiers")},
                "profiles": groups, **{k: groups.get(LEGACY, {}).get(k, []) for k in AXES}, "sections": sections, "gap": gap, "summary_state": status,
                "topic_candidates": c["topic_candidates"], "approved": approved, "analysis": m["analysis"]["status"], "classification": c["review_status"],
                "access": m["source"]["access"], "rights": m["source"]["rights_status"],
                "revision": m["revision"]["number"], "origin": folder.relative_to(self.repo).as_posix(),
                "_meta": m, "_folder": folder}

    def links(self, paper):
        m = paper.pop("_meta")
        folder = paper.pop("_folder")
        record = paper["paper_id"]
        links, allowed = [], set()

        def append(label, path, status, rights=None, caption=None):
            if status == "available" and (self.args.share or rights == "restricted"
                                          or (rights == "unknown" and not self.args.include_drafts)):
                status = "not_available"
                self.warn(record, f"{label}: 링크 제외 (권리 또는 출력 모드)")
            href = None
            if rights == "unknown" and status == "available":
                self.warn(record, f"{label}: 권리 미확인 · 개인 열람 링크")
            if path and status == "available":
                href = quote("../" + path.relative_to(self.repo).as_posix(), safe="/")
                allowed.add(path.relative_to(folder).as_posix())
            links.append(dict(label=label, href=href, state=status, rights=rights, caption=caption))

        path, state = self.asset(folder, m["files"]["pdf"], re.compile(r"paper\.pdf"), "PDF", record)
        if path:
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != m["source"]["pdf_sha256"]:
                    self.warn(record, "PDF 지문 불일치")
                    state = "not_available"
        append("PDF", path, state, paper["rights"])
        for fig in m["figures"]:
            path, state = self.asset(folder, fig["path"], FIGURE, "Figure", record)
            if path and not self.args.share:
                try:
                    with Image.open(path, formats=["PNG", "JPEG", "WEBP"]) as image:
                        image.verify()
                except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
                    state = "not_available"
                    self.warn(record, "Figure: 래스터 이미지 검증 실패")
            append(fig["label"], path, state, fig["rights_status"], fig["caption"])
        path, state = self.asset(folder, m["files"]["preview"], re.compile(r"preview\.html"), "Preview", record)
        if path and not self.args.share:
            check = PreviewCheck(allowed, m["bibliography"].get("url"))
            check.feed(path.read_text(encoding="utf-8"))
            check.close()
            if not check.valid:
                state = "not_available"
                self.warn(record, "Preview: 허용되지 않은 HTML 또는 참조")
        append("PI Preview", path, state, paper["rights"])
        return links

    def papers(self):
        root = self.repo / "papers"
        if root.is_symlink() or not root.is_dir():
            raise ValueError("papers 디렉터리 확인 필요")
        groups = {}
        all_ids = set()
        for folder in sorted(root.iterdir()):
            if not ID.fullmatch(folder.name):
                continue
            all_ids.add(folder.name)
            if folder.is_symlink() or not folder.is_dir():
                self.warn(folder.name, "논문 폴더 접근 거절")
                continue
            revisions = folder / "revisions"
            locations = [folder] if (folder / "metadata.yaml").exists() or not revisions.is_dir() else []
            if revisions.is_symlink():
                self.warn(folder.name, "revision symlink 거절")
            elif revisions.is_dir():
                locations += [r for r in sorted(revisions.iterdir()) if re.fullmatch(r"r\d+", r.name)]
            options = []
            for location in locations:
                self.scanned += 1
                try:
                    paper = self.normalize(location, folder.name)
                    if location != folder and int(location.name[1:]) != paper["revision"]:
                        raise ValueError("revision 번호 불일치")
                    options.append(paper)
                except (ValueError, OSError, yaml.YAMLError, RecursionError) as exc:
                    reason = str(exc) if type(exc) is ValueError else type(exc).__name__
                    self.warn(location.relative_to(self.repo).as_posix(), reason)
            approved = [p for p in options if p["approved"]]
            eligible = options if self.args.include_drafts else approved
            if eligible:
                newest = max(p["revision"] for p in eligible)
                matches = [p for p in eligible if p["revision"] == newest]
                if len(matches) == 1:
                    groups[folder.name] = matches[0]
                else:
                    self.warn(folder.name, "같은 revision의 여러 원본")
        counts = Counter(key for paper in groups.values() for key in identifiers(paper))
        unique = {}
        for key, paper in groups.items():
            if any(counts[identity] > 1 for identity in identifiers(paper)):
                self.warn(key, "중복 DOI/arXiv 충돌")
            else:
                unique[key] = paper
        return unique, all_ids

    def edges(self, papers, all_ids):
        edges, stubs = [], set()
        for key, paper in papers.items():
            folder = paper["_folder"]
            try:
                path = safe_file(folder, "relations.jsonl")
                lines = path.read_text(encoding="utf-8").splitlines()
            except FileNotFoundError:
                continue
            except (ValueError, OSError):
                self.warn(key, "관계 파일 접근 거절")
                continue
            for number, line in enumerate(lines, 1):
                if not line.strip():
                    continue
                try:
                    edge = json.loads(line)
                    self.validate("relations", edge)
                    evidence, review = edge["evidence"], edge["review"]
                    if review["status"] == "rejected" or (review["status"] != "approved" and not self.args.include_drafts):
                        raise ValueError("미승인/거절 관계 제외")
                    if review["status"] == "approved" and not review["reviewer_id"].strip():
                        raise ValueError("검토자 누락")
                    if evidence["paper_id"] and evidence["paper_id"] not in papers:
                        raise ValueError("근거 논문 제외 또는 미수집")
                    if evidence["kind"] == "source_verified" and not evidence["locator"].strip():
                        raise ValueError("원문 locator 누락")
                    if edge["source_node"].startswith("paper:") and edge["source_node"] != f"paper:{key}":
                        raise ValueError("관계 출발 논문 불일치")
                    for endpoint in (edge["source_node"], edge["target_node"]):
                        kind, node = endpoint.split(":", 1)
                        if kind == "paper" and node in all_ids and node not in papers:
                            raise ValueError("비공개 또는 제외 논문 참조")
                    edges.append({**edge, "review": review["status"], "origin": paper["origin"]})
                except (ValueError, RecursionError) as exc:
                    self.warn(key, f"relations:{number}: {exc}")
        counts = Counter(edge["edge_id"] for edge in edges)
        unique = []
        for edge in edges:
            if counts[edge["edge_id"]] != 1:
                self.warn(edge["origin"], "중복 edge_id")
                continue
            unique.append(edge)
            for endpoint in (edge["source_node"], edge["target_node"]):
                if endpoint.startswith("paper:") and endpoint[6:] not in papers:
                    stubs.add(endpoint)
        return unique, sorted(stubs)

    def discovery(self, papers):
        if not self.args.discovery:
            return []
        try:
            data = json.loads(safe_file(self.repo / "discovery", "candidates.json").read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise ValueError
        except (ValueError, OSError):
            self.warn("discovery", "candidates.json 배열 읽기 실패")
            return []
        keys = ("candidate_id", "source", "query", "title", "doi", "arxiv_id", "screening_status")
        used = {key for paper in papers.values() for key in identifiers(paper)}
        seen = set()
        candidates = []
        for item in data:
            if (not isinstance(item, dict)
                    or any(not isinstance(item.get(key), str) or not item[key].strip() for key in keys[:4])
                    or any(item.get(key) is not None and not isinstance(item[key], str) for key in keys[4:])):
                self.warn("discovery", "잘못된 후보 형식")
                continue
            identity = set(identifiers({"identifiers": item}))
            if item["candidate_id"] in seen or identity & used:
                self.warn("discovery", "중복 후보 제외")
                continue
            seen.add(item["candidate_id"])
            used.update(identity)
            candidates.append({k: item.get(k) for k in keys})
        return candidates

    def proposal(self, papers):
        name = getattr(self.args, "proposal", None)
        if not name:
            return None
        if not self.args.include_drafts or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*\.json", name):
            raise ValueError("분류 초안은 draft에서만 proposals/ 아래 JSON 파일명으로 지정")
        data = json.loads(safe_file(self.repo / "proposals", name).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or set(data) != {"profile","topic","papers"}:
            raise ValueError("분류 초안 구조 오류")
        key, topic, rows = data["profile"], data["topic"], data["papers"]
        if not isinstance(key,str) or key not in self.profiles or not isinstance(rows,dict) or not rows:
            raise ValueError("분류 초안 프로필/논문 목록 오류")
        topic_axis = self.profiles[key]["topic_axis"]
        for pid, values in rows.items():
            if pid not in papers or key in papers[pid]["profiles"]:
                raise ValueError(f"초안 대상 누락 또는 기존 프로필 충돌: {pid}")
            c = dict(profiles={key:values}, review_status="proposed", topic_candidates=[])
            schema = self.schemas["0.3.0"].schema["properties"]["classification"]
            if not Draft202012Validator(schema).is_valid(c):
                raise ValueError(f"초안 분류 구조 오류: {pid}")
            assignments(dict(schema_version="0.3.0",classification=c),self.profiles)
            papers[pid]["profiles"] = {**papers[pid]["profiles"],key:values}
            papers[pid]["proposed_profile"] = key
        if not isinstance(topic,str) or not any(topic in v.get(topic_axis,[]) for v in rows.values()):
            raise ValueError("분류 초안 시작 주제 누락")
        return dict(profile=key,topic=topic,count=len(rows))

    def build(self):
        papers, all_ids = self.papers()
        proposal = self.proposal(papers)
        edges, stubs = self.edges(papers, all_ids)
        candidates = self.discovery(papers)
        for paper in papers.values():
            paper["links"] = self.links(paper)
            paper["datasets"] = []
        for edge in edges:
            source = edge["source_node"]
            target = edge["target_node"]
            if edge["relation"] == "evaluated_on" and source.startswith("paper:") and target.startswith("dataset:"):
                dataset = target.removeprefix("dataset:")
                datasets = papers[source.removeprefix("paper:")]["datasets"]
                if dataset not in datasets:
                    datasets.append(dataset)
        model = dict(papers=list(papers.values()), edges=edges, stubs=stubs,
                     candidates=candidates,
                     profiles={k: v for k,v in self.profiles.items() if any(k in p["profiles"] for p in papers.values())},
                     draft=self.args.include_drafts, proposal=proposal)
        if self.output.is_symlink():
            raise ValueError("출력 디렉터리 symlink")
        self.output.mkdir(exist_ok=True)
        template = (ROOT / "assets/atlas.html").read_text(encoding="utf-8")
        embedded = json.dumps(model, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        report = dict(mode=self.output.name, schema="PI 0.2.0 + 0.3.0 / review 1.0.0", scanned=self.scanned,
                      analyzed=sum(p["access"] == "full_text" and p["summary_state"] == "available" for p in papers.values()),
                      abstract_only=sum(p["access"] == "abstract_only" for p in papers.values()),
                      papers=len(papers), edges=len(edges), stubs=len(stubs), candidates=len(candidates),
                      records=[dict(id=p["paper_id"], origin=p["origin"], approved=p["approved"],
                                    links=[{k: link[k] for k in ("label", "state", "rights")} for link in p["links"]])
                               for p in papers.values()], warnings=self.warnings)
        template = template.replace("/*__NETWORK__*/", (ROOT / "assets/network.js").read_text(encoding="utf-8"), 1)
        if proposal:
            report["proposal"] = proposal
        for name, data in (("index.html", template.replace("__ATLAS_DATA__", embedded, 1)),
                           ("build_report.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")):
            with tempfile.NamedTemporaryFile(dir=self.output, delete=False, mode="w", encoding="utf-8") as stream:
                stream.write(data)
            os.replace(stream.name, self.output / name)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--pi", type=Path, required=True, help="Active Paper Intelligence skill directory")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--include-drafts", action="store_true")
    group.add_argument("--share", action="store_true", help="Standalone HTML with local asset links disabled")
    parser.add_argument("--discovery", action="store_true", help="Read local candidates for a private draft")
    parser.add_argument("--proposal", metavar="NAME.json", help="Preview profile assignments from proposals/ in draft only")
    args = parser.parse_args()
    if args.discovery and not args.include_drafts:
        parser.error("--discovery requires --include-drafts")
    try:
        report = Atlas(args).build()
    except (ValueError, OSError, yaml.YAMLError) as exc:
        parser.exit(1, f"Atlas build failed: {exc}\n")
    print(json.dumps({k: v for k, v in report.items() if k not in ("records", "warnings")}, ensure_ascii=False))
    print(f'{len(report["warnings"])} diagnostics in {report["mode"]}/build_report.json')


if __name__ == "__main__":
    main()
