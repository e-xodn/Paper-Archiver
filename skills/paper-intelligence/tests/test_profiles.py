"""Exercise a non-driving record from bootstrap through review and catalog."""
import json
from pathlib import Path
import re
import tempfile

import pymupdf
import yaml
from test_smoke import command


def test():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        pdf = repo / "source.pdf"
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(pdf)
        common = ["--pdf", pdf, "--repo", repo, "--title", "Synthetic phase transition",
                  "--author", "Test", "--year", "2026"]
        key = "p-synthetic-phase"
        command("bootstrap_paper.py", *common, "--paper-id", key)
        paper = repo/"papers"/key
        path = paper/"metadata.yaml"
        meta = yaml.safe_load(path.read_text())
        assert meta["classification"]["profiles"] == {"general@1.0.0": {}}
        command("bootstrap_paper.py", *common, "--paper-id", "p-synthetic-second",
                "--profile", "materials@1.0.0", "--profile", "general@1.0.0")
        second = yaml.safe_load((repo/"papers/p-synthetic-second/metadata.yaml").read_text())
        assert set(second["classification"]["profiles"]) == {"general@1.0.0","materials@1.0.0"}
        command("bootstrap_paper.py", *common, "--paper-id", "p-synthetic-unknown",
                "--profile", "materials@9.0.0", expect_ok=False)
        assert not (repo/"papers/p-synthetic-unknown").exists()
        groups = meta["classification"]["profiles"]
        groups["general@1.0.0"] = {"study_types":["theory"],"topics":["상전이"]}
        groups["materials@1.0.0"] = {"phenomena":["상전이"], "material_classes":["박막"]}
        def save():
            path.write_text(yaml.safe_dump(meta, allow_unicode=True), encoding="utf-8")
        save()
        summary = paper/"summary.md"
        summary.write_text(re.sub(r"\{[^{}\n]+\}", "Synthetic evidence §2", summary.read_text()))
        command("build_preview.py", "--paper", paper)
        check = lambda *args, **kw: command("validate_paper.py", "--paper", paper, *args, **kw)
        check()
        assert "Thin Films" in (paper/"preview.html").read_text()
        command("build_catalog.py", "--repo", repo)
        raw = (repo/"catalog.html").read_text().split('id="data">')[1].split("</script>")[0]
        data = json.loads(raw)
        record = next(r for r in data["papers"] if r["paper_id"]==key)
        assert not data["load_errors"] and len(data["papers"])==2
        assert record["facet_values"]["materials@1.0.0/phenomena"]==["Phase Transitions"]
        for profile, axis, vals in [("general@1.0.0","study_types",["invented"]),
                                    ("materials@1.0.0","unexpected",["x"]),
                                    ("materials@2.0.0","phenomena",["x"])]:
            original = {k:v.copy() for k,v in groups.items()}
            groups.setdefault(profile,{})[axis]=vals
            save()
            check(expect_ok=False)
            groups.clear()
            groups.update(original)
        save()
        def review(*args, **kwargs):
            return command("manage_review.py","--paper",paper,"--reviewer","Synthetic",*args,**kwargs)
        review("init")
        for target in ("content", "classification"):
            review("approve","--target",target)
        groups["materials@1.0.0"]["material_classes"] = ["결정"]
        save()
        failure = review("finalize", expect_ok=False)
        assert "classification changed after approval" in failure.stderr
        review("approve","--target","classification")
        review("finalize")
        check()
        assert yaml.safe_load(path.read_text())["analysis"]["status"]=="reviewed"
        before = {name: (paper/name).read_bytes() for name in ("metadata.yaml", "summary.md", "review.yaml")}
        command("build_preview.py", "--paper", paper)
        command("build_catalog.py", "--repo", repo)
        assert all((paper/name).read_bytes() == content for name, content in before.items())
        page = (paper/"preview.html").read_text()
        assert "General Research" in page and "Materials Science" in page and "Crystals" in page
        assert "일반 연구" not in page and "재료과학" not in page
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
        from research_profiles import display_assignments, registry
        refs = Path(__file__).resolve().parents[1]/"references"
        projected = display_assignments({"ai@1.0.0": {"topics": ["흐름 매칭", "Flow Matching", "π0"]}}, refs)
        assert projected["ai@1.0.0"]["topics"] == ["Flow Matching", "π0"]
        legacy = registry(refs)["autonomous-driving@0.2.0"]["axes"]
        assert legacy["fields"]["terms"]["perception"] == "Perception"
        assert legacy["topics"]["terms"]["perception.terrain.traversability_estimation"] == "Traversability Estimation"

    print("PASS: 0.3 bootstrap, profiles, preview/catalog, invalid vocabulary and stale approval")


if __name__ == "__main__":
    test()
