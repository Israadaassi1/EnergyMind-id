"""Every number in the proposal-facing documents traces to the ledger or a cited result file, and
every ledger number matches the result files it cites (shahid/check_numbers.py)."""
from shahid import check_numbers as cn


def test_document_numbers_trace_to_ledger_or_results():
    total, bad = cn.check()
    assert total > 500 and not bad, bad[:10]


def test_ledger_numbers_match_cited_result_files():
    total, bad = cn.level2(cn.ledger_rows())
    assert total > 200 and not bad, bad[:10]


def test_rows_citing_a_jsonl_log_are_checked():
    # a hash-chained log is a .jsonl file: its rows must be checked, not skipped as unreadable
    good = "| X-01 | expected energy 4.32 kWh | results/decision_log_demo.jsonl | cmd | c | h |"
    bad = "| X-02 | expected energy 9.87 kWh | results/decision_log_demo.jsonl | cmd | c | h |"
    assert cn.level2([good]) == (1, [])
    total, failures = cn.level2([bad])
    assert total == 1 and failures and failures[0][1] == "9.87"


def test_generated_estimates_follow_rounding_rule():
    total, bad = cn.level3()
    assert total > 20 and not bad, bad[:10]


def test_allowlist_holds_no_measured_result():
    counts, untagged = cn.allowlist_tags()
    assert not untagged, untagged


def test_external_document_mode(tmp_path):
    """--doc mode: ledger and result-file numbers pass, an invented number is reported; .docx is read."""
    import zipfile
    body = ("<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'><w:body>"
            "<w:p><w:r><w:t>Held-out coverage 0.723 and outage recall 0.670.</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>Invented accuracy 97.31 percent.</w:t></w:r></w:p></w:body></w:document>")
    doc = tmp_path / "proposal.docx"
    with zipfile.ZipFile(doc, "w") as z:
        z.writestr("word/document.xml", body)
    total, bad = cn.check_external(doc)
    assert total == 3 and [b[1] for b in bad] == ["97.31"]
    extra = tmp_path / "extra_ledger.md"
    extra.write_text("| X-1 | proposed row with 97.31 | file | cmd | — | — |\n", encoding="utf8")
    assert cn.check_external(doc, extra)[1] == []


def test_proposal_tables_match_results_verbatim():
    """Every number in every LaTeX proposal table is printed verbatim in RESULTS.md, the ledger, a
    study README or the allowlist (shahid.check_tables)."""
    import pytest
    from shahid import check_tables
    with pytest.raises(SystemExit) as e:
        check_tables.main()
    assert e.value.code == 0


def test_check_tables_catches_wrong_report_cell(tmp_path, monkeypatch, capsys):
    """A table cell in a report-style file that appears nowhere in the reference documents is flagged."""
    import pytest
    from shahid import check_tables
    f = tmp_path / "sec.tex"
    f.write_text("\\caption{t}\n\\begin{tabular}{l}\nx 987654.321 \\\\\n\\end{tabular}\n", encoding="utf8")
    monkeypatch.setattr(check_tables, "SCANNED", [str(f).replace("\\", "/")])
    with pytest.raises(SystemExit) as e:
        check_tables.main()
    assert e.value.code == 1 and "987654.321" in capsys.readouterr().out


def _run_main_with_missing(monkeypatch, capsys, missing):
    """check_numbers.main() with the commit lookup replaced: `missing` hashes are cited and not in git."""
    import pytest

    from shahid import commits
    monkeypatch.setattr(commits, "check", lambda hs: {"found": 0, "missing": sorted(set(missing))})
    with pytest.raises(SystemExit) as e:
        cn.main()
    return e.value.code, capsys.readouterr().out


def test_level4_passes_when_every_missing_commit_is_in_baseline(monkeypatch, capsys):
    known = sorted(cn.level4_baseline())
    assert known, "baseline file scripts/verify/level4_baseline.txt must exist"
    code, out = _run_main_with_missing(monkeypatch, capsys, known[:3])
    assert code == 0, out
    assert "NEW 0" in out


def test_level4_fails_on_a_new_missing_commit(monkeypatch, capsys):
    known = sorted(cn.level4_baseline())
    code, out = _run_main_with_missing(monkeypatch, capsys, [*known[:3], "deadbee"])
    assert code == 1
    assert "NEW 1" in out and "deadbee" in out


def test_comma_thousands_are_one_number_and_lists_are_not():
    f = lambda t: list(cn.numbers_in(t))
    assert f("costs 120,000 dinars") == ["120000"]
    assert f("a 1,234.5 value") == ["1234.5"]
    assert f("rows 3,4") == ["3", "4"]
    assert f("ids 1,2345") == ["1", "2345"]
    assert f("meters 1 234 here") == ["1234"]


def test_narration_text_reads_scenes_only():
    src = 'SCENES = {"a": ["one 4.3 x", "two 120,000"]}\nSAY = {"9999": "x"}\n'
    assert cn.narration_text(src) == "one 4.3 x\ntwo 120,000"


def test_narration_text_rejects_bad_scenes():
    import pytest
    for src in ["X = 1\n", 'SCENES = {"a": "x 120,000 y"}\n', 'SCENES = {"a": ["x"]}\nSCENES = {}\n',
                'SCENES, B = {"a": ["x"]}, 1\n', 'SCENES = {"a": [1]}\n']:
        with pytest.raises(ValueError):
            cn.narration_text(src)
    assert cn.narration_text('SCENES: dict = {"a": ("p 1",)}\n') == "p 1"


def test_say_numbers_are_not_checked():
    assert "9999" not in cn.narration_text('SCENES = {"a": ["x"]}\nSAY = {"9999": "y"}\n')


def test_comma_regex_edge_cases():
    f = lambda t: list(cn.numbers_in(t))
    assert f("1,000,000") == ["1000000"]
    assert f("12,34") == ["12", "34"]
    assert f("-1,234.5") == ["-1234.5"]
    assert f("in 2026, 450") == ["2026", "450"]
    assert f("rows 120, 345") == ["120", "345"]


def test_long_plain_integers_are_checked_but_hashes_are_skipped():
    assert list(cn.numbers_in("Total 1234567 meters")) == ["1234567"]
    assert list(cn.numbers_in("commit 3e3ee97 and 9c990cf")) == []


def test_unmatched_number_in_narration_fails_check(monkeypatch, tmp_path):
    import shutil
    (tmp_path / "video").mkdir()
    (tmp_path / "video" / "narration.py").write_text('SCENES = {"a": ["we saw 76543 cases"]}\n', encoding="utf8")
    (tmp_path / "docs").mkdir()
    shutil.copy("docs/number_allowlist.yaml", tmp_path / "docs")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cn, "DOCS", ["video/narration.py"])
    monkeypatch.setattr(cn, "ledger_rows", lambda path="": [])
    total, bad = cn.check()
    assert total == 1 and bad[0][2] == "76543"


def test_scene_text_reads_every_string_except_docstrings():
    src = (
           '"""Module doc 777."""\n'
           'RULES = [("R1", "outage, 20 meters or more: alert", True)]\n'
           'class S:\n'
           '    """Class doc 888."""\n'
           '    def construct(self):\n'
           '        """Doc 999."""\n'
           '        a = T("about 120,000 meters", 48, COMMS, run_time=2)\n'
           '        b = Text(f"n = {x:.1f} of 33", font_size=22)\n')
    got = cn.scene_text(src)
    assert "120,000" in got and "20 meters" in got and "33" in got
    for bad in ("777", "888", "999"):
        assert bad not in got
    assert "48" not in got.split() and "2" not in got.split()


def test_scene_text_real_s02_shows_stated_counts():
    got = cn.scene_text(open("video/scenes/s02_context.py", encoding="utf8").read())
    assert "80,000" in got and ("450,000" in got or "reported first phase" in got)


def test_scene_text_keeps_a_later_string_in_a_body():
    got = cn.scene_text('def f():\n    "doc 11"\n    x = 1\n    "shown 22"\n')
    assert "22" in got.split() and "11" not in got.split()


def test_scene_text_rejects_syntax_error():
    import pytest
    with pytest.raises(ValueError):
        cn.scene_text("T('x'\n")


def test_per_file_allowlist_matches_a_backslash_path(monkeypatch, tmp_path):
    """glob can yield backslash paths on Windows; the per-file key 'docs/x.md' must still apply."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "x.md").write_text("we saw 76543 cases\n", encoding="utf8")
    (tmp_path / "docs" / "number_allowlist.yaml").write_text('files:\n  docs/x.md:\n    76543: "[identifier] test"\n', encoding="utf8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cn, "DOCS", ["docs" + chr(92) + "x.md"])
    monkeypatch.setattr(cn, "ledger_rows", lambda path="": [])
    total, bad = cn.check()
    assert total == 1 and not bad
