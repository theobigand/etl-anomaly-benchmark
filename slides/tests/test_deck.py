# ruff: noqa: E501
"""Regression tests for the slide generator and its layout checker.

They protect two failures that earlier reviews missed: text colliding on the cover when the
preferred fonts are missing, and six different anomaly types drawn with near-identical pictograms.
The browser-based tests skip when no Chromium binary is available.
"""

import collections
import pathlib
import re
import sys

import pytest

SLIDES = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SLIDES))

import check_layout  # noqa: E402
import deck_lib  # noqa: E402

KINDS = ["missing", "duplicate", "univariate", "multivariate", "drift", "invalid"]
CHROME = check_layout.find_chrome()
needs_chrome = pytest.mark.browser


def _signature(svg):
    """Shape vocabulary of an icon: counts of element types, ignoring colours and coordinates."""
    return collections.Counter(re.findall(r"<(rect|circle|line|path|polyline|polygon|text)\b", svg))


def test_type_icons_differ_in_structure_not_only_colour():
    icons = {k: deck_lib.type_icon(k, 0, 0) for k in KINDS}
    assert len({v for v in icons.values()}) == len(KINDS)
    sigs = {k: _signature(v) for k, v in icons.items()}
    for a in KINDS:
        for b in KINDS:
            if a < b:
                assert sigs[a] != sigs[b], f"{a} and {b} use the same shape vocabulary"


def test_type_icons_carry_a_text_cue_besides_colour():
    for k in KINDS:
        svg = deck_lib.type_icon(k, 0, 0)
        assert len(re.findall(r"<text\b", svg)) >= 2, f"{k} has no word marking the defect"


def test_type_icons_do_not_reuse_the_pad_glyph_motif():
    pad = deck_lib.glyph("missing", 0, 0, 100)
    assert pad not in deck_lib.type_icon("missing", 0, 0)


FIXTURE = """<!doctype html><html><head><meta charset='utf-8'><style>
body{{margin:0}} .slide{{position:relative;width:1280px;height:720px}} .slide>*{{position:absolute}}
</style></head><body>
<section class='slide on'>{body}</section>
<script>{probe}</script></body></html>"""


def _run(tmp_path, body, stress=False):
    page = tmp_path / "page.html"
    page.write_text(
        FIXTURE.format(body=body, probe=(check_layout.HERE / "layout_probe.js").read_text())
    )
    return check_layout.probe(page, CHROME, stress)


@needs_chrome
def test_probe_detects_words_below_the_minimum_size(tmp_path):
    bad = "<p style='left:60px;top:100px;width:600px;font:11px Arial'>A caption that is too small to read</p>"
    assert any(i["kind"] == "small-text" for i in _run(tmp_path, bad))
    ok = "<p style='left:60px;top:100px;width:600px;font:14px Arial'>A caption at the minimum size</p>"
    assert _run(tmp_path, ok) == []


@needs_chrome
def test_probe_detects_text_crowding_the_source_line(tmp_path):
    bad = "<p style='left:60px;top:640px;width:600px;font:20px/1.4 Arial'>Body text that runs down to the footer line</p><div class='src' style='left:60px;top:678px;font:14px Arial'>source line</div>"
    assert any(i["kind"] == "crowds-footer" for i in _run(tmp_path, bad))
    ok = "<p style='left:60px;top:560px;width:600px;font:20px/1.4 Arial'>Body text that ends well above the footer</p><div class='src' style='left:60px;top:678px;font:14px Arial'>source line</div>"
    assert _run(tmp_path, ok) == []


@needs_chrome
def test_probe_detects_a_box_edge_running_through_text(tmp_path):
    # the failure of the routing slide: a stroked box drawn over the caption below it
    bad = "<svg style='left:60px;top:100px' width='500' height='200'><rect x='10' y='10' width='400' height='150' fill='none' stroke='#000' stroke-width='2'/><text x='20' y='164' font-size='18'>a caption cut by the bottom edge</text></svg>"
    assert any(i["kind"] == "box-crosses-text" for i in _run(tmp_path, bad))
    ok = "<svg style='left:60px;top:100px' width='500' height='200'><rect x='10' y='10' width='400' height='150' fill='none' stroke='#000' stroke-width='2'/><text x='20' y='60' font-size='18'>text inside the box</text><text x='20' y='190' font-size='18'>text below the box</text></svg>"
    assert _run(tmp_path, ok) == []


@needs_chrome
def test_probe_detects_text_hidden_behind_a_later_shape(tmp_path):
    # the Linux failure of slide 5: a title that wrapped to a second line behind a diagram panel
    bad = "<p style='left:60px;top:100px;width:500px;font:24px Arial'>A title whose second line is hidden</p><svg style='left:40px;top:90px' width='600' height='80'><rect x='0' y='0' width='600' height='80' fill='#222'/></svg>"
    assert any(i["kind"] == "text-occluded" for i in _run(tmp_path, bad))
    ok = "<svg style='left:40px;top:90px' width='600' height='80'><rect x='0' y='0' width='600' height='80' fill='#222'/></svg><p style='left:60px;top:100px;width:500px;font:24px Arial;color:#fff'>Text drawn over the panel</p>"
    assert _run(tmp_path, ok) == []


@needs_chrome
def test_single_line_titles_shrink_instead_of_wrapping(tmp_path):
    long_title = (
        "A controlled dataset that labels six anomaly types separately and then some more words"
    )
    page = FIXTURE.format(
        body=f"<h2 class='fit1' style='left:64px;top:60px;width:700px;margin:0;font:46px Arial'>{long_title}</h2><p style='left:64px;top:118px;width:700px;font:20px Arial'>Content that starts right below a one-line title</p>",
        probe=(check_layout.HERE / "layout_probe.js").read_text(),
    )
    page = page.replace(
        "<script>",
        "<script>window.fitFlow=function(s){s.querySelectorAll('.fit1').forEach(function(e){var b=parseFloat(getComputedStyle(e).fontSize);e.style.whiteSpace='nowrap';var k=e.clientWidth/e.scrollWidth;e.style.whiteSpace='';if(k<1)e.style.fontSize=b*Math.max(0.72,k)+'px';});};",
        1,
    )
    path = tmp_path / "t.html"
    path.write_text(page)
    assert check_layout.probe(path, CHROME) == []


@needs_chrome
def test_probe_detects_a_rotated_label_leaving_its_svg(tmp_path):
    bad = "<svg style='left:100px;top:100px' width='200' height='100'><text x='2' y='50' font-size='14' transform='rotate(-90 2 50)'>precision</text></svg>"
    assert any(i["kind"] == "outside-svg" for i in _run(tmp_path, bad))


@needs_chrome
def test_probe_detects_overlapping_text(tmp_path):
    bad = "<p style='left:60px;top:100px;width:400px;font:30px Arial'>First block of text</p><p style='left:60px;top:105px;width:400px;font:30px Arial'>Second block of text</p>"
    assert any(i["kind"] == "text-overlap" for i in _run(tmp_path, bad))


@needs_chrome
def test_probe_detects_text_leaving_the_slide(tmp_path):
    bad = "<p style='left:1100px;top:100px;width:400px;font:30px Arial;white-space:nowrap'>Runs past the right edge</p>"
    assert any(i["kind"] == "outside-slide" for i in _run(tmp_path, bad))


@needs_chrome
def test_probe_accepts_clean_and_layered_content(tmp_path):
    ok = "<div style='left:0;top:0;width:1280px;height:720px;background:#333'></div><p style='left:60px;top:100px;width:400px;font:30px Arial'>Text over a background layer</p><p style='left:60px;top:200px;width:400px;font:30px Arial'>Separate block</p>"
    assert _run(tmp_path, ok) == []


def _deck_issues(stress):
    import build_deck

    build_deck.assemble()
    return check_layout.probe(SLIDES / "thesis_progress.html", CHROME, stress)


FONT_IDS = [name for name, _ in check_layout.FONT_MATRIX]


def _deck_issues_for(opts):
    import build_deck

    build_deck.assemble()
    return check_layout.probe(
        SLIDES / "thesis_progress.html", CHROME, opts.get("stress", False), opts.get("fonts")
    )


@needs_chrome
@pytest.mark.parametrize("opts", [o for _, o in check_layout.FONT_MATRIX], ids=FONT_IDS)
def test_cover_and_type_slide_have_no_collisions(opts):
    import build_deck  # noqa: F401

    type_slide = next(i + 1 for i, s in enumerate(deck_lib.SLIDES) if s["role"] == "type-icons")
    issues = [i for i in _deck_issues_for(opts) if i["slide"] in (1, type_slide)]
    assert issues == []


@needs_chrome
@pytest.mark.parametrize("opts", [o for _, o in check_layout.FONT_MATRIX], ids=FONT_IDS)
def test_whole_deck_has_no_layout_issues_in_every_font_configuration(opts):
    assert _deck_issues_for(opts) == []


def test_matrix_cell_text_has_wcag_contrast_on_every_fill():
    worst = min(
        deck_lib.contrast(deck_lib.cividis(i / 100), deck_lib.text_on(deck_lib.cividis(i / 100)))
        for i in range(101)
    )
    assert worst >= 4.5, f"lowest matrix text contrast is {worst:.2f}"


def test_native_pr_curves_are_the_recorded_data():
    d = deck_lib.PR_DATA["datasets"]
    assert set(d) == {"credit_card", "water_quality", "cardio", "synthetic"}
    for ds in d.values():
        for m in ds["methods"].values():
            xs = [p[0] for p in m["points"]]
            assert xs == sorted(xs) and xs[0] == 0.0 and 0.0 <= m["ap"] <= 1.0
    assert round(d["cardio"]["methods"]["isolation_forest"]["ap"], 2) == 0.80


def test_severity_panels_use_only_methods_that_exist_in_the_csv():
    import csv

    methods = {r["method"] for r in csv.DictReader(deck_lib.SEVERITY_CSV.open())}
    svg = deck_lib.severity_panels(
        0, 0, 1152, 318, "dark", {"temporal_drift": [("isolation_forest", "A"), ("drift", "D")]}
    )
    assert {"isolation_forest", "drift"} <= methods and svg.count("<polyline") >= 12 * 3


def _slides_text():
    import build_deck  # noqa: F401  (importing registers the slides)

    return {i + 1: re.sub(r"<[^>]+>", " ", s["body"]) for i, s in enumerate(deck_lib.SLIDES)}


def _slide_text_by_role(role: str) -> str:
    import build_deck  # noqa: F401  (importing registers the slides)

    matches = [s for s in deck_lib.SLIDES if s["role"] == role]
    assert len(matches) == 1, f"expected 1 slide with role={role!r}, found {len(matches)}"
    return re.sub(r"<[^>]+>", " ", matches[0]["body"])


def test_severity_slide_does_not_claim_a_stable_ranking():
    # the paper says the ranking changes with severity; an earlier title said the opposite
    text = _slide_text_by_role("severity").lower()
    assert "stable" not in text and "same families lead the same columns" not in text


def test_pad_plates_state_their_role_and_the_lit_count_is_the_labelled_count():
    import deck_b

    assert len(deck_b.labelled) == 100 and len(deck_b._cells) == 152
    text = _slides_text()
    pool_text = _slide_text_by_role("pool-pads").lower()
    assert "one pad per pool table (152)" in pool_text
    assert "the 100 lit pads are the labelled problems" in pool_text
    assert any("raised pads show the anomalous share" in t.lower() for t in text.values())


# Statements the paper or the committed evidence contradict. Each was on a slide once; the reason is the source.
FORBIDDEN = [
    (
        "do not scale to 284k",
        "paper: LOF and One-Class SVM were expected to be too costly, not measured",
    ),
    ("neither scales", "paper: LOF and One-Class SVM were expected to be too costly, not measured"),
    (
        "do not survive the full fraud",
        "paper: not measured; slide 37 shows LOF finishing 300,000 rows in 133 s",
    ),
    ("pre-registered", "paper: several analyses are post hoc or exploratory"),
    (
        "0.01 &rarr; 0.20",
        "paper: 0.01 to 0.28 on the seed of the table, 0.20 only as a five-seed mean",
    ),
    (
        "0.70 for drift",
        "paper: lowest rank correlation is drift at 0.63 with the seventeen detectors",
    ),
    (
        "Nine of 82",
        "six of the nine modules are not in the 82-module campaign inventory (risk-native-campaign-2026-11-07.json)",
    ),
    ("per-type ranking does not change", "paper: the ranking changes with severity"),
]


@pytest.mark.parametrize("phrase,reason", FORBIDDEN, ids=[f[0] for f in FORBIDDEN])
def test_deck_does_not_repeat_a_claim_the_sources_contradict(phrase, reason):
    import build_deck  # noqa: F401  (importing registers the slides)

    for n, s in enumerate(deck_lib.SLIDES, 1):
        assert phrase not in s["body"], f"slide {n}: {phrase!r} ({reason})"


def test_slide_47_counts_equal_the_final_campaign_archive():
    """Publication drift guard: mutation-governance slide states the archived certified-release figures."""
    import io
    import json
    import tarfile

    archive = (
        SLIDES.parent
        / "docs/thesis-remediation/evidence/release-44303335021/mutation-campaign.tar.gz"
    )
    with tarfile.open(archive) as tar:
        member = next(m for m in tar.getmembers() if m.name.endswith("mutation-campaign.json"))
        analysis = json.load(io.TextIOWrapper(tar.extractfile(member)))["analysis"]
    total, levels, modules = analysis["total"], analysis["levels"], analysis["modules"]
    text = _slide_text_by_role("mutation-governance")
    for figure in (f"{total['eligible']:,}", f"{total['killed']:,}", f"{total['survived']:,}"):
        assert figure in text, f"mutation-governance slide does not state {figure}"
    assert f"{total['timeout']} timed out" in text
    for level in ("L2", "L3", "L4"):
        count = sum(1 for m in modules.values() if m["level"] == level)
        row = levels[level]
        assert (
            level in text and f"{row['raw_score']:.2f}%" in text and f"{row['score']:.2f}%" in text
        )
        assert str(count) in text
    excluded = sum(m.get("equivalent_accepted", 0) for m in modules.values())
    assert f"{excluded}" in text


def test_every_slide_has_a_motion_family_and_a_light_and_no_two_neighbours_repeat_both():
    import build_deck  # noqa: F401  (importing registers the slides)
    import deck_motion

    deck_motion.assign(deck_lib.SLIDES)
    families = {s["motion"] for s in deck_lib.SLIDES}
    assert families <= {"title", "rake", "flow", "chart", "compare", "editorial", "close"}
    assert len(families) >= 6
    assert all(s["lightpos"] in deck_motion.LIGHTS for s in deck_lib.SLIDES)
    pairs = [(s["motion"], s["lightpos"]) for s in deck_lib.SLIDES]
    assert all(a != b for a, b in zip(pairs, pairs[1:], strict=False))
    assert [s["motion"] for s in deck_lib.SLIDES].count("close") == 1
    assert deck_lib.SLIDES[-1]["motion"] == "close"


def test_the_motion_css_has_rules_for_every_family_and_stands_down_for_print_and_reduced_motion():
    css = (SLIDES / "deck_motion.css").read_text()
    for family in ("title", "rake", "flow", "chart", "compare", "editorial", "close"):
        assert f"data-motion={family}]" in css or family in ("flow", "chart"), family
    assert "@media (prefers-reduced-motion:reduce)" in css
    printed = css[css.index("@media print") :]
    assert "animation:none!important" in printed
    assert "filter:none" in printed and "text-shadow:none" in printed
    # nothing that would hide an element is outside body.anim or the print and reduced rules
    outside = css[: css.index("@media screen{\n  /* the light arrives")]
    rules = "\n".join(line for line in outside.splitlines() if not line.startswith("@keyframes"))
    assert "opacity:0" not in rules


def test_the_generated_deck_carries_its_motion_metadata_and_only_animates_when_allowed():
    html = (SLIDES / "thesis_progress.html").read_text()
    slides = html.count("class='slide")
    assert slides > 0
    assert html.count("data-motion='") == slides
    assert html.count("data-variant='") == slides and html.count("data-side='") == slides
    assert "--lx:" in html and "--sx:" in html
    assert "document.body.classList.add('anim')" in html
    assert "location.search" in html and "prefers-reduced-motion: reduce" in html


@needs_chrome
def test_probe_normalizes_font_size_when_stage_is_scaled(tmp_path):
    probe_js = (check_layout.HERE / "layout_probe.js").read_text()
    tpl = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        "body{{margin:0}} #stage{{width:1280px;height:720px;transform-origin:0 0;transform:scale(0.85)}}"
        ".slide{{position:relative;width:1280px;height:720px}} .slide>*{{position:absolute}}"
        "aside.notes{{display:none}}</style></head><body><div id='stage'>"
        "<section class='slide on'>{body}<aside class='notes'>tiny hidden note</aside></section>"
        "</div><script>{probe}</script></body></html>"
    )
    ok_page = tmp_path / "ok.html"
    ok_page.write_text(
        tpl.format(
            body="<p style='left:60px;top:100px;width:600px;font:14px Arial'>Stage-scaled readable caption</p>",
            probe=probe_js,
        )
    )
    assert check_layout.probe(ok_page, CHROME) == []

    bad_page = tmp_path / "bad.html"
    bad_page.write_text(
        tpl.format(
            body="<p style='left:60px;top:100px;width:600px;font:11px Arial'>Too small even after scale normalization</p>",
            probe=probe_js,
        )
    )
    assert any(i["kind"] == "small-text" for i in check_layout.probe(bad_page, CHROME))


def test_every_slide_carries_non_empty_speaker_notes():
    import build_deck  # noqa: F401

    assert len(deck_lib.SLIDES) == 32
    for idx, s in enumerate(deck_lib.SLIDES, 1):
        assert s.get("notes", "").strip(), f"slide {idx} ({s['sec']}) is missing speaker notes"
    html = (SLIDES / "thesis_progress.html").read_text()
    assert html.count("<aside class='notes'>") == len(deck_lib.SLIDES)


def test_swiss_monograph_deck_has_zero_badge_pills_and_zero_em_dashes():
    import build_deck  # noqa: F401

    css = (SLIDES / "deck.css").read_text()
    assert ".badge" not in css
    for idx, s in enumerate(deck_lib.SLIDES, 1):
        assert "badge" not in s["body"], f"slide {idx} contains forbidden badge pill"
        assert "\u2014" not in s["body"] and "&mdash;" not in s["body"], f"slide {idx} has em dash"
        assert "\u2014" not in s["notes"], f"slide {idx} speaker notes have em dash"
