import os, sys, shutil, pytest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))


@pytest.fixture
def repo_copy(tmp_path):
    """A throw-away copy of the data part of the repo, so tests can run the builder safely."""
    dst = tmp_path / "repo"
    dst.mkdir()
    for d in ("sources", "days", "days-ml", "data", "reports"):
        if os.path.isdir(os.path.join(ROOT, d)):
            shutil.copytree(os.path.join(ROOT, d), dst / d)
    shutil.copy(os.path.join(ROOT, "index.json"), dst / "index.json")
    return str(dst)


@pytest.fixture
def repo_2025(repo_copy):
    """The repo as it was before the 2026-27 booklet was published (data ends 2026-12-31) - for tests of the
    'look for a new booklet' and health-check logic, which depend on that state."""
    import json
    sp = os.path.join(repo_copy, "sources", "booklets.json")
    d = json.load(open(sp, encoding="utf-8"))
    keep = [b for b in d["booklets"] if b["id"] != "2026-2027"]
    if len(keep) != len(d["booklets"]):
        d["booklets"] = keep
        json.dump(d, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for f in ("sources/2026-2027.json", "days/2027.json", "days-ml/2027.json"):
            fp = os.path.join(repo_copy, f)
            if os.path.exists(fp):
                os.remove(fp)
        import build as BU
        BU.build(repo_copy, log=lambda *_: None)
    return repo_copy
