"""Synthetic fixtures that mimic the EU page structure; no real trial data."""
import sys, pathlib
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "code"))
import eu_parse, eu_parse_b, linkage, analyse, split


def td(*c):
    return "<tr>" + "".join(f'<td class="x"><div>{v}</div></td>' for v in c) + "</tr>"


def page(sae=("1 / 10 (10.00%)", "0 / 12 (0.00%)"), deaths=("0", "1"), titles=("A", "B")):
    table = "<table>" + td("Serious adverse events", *titles) + td("Total subjects affected by serious adverse events", *[""] * len(titles)) \
        + td("&nbsp;&nbsp;subjects affected / exposed", *sae) + td("&nbsp;&nbsp;number of deaths (all causes)", *deaths) \
        + td("number of deaths resulting from adverse events", *["0"] * len(titles)) + td("Cardiac disorders", *[""] * len(titles)) \
        + td("subjects affected / exposed", *["9 / 9 (100.00%)"] * len(titles)) + "</table>"
    return ("<table>" + td("Results version number", "v1") + td("US NCT number", "NCT00000001") + td("Analysis stage", "Final")
            + td("Global end of trial date", "10 Mar 2015") + td("Public contact", "Jane Doe, jane@example.org")
            + '</table><div id="adverseEventsSection"><table>' + td("Timeframe for reporting adverse events", "52 weeks")
            + f'<tr><td colspan="3">{table}</td></tr></table></div><div id="moreInformationSection">x</div>')


def rec(p=None, **ct_over):
    g = [{"title": "A", "seriousNumAffected": 1, "seriousNumAtRisk": 10, "deathsNumAffected": 0, "deathsNumAtRisk": 10},
         {"title": "B", "seriousNumAffected": 0, "seriousNumAtRisk": 12, "deathsNumAffected": 1, "deathsNumAtRisk": 12}]
    ct = {"protocolSection": {"statusModule": {"overallStatus": "COMPLETED", "completionDateStruct": {"date": "2015-03"}}},
          "resultsSection": {"adverseEventsModule": {"timeFrame": "52 Weeks", "eventGroups": ct_over.get("groups", g)}}}
    return {"nct": "NCT00000001", "eu": eu_parse.reduce_page(p or page()), "ct": ct}


def test_no_contacts_stored():
    r = eu_parse.reduce_page(page())
    assert "Jane" not in str(r) and "example.org" not in str(r) and r["info"]["Analysis stage"] == "Final"


def test_parser_takes_totals_not_organ_class_rows():
    a = eu_parse.parse_ae(eu_parse.reduce_page(page())["ae_html"])
    assert [(g["sae"], g["exposed"], g["deaths"]) for g in a["groups"]] == [(1, 10, 0), (0, 12, 1)]
    assert a["timeframe"] == "52 weeks"


def test_two_parsers_agree():
    h = eu_parse.reduce_page(page())["ae_html"]
    b = eu_parse_b.parse_ae(h)
    assert (b["n_groups"], b["sae"], b["exposed"], b["deaths"]) == (2, [1, 0], [10, 12], [0, 1])


def test_empty_cells_are_not_zero():
    a = eu_parse.parse_ae(eu_parse.reduce_page(page(deaths=("", "1")))["ae_html"])
    assert a["groups"][0]["deaths"] is None


def test_flow_and_outcomes():
    r = rec()
    assert linkage.flow(r) == "comparable"
    o = analyse.outcomes(r)
    assert (o["sae_differs"], o["deaths_differs"], o["same_timeframe_text"]) == (False, False, True)


def test_different_denominators_excluded():
    r = rec()
    r["ct"]["resultsSection"]["adverseEventsModule"]["eventGroups"][0]["seriousNumAtRisk"] = 11
    assert linkage.flow(r) == "09 different group denominators"


def test_total_column_dropped():
    g = [{"title": "A", "exposed": 10}, {"title": "B", "exposed": 12}, {"title": "Total", "exposed": 22}]
    assert [x["title"] for x in linkage.drop_total(g)] == ["A", "B"]
    assert len(linkage.drop_total(g[:2])) == 2


def test_wilson_and_verdict():
    lo, hi = analyse.wilson(0, 300)
    assert lo < 1e-9 and hi < 0.013
    assert analyse.verdict(lo, hi) == "rare"
    assert analyse.verdict(0.11, 0.2) == "common"
    with pytest.raises(ValueError):
        analyse.wilson(0, 0)


def test_split_excludes_pilot_and_shared_numbers():
    rows = [(f"NCT{i:08d}", f"e{i}") for i in range(400)] + [("NCT99999991", "dup"), ("NCT99999992", "dup")]
    o = split.ordered(rows)
    assert len(o) == 400 and o == split.ordered(list(reversed(rows)))


def test_empty_group_dropped():
    g = [{"title": "A", "exposed": 10, "sae": 1}, {"title": "A follow-up", "exposed": 0, "sae": 0}]
    assert len(linkage.drop_empty(g)) == 1


def test_second_parser_check_and_human_draw():
    import human_check
    assert analyse.second_parser_agrees(rec())
    rows = [{"nct": f"N{i}", "sae_differs": i < 50} for i in range(100)]
    s = human_check.draw(rows)
    assert len(s) == 40 and sum(x["sae_differs"] for x in s) == 30 and s == human_check.draw(rows)
