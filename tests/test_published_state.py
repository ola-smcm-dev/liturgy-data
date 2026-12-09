import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _days(year):
    return json.load(open(os.path.join(ROOT, "days", "%s.json" % year), encoding="utf-8"))["days"]


def test_the_six_days_of_obligation_are_marked_every_year():
    # General Instruction 17 of the Panchangam: Nativity, Denha, Ascension, Peter and Paul, St Thomas, Assumption
    expect = {
        2025: ["2025-01-06", "2025-05-29", "2025-06-28", "2025-07-03", "2025-08-15", "2025-12-25"],   # Peter and Paul moved to 28 Jun by the booklet
        2026: ["2026-01-06", "2026-05-14", "2026-06-29", "2026-07-03", "2026-08-15", "2026-12-25"],
        2027: ["2027-01-06", "2027-05-06", "2027-06-29", "2027-07-03", "2027-08-15", "2027-12-25"],
    }
    for y, want in expect.items():
        got = sorted(d for d, v in _days(y).items() if v.get("obligation"))
        assert got == want, (y, got)
        for d in want:   # the website reads the feast list: the obligation flag must be there too (a moved day, 2025-06-28, only has the day-level flag)
            if d == "2025-06-28":
                continue
            assert any(f.get("obligation") for f in _days(y)[d].get("feasts", [])), d


def test_every_file_the_index_points_to_exists():
    idx = json.load(open(os.path.join(ROOT, "index.json"), encoding="utf-8"))
    files = [v["file"] for v in idx["years"].values()] + [v["file"] for v in idx["malayalam"]["years"].values()]
    for f in files:
        assert os.path.exists(os.path.join(ROOT, f)), f


def test_the_workflow_commits_the_malayalam_layer_too():
    """Dec 2026: the robot published the 2027 English data but forgot days-ml/ (it was missing from 'git add')."""
    text = open(os.path.join(ROOT, ".github", "workflows", "update.yml"), encoding="utf-8").read()
    line = [l for l in text.splitlines() if "git add" in l][0]
    for part in ("days", "days-ml", "index.json", "sources", "reports"):
        assert part in line.split(), (part, line)
