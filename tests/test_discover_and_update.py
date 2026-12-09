import copy, json, os
import pytest
import update as U

HTML = """
<table>
<tr><td><a href="/sites/default/files/beef9-2025-2026-panchangam-english-pdf-text-.pdf">English</a></td>
    <td><a href="https://www.syromalabarliturgy.org/files/d7fa5-2025-2026-panchangam-malayalam.pdf">Malayalam</a></td></tr>
<tr><td><a href="/files/aaaaa-2026-2027-panchangam-english-pdf.pdf">English 26-27</a></td></tr>
<tr><td><a href="https://evil.example.com/2027-2028-panchangam-english.pdf">fake</a></td></tr>
<tr><td><a href="/files/lectionary-2026.pdf">other</a></td></tr>
</table>
"""


REAL_HTML = """
<table>
<tr><td>24</td><td>PANCHANGAM MALAYALAM 2026-2027 of Syro-Malabar Church</td>
<td><a href="https://www.syromalabarliturgy.org/assets/uploads/pdfs/7a67b-2027-malayalam-panchangam-syro-malabar-church.pdf">View</a>
<a href="https://www.syromalabarliturgy.org/assets/uploads/pdfs/7a67b-2027-malayalam-panchangam-syro-malabar-church.pdf" download>Download</a></td></tr>
<tr><td>25</td><td>PANCHANGAM ENGLISH 2026-2027 of Syro-Malabar Church</td>
<td><a href="https://www.syromalabarliturgy.org/assets/uploads/pdfs/5ff81-2027-english-panchangam-syro-malabar-church.pdf">View</a>
<a href="https://www.syromalabarliturgy.org/assets/uploads/pdfs/5ff81-2027-english-panchangam-syro-malabar-church.pdf" download>Download</a></td></tr>
</table>
"""


def test_real_2026_27_page_layout_is_found():
    """The Commission's real naming (Dec 2026): only '2027' in the file name, the range is in the row label."""
    links = U.find_panchangam_links(REAL_HTML)
    assert links == [("2026-2027", "https://www.syromalabarliturgy.org/assets/uploads/pdfs/5ff81-2027-english-panchangam-syro-malabar-church.pdf")]


def test_range_only_in_row_label_and_year_only_in_name():
    html = '<table><tr><td>PANCHANGAM ENGLISH 2027-2028</td><td><a href="/assets/x/abc12-panchangam-english.pdf">View</a></td></tr></table>'
    assert [l[0] for l in U.find_panchangam_links(html)] == ["2027-2028"]
    html2 = '<p><a href="/assets/x/abc12-2028-english-panchangam.pdf">Get it</a></p>'
    assert [l[0] for l in U.find_panchangam_links(html2)] == ["2027-2028"]


def test_malayalam_row_is_ignored_even_without_the_word_in_the_file_name():
    html = '<table><tr><td>PANCHANGAM MALAYALAM 2026-2027</td><td><a href="/assets/x/q1-2027-panchangam.pdf">View</a></td></tr></table>'
    assert U.find_panchangam_links(html) == []


def test_unidentifiable_new_panchangam_is_reported():
    html = '<table><tr><td>PANCHANGAM ENGLISH new edition 2027 and 2029</td><td><a href="/assets/x/zz-panchangam-english.pdf">View</a></td></tr></table>'
    assert U.find_panchangam_links(html) == []
    assert U.find_unidentified(html, "2025-2026") == ["https://www.syromalabarliturgy.org/assets/x/zz-panchangam-english.pdf"]
    assert U.find_unidentified(REAL_HTML, "2025-2026") == []


def test_finds_english_booklets_only_on_the_allowed_host():
    links = U.find_panchangam_links(HTML)
    assert [l[0] for l in links] == ["2026-2027", "2025-2026"]
    assert all(u.startswith("https://www.syromalabarliturgy.org/") for _, u in links)
    assert "malayalam" not in " ".join(u for _, u in links)


def test_hosts_and_redirects_are_restricted():
    assert U.allowed_url("https://www.syromalabarliturgy.org/x.pdf")
    assert not U.allowed_url("http://www.syromalabarliturgy.org/x.pdf")
    assert not U.allowed_url("https://syromalabarliturgy.org.evil.com/x.pdf")
    with pytest.raises(ValueError):
        U.http_get("https://evil.example.com/a.pdf")


def fake_fetch_factory(html, pdf_bytes=b"%PDF" + b"0" * 300_000):
    def fetch(url, limit=0, timeout=0):
        return html.encode() if url == U.LIST_PAGE else pdf_bytes
    return fetch


def test_nothing_new_is_not_an_error(repo_2025):
    html = '<a href="/files/beef9-2025-2026-panchangam-english-pdf.pdf">x</a>'
    r = U.run_update(repo_2025, fetch=fake_fetch_factory(html))
    assert r["status"] == "up-to-date"


def test_unreachable_site_is_an_error(repo_2025):
    def boom(url, limit=0, timeout=0):
        raise OSError("403")
    r = U.run_update(repo_2025, fetch=boom)
    assert r["status"] == "error" and "not reachable" in r["reason"]


def test_a_page_without_any_pdf_links_is_reported_as_a_layout_change(repo_2025):
    r = U.run_update(repo_2025, fetch=fake_fetch_factory("<html>coming soon</html>"))
    assert r["status"] == "error" and "layout" in r["reason"]


def test_download_that_is_not_a_pdf_is_rejected(repo_2025):
    html = '<a href="/files/aaaaa-2026-2027-panchangam-english-pdf.pdf">x</a>'
    r = U.run_update(repo_2025, fetch=fake_fetch_factory(html, pdf_bytes=b"<html>login</html>"))
    assert r["status"] == "error" and "not a PDF" in r["reason"]


def test_real_page_layout_is_picked_up_by_the_robot(repo_2025):
    r = U.run_update(repo_2025, fetch=fake_fetch_factory(REAL_HTML, pdf_bytes=b"<html>login</html>"))
    assert r["status"] == "error" and "not a PDF" in r["reason"]   # it found 2026-2027 and tried to download it


def test_unidentifiable_new_panchangam_raises_an_alert(repo_2025):
    html = '<table><tr><td>PANCHANGAM ENGLISH new edition 2027</td><td><a href="/assets/x/zz-panchangam-english.pdf">View</a></td></tr></table>'
    r = U.run_update(repo_2025, fetch=fake_fetch_factory(html))
    assert r["status"] == "error" and "could not be identified" in r["title"]


def _snapshot(root):
    out = {}
    for d in ("days", "sources"):
        for f in sorted(os.listdir(os.path.join(root, d))):
            out[d + "/" + f] = open(os.path.join(root, d, f), "rb").read()
    out["index.json"] = open(os.path.join(root, "index.json"), "rb").read()
    return out


def test_a_bad_booklet_changes_nothing(repo_copy):
    days = json.load(open(os.path.join(repo_copy, "sources", "2025-2026.json"), encoding="utf-8"))
    for k in list(days)[:60]:
        del days[k]
    before = _snapshot(repo_copy)
    r = U.process_parsed(repo_copy, "2026-2027", days, [], "test")
    assert r["status"] == "error"
    assert _snapshot(repo_copy) == before


def test_a_good_booklet_is_registered_and_built(repo_copy):
    # pretend the 2025-26 data is a new booklet: shift every date forward by exactly one year of 364 days (52 weeks)
    import datetime as dt
    src = json.load(open(os.path.join(repo_copy, "sources", "2025-2026.json"), encoding="utf-8"))
    shifted = {}
    for k, v in src.items():
        nd = dt.date.fromisoformat(k) + dt.timedelta(days=364)
        v = copy.deepcopy(v); v["banner"] = None
        shifted[nd.isoformat()] = v
    # Annunciation 2026 starts on 29 Nov, which is 2025-11-30 + 364
    r = U.process_parsed(repo_copy, "2026-2027", shifted, [], "test")
    assert r["status"] in ("published", "published-review"), r
    idx = json.load(open(os.path.join(repo_copy, "index.json"), encoding="utf-8"))
    assert idx["coverage"]["last"] >= "2027-12-01" and "2027" in idx["years"]


def test_health_alerts_when_the_data_is_about_to_run_out(repo_2025):
    import datetime as dt
    assert U.run_health(repo_2025, today=dt.date(2026, 11, 1))["status"] == "health-ok"
    assert U.run_health(repo_2025, today=dt.date(2026, 12, 5))["status"] == "health-alert"
    assert U.run_health(repo_2025, today=dt.date(2026, 12, 21), require_next_year=True)["status"] == "health-alert"


def test_issue_text_is_written_for_every_alert_kind():
    for res in ({"status": "error", "reason": "x", "errors": ["e"], "title": "t"},
                {"status": "health-alert", "reason": "r", "title": "t"},
                {"status": "published-review", "booklet": "2026-2027", "days": 365, "review": {"2027-02-01": ["odd"]}}):
        assert len(U.issue_markdown(res)) > 40


def test_an_unknown_bible_book_in_a_new_booklet_is_stopped_and_rolled_back(repo_copy):
    import datetime as dt
    src = json.load(open(os.path.join(repo_copy, "sources", "2025-2026.json"), encoding="utf-8"))
    shifted = {}
    for k, v in src.items():
        v = copy.deepcopy(v); v["banner"] = None
        shifted[(dt.date.fromisoformat(k) + dt.timedelta(days=364)).isoformat()] = v
    first = sorted(shifted)[40]
    shifted[first]["groups"][0]["readings"][0]["ref"] = "Zzz 5:1-2"
    before = _snapshot(repo_copy)
    r = U.process_parsed(repo_copy, "2026-2027", shifted, [], "test")
    assert r["status"] == "error" and "Zzz" in " ".join(r["errors"]), r
    assert _snapshot(repo_copy) == before


# ---- retries (the Commission's site sometimes times out when GitHub's servers ask) ----
import socket, urllib.error


def test_retries_a_timeout_then_succeeds():
    calls, waited = [], []
    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.URLError(socket.timeout("timed out"))
        return b"ok"
    assert U.with_retries(flaky, sleep=waited.append) == b"ok"
    assert len(calls) == 3 and waited == [20, 60]


def test_gives_up_after_three_tries():
    calls = []
    def dead():
        calls.append(1)
        raise TimeoutError("timed out")
    with pytest.raises(TimeoutError):
        U.with_retries(dead, sleep=lambda s: None)
    assert len(calls) == 3


def test_does_not_retry_a_refusal_or_an_oversized_file():
    for exc in (urllib.error.HTTPError("u", 403, "Forbidden", {}, None), urllib.error.HTTPError("u", 404, "x", {}, None), ValueError("download larger")):
        calls = []
        def bad(exc=exc):
            calls.append(1)
            raise exc
        with pytest.raises(type(exc)):
            U.with_retries(bad, sleep=lambda s: None)
        assert len(calls) == 1


def test_retries_a_server_error_but_not_a_client_error():
    calls = []
    def f():
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError("u", 503, "busy", {}, None)
        return b"fine"
    assert U.with_retries(f, sleep=lambda s: None) == b"fine"


def test_http_get_still_refuses_other_hosts_without_retrying():
    with pytest.raises(ValueError):
        U.http_get("https://evil.example.com/a.pdf", sleep=lambda s: (_ for _ in ()).throw(AssertionError("slept")))


# ---- stop looking once next year's data is in ----
import datetime as _dt


def _add_booklet(root, bid):
    p = os.path.join(root, "sources", "booklets.json")
    d = json.load(open(p, encoding="utf-8"))
    d["booklets"].append({"id": bid})
    json.dump(d, open(p, "w", encoding="utf-8"))


def test_does_not_contact_the_site_once_next_years_booklet_is_in(repo_2025):
    _add_booklet(repo_2025, "2026-2027")
    def must_not_be_called(url, limit=0, timeout=0):
        raise AssertionError("the Commission's site was contacted")
    r = U.run_update(repo_2025, fetch=must_not_be_called, now=_dt.date(2026, 12, 10))
    assert r["status"] == "up-to-date" and "not contacted" in r["message"]


def test_keeps_looking_in_december_while_next_years_booklet_is_missing(repo_2025):
    seen = []
    def fetch(url, limit=0, timeout=0):
        seen.append(url)
        return b"<html>no pdf here</html>"
    r = U.run_update(repo_2025, fetch=fetch, now=_dt.date(2026, 12, 10))
    assert seen and r["status"] == "error"          # it did look (and noticed the page has no PDF links)


def test_a_booklet_is_looked_for_again_a_year_later(repo_2025):
    _add_booklet(repo_2025, "2026-2027")
    seen = []
    def fetch(url, limit=0, timeout=0):
        seen.append(url)
        return b'<a href="/f/a-2025-2026-panchangam-english.pdf">x</a>'
    U.run_update(repo_2025, fetch=fetch, now=_dt.date(2027, 12, 3))
    assert seen
