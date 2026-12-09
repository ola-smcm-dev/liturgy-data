import refs

# spellings the Commission's 2026-27 booklet really uses (the robot stopped on them on 9 Dec 2026)
CASES = {
    "Mark 1:2-5": "Mk 1:2-5", "2 Chro 7:1-3": "2 Chr 7:1-3", "Colo 3:12-17": "Col 3:12-17",
    "Luke 2:10-14": "Lk 2:10-14", "John 1:1-5": "Jn 1:1-5", "Matthew 5:1": "Mt 5:1", "1 Chro 4:1": "1 Chr 4:1",
}


def test_full_and_long_spellings_are_understood():
    books = refs.load_books()
    for printed, tidy in CASES.items():
        assert refs.tidy(printed, books) == tidy, printed


def test_no_alias_belongs_to_two_books():
    books = refs.load_books()
    seen = {}
    for b in books:
        for a in set(b["aliases"]) | {b["abbr"].lower().replace(" ", "").replace(".", "")}:
            assert a not in seen or seen[a] == b["key"], (a, seen.get(a), b["key"])
            seen[a] = b["key"]
