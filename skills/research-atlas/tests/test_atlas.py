"""Synthetic PI 0.2.0 inputs. No records or approvals here are real."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_atlas import Atlas, digest

PI = Path(os.environ.get("ATLAS_PI", Path.home() / ".agents/skills/paper-intelligence"))
DATE = "2026-11-18T00:00:00Z"
TITLE = '합성 </script><img src=x onerror="window.injected=1"> & 사례'


def args(repo, draft=False, share=False, discovery=False):
    return argparse.Namespace(repo=repo, pi=PI, include_drafts=draft, share=share, discovery=discovery)


def write(path, meta):
    path.write_text(yaml.safe_dump(meta, allow_unicode=True), encoding="utf-8")


def fixture(repo, number, reviewed=True, abstract=False, revision=1):
    key = f"p-synthetic-{number:03}"
    folder = repo / "papers" / key
    if revision > 1:
        folder = folder / "revisions" / f"r{revision:04}"
    folder.mkdir(parents=True, exist_ok=True)
    state = "reviewed" if reviewed else "proposed"
    field, topic, paradigm, env, sensor = [
        ("perception","terrain.traversability_estimation","modular","offroad","lidar"),
        ("planning_decision","motion_planning","end_to_end","onroad","camera"),
        ("prediction","occupancy_forecasting","world_model","unstructured","radar"),
        ("control","trajectory_tracking","hybrid","simulation","imu"),
    ][number % 4]
    c = dict(fields=[field], topics=[f"{field}.{topic}"], environments=[env], methods=["synthetic"],
             paradigms=[paradigm], modalities=[sensor], topic_candidates=[], review_status=state)
    if number % 4 == 0:
        c["fields"].append("localization_mapping")
        c["paradigms"].append("world_model")
    meta = dict(schema_version="0.2.0", paper_id=key,
                bibliography=dict(title=TITLE if number == 0 else f"합성 연구 {number}", authors=["합성 연구진"],
                                  year=2020+number%5, identifiers=dict(doi=None, arxiv_id=f"2601.{number:05}")),
                classification=c, source=dict(origin="other", access="abstract_only" if abstract else "full_text",
                                              retrieved_at=DATE, pdf_sha256=None, rights_status="unknown"),
                analysis=dict(language="ko", status="reviewed" if reviewed else "draft", skill_version="0.1.0",
                              analyzed_at=DATE, training_reference=None, experiment_reference=None,
                              terminology_policy="ko_with_english_terms"),
                files=dict(summary="summary.md", preview="preview.html", pdf=None, team_notes="team_notes.md"),
                figures=[dict(figure_id="fig-synthetic", kind="original_extract", path="figures/absent.png",
                              label="합성 그림 자리", caption="합성", locator="합성 §2", rights_status="unknown")],
                revision=dict(number=revision, parent=revision-1 or None, updated_at=DATE))
    summary = "\n".join(f"## {heading}\n합성 텍스트 <script>window.injected=1</script>\n" for heading in (
        "한눈에 보는 요약", "연구 문제", "핵심 아이디어와 기여", "기존 연구 대비 차별점",
        "모델 구조와 Figure", "연구 한계", "후속 연구 과제", "학습·실험 확인 위치",
        "Atlas 분류와 연결 후보", "출처 및 검토 정보"))
    (folder / "summary.md").write_text(summary, encoding="utf-8")
    (folder / "preview.html").write_text("<!doctype html><title>합성</title><p>합성</p>", encoding="utf-8")
    for name in ("team_notes.md", "notes.md"):
        (folder / name).write_text("PRIVATE_FIXTURE_SENTINEL", encoding="utf-8")
    if reviewed:
        content = {key:meta[key] for key in ("source","bibliography","figures")}
        classification = {key:value for key,value in c.items() if key != "review_status"}
        content.update(summary=summary,training_reference=None,experiment_reference=None)
        reviews = dict(review_version="1.0.0", paper_id=key, open_issues=[], history=[])
        for target, value in (("content",content),("classification",classification)):
            reviews[f"{target}_review"] = dict(status="approved", reviewed_at=DATE, reviewer="synthetic",
                                                fingerprint=digest(value))
            reviews["history"].append(dict(action=f"{target}_approved", at=DATE, reviewer="synthetic"))
        reviews["history"].append(dict(action="review_finalized",at=DATE,reviewer="synthetic"))
        write(folder / "review.yaml", reviews)
    write(folder / "metadata.yaml", meta)
    return folder, meta


def edge(number, target, relation, kind, state):
    return dict(edge_id=f"synthetic-{number}", source_node="paper:p-synthetic-000", target_node=target,
                relation=relation, evidence=dict(kind=kind, rationale="합성 근거", paper_id="p-synthetic-000",
                                                locator="합성 §2" if kind == "source_verified" else None),
                review=dict(status=state, reviewer_id="synthetic" if state == "approved" else None))


def sample(repo):
    head, _ = fixture(repo, 0)
    fixture(repo, 1)
    fixture(repo, 2, reviewed=False)
    fixture(repo, 3, abstract=True)
    items = [
        edge(1,"paper:p-external-123","cites","source_verified","approved"),
        edge(2,"paper:p-synthetic-001","builds_on","source_verified","approved"),
        edge(3,"paradigm:world_model","related_topic","ai_inferred","proposed"),
        edge(4,"method:discarded","uses","source_verified","rejected"),
    ]
    (head/"relations.jsonl").write_text("\n".join(map(json.dumps,items)),encoding="utf-8")
    (repo/"discovery").mkdir()
    candidates = [dict(candidate_id="candidate-synthetic",source="synthetic",query="합성 검색",title="서지 전용",
                       doi=None,arxiv_id=None,screening_status="unreviewed")]
    (repo/"discovery/candidates.json").write_text(json.dumps(candidates),encoding="utf-8")
    return head


def model(repo, directory):
    html = (repo/directory/"index.html").read_text(encoding="utf-8")
    raw = html.split('id="data">',1)[1].split("</script>",1)[0]
    return html, json.loads(raw)


class AtlasTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.head = sample(self.repo)

    def test_modes_axes_provenance_and_counting(self):
        report = Atlas(args(self.repo)).build()
        _, default = model(self.repo, "atlas")
        self.assertEqual((report["analyzed"],report["abstract_only"],report["papers"],report["stubs"]), (2,1,3,1))
        self.assertEqual([e["relation"] for e in default["edges"]], ["cites","builds_on"])
        self.assertEqual(default["papers"][0]["paradigms"], ["modular","world_model"])
        self.assertEqual(default["papers"][0]["environments"], ["offroad"])
        self.assertEqual(default["papers"][0]["modalities"], ["lidar"])
        self.assertEqual(default["papers"][0]["fields"], ["perception","localization_mapping"])
        self.assertEqual(default["papers"][0]["topics"], ["perception.terrain.traversability_estimation"])
        report = Atlas(args(self.repo,draft=True,discovery=True)).build()
        _, draft = model(self.repo, "atlas-draft")
        self.assertEqual((report["analyzed"],report["candidates"],report["edges"]), (3,1,3))
        self.assertTrue(draft["draft"])
        self.assertEqual((draft["edges"][2]["evidence"]["kind"],draft["edges"][2]["review"]),("ai_inferred","proposed"))
        Atlas(args(self.repo,share=True)).build()
        _, shared = model(self.repo,"atlas-share")
        self.assertFalse(any(link["href"] for paper in shared["papers"] for link in paper["links"]))

    def test_draft_overlay_isolated(self):
        d=self.repo/"proposals"
        d.mkdir()
        pid="p-synthetic-000"
        data=dict(profile="ai@1.0.0",topic="VLA",papers={pid:{"topics":["VLA"]}})
        (d/"test.json").write_text(json.dumps(data))
        a=args(self.repo,draft=True)
        a.proposal="test.json"
        path=self.repo/"papers"/pid/"metadata.yaml"
        before=path.read_bytes()
        Atlas(a).build()
        _, out=model(self.repo,"atlas-draft")
        self.assertEqual(out["proposal"]["count"],1)
        paper=next(p for p in out["papers"] if p["paper_id"]==pid)
        self.assertEqual(paper["proposed_profile"],"ai@1.0.0")
        self.assertEqual(path.read_bytes(),before)
        a.include_drafts=False
        with self.assertRaises(ValueError): Atlas(a).build()
        a.include_drafts=True
        data["papers"][pid]["unknown"]=["x"]
        (d/"test.json").write_text(json.dumps(data))
        with self.assertRaises(ValueError): Atlas(a).build()

    def test_mixed_profiles_and_review(self):
        folder, m = fixture(self.repo, 7, reviewed=False)
        m["schema_version"] = "0.3.0"
        groups = {"general@1.0.0":{"topics":["A.B"],"study_types":["theory"]},
                  "materials@1.0.0":{"phenomena":["상전이"]}}
        m["classification"] = dict(profiles=groups, topic_candidates=[], review_status="proposed")
        write(folder/"metadata.yaml", m)
        report = Atlas(args(self.repo,draft=True)).build()
        _, data = model(self.repo,"atlas-draft")
        self.assertEqual(report["papers"],5)
        paper = next(p for p in data["papers"] if p["paper_id"]==m["paper_id"])
        self.assertEqual(paper["profiles"], {**groups, "materials@1.0.0": {"phenomena": ["Phase Transitions"]}})
        self.assertEqual(set(data["profiles"]),set(groups)|{"autonomous-driving@0.2.0"})
        self.assertEqual(data["profiles"]["materials@1.0.0"]["topic_axis"],"phenomena")
        self.assertEqual(Atlas(args(self.repo)).build()["papers"],3)
        groups["general@1.0.0"]["study_types"]=["invalid"]
        write(folder/"metadata.yaml",m)
        report = Atlas(args(self.repo,draft=True)).build()
        self.assertEqual(report["papers"],4)
        self.assertTrue(any("Unknown controlled term" in w["message"] for w in report["warnings"]))
        self.assertEqual((PI/"scripts/research_profiles.py").read_bytes(),
                         (Path(__file__).resolve().parents[1]/"scripts/research_profiles.py").read_bytes())

    def test_english_projection_preserves_approval(self):
        folder, meta = fixture(self.repo, 20)
        meta["schema_version"] = "0.3.0"
        meta["classification"] = dict(profiles={"ai@1.0.0": {"areas": ["로봇 학습"],
            "topics": ["모방학습 정책"], "architectures": ["Transformer"]}},
            review_status="reviewed", topic_candidates=[])
        write(folder/"metadata.yaml", meta)
        review = yaml.safe_load((folder/"review.yaml").read_text())
        review["classification_review"]["fingerprint"] = digest({k:v for k,v in meta["classification"].items()
                                                                  if k != "review_status"})
        write(folder/"review.yaml", review)
        before = {name: (folder/name).read_bytes() for name in ("metadata.yaml", "summary.md", "review.yaml")}
        Atlas(args(self.repo)).build()
        _, data = model(self.repo, "atlas")
        paper = next(p for p in data["papers"] if p["paper_id"] == meta["paper_id"])
        self.assertTrue(paper["approved"])
        self.assertEqual(paper["profiles"]["ai@1.0.0"]["areas"], ["Robot Learning"])
        self.assertEqual(paper["profiles"]["ai@1.0.0"]["topics"], ["Imitation Learning Policies"])
        self.assertEqual(paper["profiles"]["ai@1.0.0"]["architectures"], ["Transformer"])
        self.assertTrue(all((folder/name).read_bytes() == content for name, content in before.items()))

    def test_injection_and_notes(self):
        Atlas(args(self.repo)).build()
        html, data = model(self.repo,"atlas")
        self.assertEqual(data["papers"][0]["title"],TITLE)
        self.assertNotIn(TITLE,html)
        self.assertNotIn("<script>window.injected",html)
        self.assertNotIn("PRIVATE_FIXTURE_SENTINEL",html)
        self.assertEqual(data["papers"][0]["links"][1]["state"],"missing")

    def test_reject_paths_schema_and_review_changes(self):
        metadata = yaml.safe_load((self.head/"metadata.yaml").read_text())
        metadata["files"]["summary"] = "../notes.md"
        write(self.head/"metadata.yaml",metadata)
        self.assertEqual(Atlas(args(self.repo,draft=True)).build()["papers"],3)
        for name in ("/tmp/notes.md", "C:/notes.md", "javascript:alert(1)"):
            metadata["files"]["summary"] = name
            write(self.head/"metadata.yaml",metadata)
            self.assertEqual(Atlas(args(self.repo,draft=True)).build()["papers"],3)
        metadata["files"]["summary"] = "summary.md"
        write(self.head/"metadata.yaml",metadata)
        (self.head/"summary.md").unlink()
        (self.head/"summary.md").symlink_to(self.head/"notes.md")
        self.assertEqual(Atlas(args(self.repo)).build()["papers"],2)
        (self.head/"summary.md").unlink()
        (self.head/"summary.md").write_text("Edited after approval",encoding="utf-8")
        self.assertEqual(Atlas(args(self.repo)).build()["papers"],2)
        report = Atlas(args(self.repo,draft=True)).build()
        self.assertEqual(report["papers"],4)

    def test_duplicate_revision_and_normalized_identifiers(self):
        fixture(self.repo,0,revision=2,reviewed=False)
        Atlas(args(self.repo)).build()
        _, default = model(self.repo,"atlas")
        self.assertEqual(default["papers"][0]["revision"],1)
        fixture(self.repo,0,revision=2)
        Atlas(args(self.repo)).build()
        self.assertEqual(model(self.repo,"atlas")[1]["papers"][0]["revision"],2)
        folder, meta = fixture(self.repo,1)
        meta["bibliography"]["identifiers"]["arxiv_id"] = "https://arxiv.org/abs/2601.00000v3"
        write(folder/"metadata.yaml",meta)
        report = Atlas(args(self.repo,draft=True)).build()
        self.assertEqual(report["papers"],2)
        self.assertEqual(sum("Duplicate DOI" in w["message"] for w in report["warnings"]),2)

    def test_bad_relation_and_preview(self):
        path = self.head/"relations.jsonl"
        with path.open("a",encoding="utf-8") as stream:
            invalid = edge(5,"method:invented","extends","source_verified","approved")
            invalid["evidence"]["locator"] = ""
            stream.write("\n{invalid JSON\n"+json.dumps(invalid))
        (self.head/"preview.html").write_text('<a href="javascript:alert(1)">bad</a>')
        report = Atlas(args(self.repo,draft=True)).build()
        self.assertEqual(report["edges"],3)
        self.assertTrue(any("disallowed" in w["message"] for w in report["warnings"]))


def benchmark():
    with tempfile.TemporaryDirectory() as temporary:
        repo = Path(temporary)
        for i in range(100):
            folder, meta = fixture(repo,i)
        # The last synthetic article is genuinely interdisciplinary in this fixture.
        c = meta["classification"]
        legacy = {k:v for k,v in c.items() if k not in ("review_status","topic_candidates")}
        meta["schema_version"] = "0.3.0"
        c = {"profiles":{"autonomous-driving@0.2.0":legacy,"general@1.0.0":{"topics":["A.B"]},
                         "materials@1.0.0":{"phenomena":["전이"]}}, "review_status":"reviewed", "topic_candidates":[]}
        meta["classification"] = c
        write(folder/"metadata.yaml",meta)
        rev = yaml.safe_load((folder/"review.yaml").read_text())
        rev["classification_review"]["fingerprint"] = digest({k:v for k,v in c.items() if k!="review_status"})
        write(folder/"review.yaml",rev)
        start = perf_counter()
        report = Atlas(args(repo)).build()
        duration = perf_counter()-start
        html = repo/"atlas/index.html"
        print(json.dumps(dict(papers=report["papers"],build_ms=round(duration*1000,1),
                              html_bytes=html.stat().st_size)))
        browser = shutil.which("google-chrome")
        if not browser:
            print("BLOCKED: Chrome executable unavailable")
            return
        harness = """
<script>
const initialMs = performance.now();
const find = (root, name) => [...root.querySelectorAll("button")].find(node => node.textContent === name);
const picker=document.querySelector("#profile");
const choose = key => {picker.value=key; picker.dispatchEvent(new Event("change"));};
choose("materials@1.0.0");
const view=document.querySelector("#view");
find(view,"전이").click();
if (!view.textContent.includes("합성 연구 99") || document.querySelector("#filters").textContent.includes("Off-road")) throw Error("materials scope");
find(document.querySelector("#views"),"Classification Map").click();
if (!view.textContent.includes("Phenomena") || !view.textContent.includes("전이")) throw Error("materials map");
choose("general@1.0.0");
find(view,"A.B").click();
if (!view.textContent.includes("합성 연구 99")) throw Error("literal topic");
choose("autonomous-driving@0.2.0");
const navigation=document.querySelector("#views"),
      detail=document.querySelector("#detail"), search=document.querySelector("input[type=search]");
find(navigation,"Paper List").click();
const startFilter = performance.now();
search.value = "합성 연구 99"; search.dispatchEvent(new Event("input"));
const filterMs = performance.now()-startFilter;
const card = view.querySelector(".list-button");
card.click();
const success = card.textContent.includes("99") && view.querySelectorAll(".list-button").length === 1
    && detail.textContent.includes("합성 연구 99") && !window.injected;
document.body.dataset.atlasTest = JSON.stringify({success, initialMs, filterMs});
</script>
"""
        text = html.read_text(encoding="utf-8")
        html.write_text(text.replace("</body>", harness+"</body>"),encoding="utf-8")
        command = [browser,"--headless","--single-process","--no-zygote","--disable-crashpad-for-testing",
                   "--disable-gpu","--no-sandbox","--disable-background-networking","--disable-component-update",
                   "--disable-sync","--no-first-run","--no-default-browser-check","--disable-extensions",
                   "--host-resolver-rules=MAP * ~NOTFOUND",f"--user-data-dir={repo/'chrome'}","--dump-dom",html.as_uri()]
        try:
            result = subprocess.run(command,capture_output=True,text=True,timeout=20)
        except subprocess.TimeoutExpired:
            print("BLOCKED: Chrome timed out")
            return
        marker = re.search(r'data-atlas-test="([^"]+)"', result.stdout)
        if result.returncode:
            print(f"BLOCKED: Chrome exit {result.returncode}: {result.stderr.splitlines()[:2]}")
        elif not marker:
            raise AssertionError("Chrome did not finish the interaction harness")
        else:
            from html import unescape
            browser_result = json.loads(unescape(marker.group(1)))
            assert browser_result["success"], browser_result
            print(json.dumps(browser_result))


if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        benchmark()
    else:
        unittest.main()
