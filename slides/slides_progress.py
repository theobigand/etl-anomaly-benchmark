"""The ten-minute progress report: where the thesis stands and what comes next.

Built as its own presentation (presentation-10min). Figures shared with the full deck are reused by key;
every number is read from committed evidence.
"""
# ruff: noqa: E501, F403, F405  (deck authoring style, as the other slide sources)

import json
from pathlib import Path

import kit
from kit import *
from slides_c import table
from slides_x import RANKING_FOOT

EVIDENCE = Path(__file__).resolve().parents[1] / "verification/evidence"


def _report(name):
    return json.loads((EVIDENCE / name / "report.json").read_text())


def build(by_key, d):
    deck = kit.Deck()
    n_g, n_c = d.R["groups_acquired"], d.R["clusters_total"]
    ons = [c for c in _report("ons_incidents_2026-12-29")["cases"] if c.get("primary_cells")]
    same, held = sum(c["wrong_as_before"] for c in ons), sum(c["wrong_held_before"] for c in ons)
    chrono = {
        (r["detector"], r["measure"]): r
        for r in _report("chronological_calibration_2026-12-27")["summary"]
        if r["n"] == 40 and r["class"] == "observation_time"
    }
    n_time = chrono["knn", "false_alert_rate"]["sources"]

    def alerts(order):
        values = [
            100 * chrono[k, "false_alert_rate"][order]["mean"]
            for k in ("distribution_distance", "knn", "isolation_forest", "constraint_rules")
        ]
        return f"{min(values):.0f} to {max(values):.0f}%"

    summary = _report("unseen_constraints_2026-12-30")["summary"]
    unread = summary["kept"]
    declared = 100 * summary["declared only"]["coverage"]["mean"]

    def reuse(key, notes, **over):
        deck.slides.append(dict(by_key[key], notes=notes, **over))

    title = by_key["title"]["body"]
    for old, new in (
        ("Master thesis defence", "Progress report · December 2026"),
        (
            "A benchmark protocol and an observable data platform, with the scientific evidence kept apart from the engineering.",
            "What has been built, what the evidence supports so far, what it does not, and what comes next.",
        ),
    ):
        assert old in title, old
        title = title.replace(old, new)
    reuse(
        "title",
        [
            "Good morning. This is a progress report on my master's thesis, about which faults in the data of an ETL pipeline can be detected, and how far a benchmark of detectors can be trusted.",
            "[step 1] About six to seven months remain, so this is a stage, not a conclusion. I will cover the problem, existing work, the questions, what is built, three findings, where the work stands and what comes next.",
        ],
        body=title,
    )

    reuse(
        "silent",
        [
            "The starting point. Many data-quality checks look at rows: a value out of range, a missing field, a bad code. But a load can be wrong while every row in it is valid.",
            "[step 1] Here are fourteen loads seen row by row. Each dot looks fine. The dashed circles are rows that never arrived.",
            "[step 2] The same loads, summarised by how many rows arrived.",
            "[step 3] One load is short. What you read decides which faults you can see. That is the thread of the thesis. This is a schematic, not data.",
        ],
        section="Problem",
        kicker="Problem",
    )

    rows = [
        [
            "Data validation",
            "Deequ; Redyuk et al.; Shankar et al.",
            "checks and alerts on new batches",
        ],
        [
            "Error detection",
            "Abedjan et al., REIN",
            "no single tool dominates",
        ],
        [
            "Detector benchmarks",
            "ADBench; TSB-AD; Bouman et al.",
            "the best method depends on the data",
        ],
        [
            "Rankings and selection",
            "Dehghani et al.; Ma et al.",
            "rankings depend on tasks; label-free selection is hard",
        ],
        [
            "Error generation",
            "BART error generator; Jung et al.",
            "how errors are made shapes results",
        ],
    ]
    deck.add(
        "related",
        "paper",
        "State of the art",
        "Each line of work answers part of the question",
        table(["Line of work", "Examples", "What it shows"], rows, "l")
        + '<div class="abs" style="left:80px;top:740px;width:1440px;font-size:24px">No single ingredient is new. New in combination, as far as the works read show: an equal number of alerts, explicit inputs for each method, and documented real faults. Search not yet systematic.</div>',
        [
            "What is already known. Tools such as Deequ validate data as it arrives, and some research learns checks from past batches. Work on error detection finds that no single tool wins, and that tools differ by what they are allowed to read.",
            "Large detector benchmarks show that the best method depends on the data. Other work, on supervised learning, shows that rankings change with the tasks chosen, and for outlier detection that choosing a model without labels did not work well. Finally, when real labels are missing, how you create errors shapes what you measure.",
            "What I add is not a new detector. It is putting these together for data-quality checks and stating, for each comparison, what was read and at which operating point. The search was not systematic; completing it is in my plan.",
        ],
        layout="table",
    )

    rows = [
        [
            "Which detector family finds more faults: rules, classical or neural?",
            "Compare at the same number of alerts",
        ],
        [
            "Which fault mechanisms does each family see?",
            "Inject controlled faults into real data; study faults producers corrected",
        ],
        [
            "Does a threshold set on past data still hold later?",
            "Evaluate in time order and against sources that revise themselves",
        ],
        ["What does detection cost?", "Measure run time, one job at a time"],
    ]
    deck.add(
        "questions",
        "paper",
        "Questions and method",
        "Four research questions",
        table(["Question", "How it is studied"], rows, "l")
        + '<div class="abs" style="left:80px;top:660px;font-size:24px">Protocols are generally recorded before runs; later analyses are identified; negative results are kept; results are averaged per source.</div>',
        [
            "There are four questions. Which family of detectors finds more faults. Which fault mechanisms each one sees. Whether a threshold chosen on past data still holds later. And what it costs.",
            "Because real labelled ETL faults are rare, most experiments inject controlled faults into real public data. Detectors are compared at the same number of alerts, so none wins by alerting more. Protocols are generally written before runs, later analyses are identified as such, and results that go against the idea are kept.",
        ],
        layout="table",
    )

    rows = [
        [
            "Corpus",
            f"{n_g} datasets in {n_c} clusters of shared origin, {d.EVALUATED} evaluated in the first studies; later studies add 25 tables and public release histories",
            "built",
        ],
        [
            "Benchmark",
            "five evaluation protocols: rows, time windows, event sequences, relations, document paths; plus whole loads",
            "built",
        ],
        [
            "Detectors",
            "rules (z-score, IQR), classical (Isolation Forest, LOF, kNN, ECOD) and neural (autoencoder, LUNAR), one interface",
            "built",
        ],
        [
            "Platform",
            "data engineering, orchestration, MLOps, observability, incident analysis, analytics",
            "synthetic data only",
        ],
        [
            "Assurance",
            f"{d.F['verification']['fast_tests']:,} fast tests and mutation testing on the code",
            "code, not science",
        ],
        ["Writing", "full manuscript draft and presentations", "draft"],
    ]
    deck.add(
        "built",
        "paper",
        "What exists",
        "A benchmark, a platform around it and a draft manuscript",
        table(["Part", "Content", "State"], rows, "l"),
        [
            f"What exists today. A corpus of {n_g} public datasets, grouped into {n_c} clusters so that datasets with an identified common origin are not counted as independent. Unknown origins can still link some of them. {d.EVALUATED} of them have been evaluated.",
            "A benchmark with a protocol for each shape of data, because a flat table fails by row and a log fails by sequence. Around it, a platform that shows the engineering side: pipelines, orchestration, model tracking, observability and incident analysis. It runs on synthetic data, so it is not a source of scientific findings.",
            "The code is tested, which says something about the software and nothing about the science. There is also a complete draft of the manuscript.",
        ],
        layout="table",
    )

    foot = TW(0, 530, RANKING_FOOT, 24, 112, "tx m")
    short = TW(
        0,
        530,
        "25 OpenML tables; one column multiplied by ten; top 1% of rows flagged; 95% intervals. "
        "Two value rules (z-score, IQR) against seven classical detectors: with two each, rules lead by 16.6 to 17.5 points however chosen. "
        "Neural averages beat rules (58 against 46% recall); two cost 13 and 74 times a z-score rule. Exploratory.",
        24,
        112,
        "tx m",
    )
    ranking = by_key["ranking"]["body"]
    assert foot in ranking
    reuse(
        "ranking",
        [
            "First finding: no family wins in general. These are the same tables and the same fault, one column multiplied by ten, read three ways.",
            "[step 1] Averaging every member of each family, rules lead classical detectors by about nineteen points of recall.",
            "[step 2] Choosing each family's member on other tables, as a deployment would, there is no clear difference, which does not show that the two are equivalent.",
            "[step 3] Picking the best member after seeing the results, classical detectors lead, but this compares the best of seven with the best of two. With two members per family, rules lead by about seventeen points under each way of choosing. Family size is part of the result.",
            "On average the neural detectors, at default settings, found more than the rules here, but they cost far more, about thirteen times a simple rule for an autoencoder and seventy times for LUNAR, timed on other tables.",
        ],
        title="Finding 1: which family leads depends on which detectors represent it",
        body=ranking.replace(foot, short),
    )

    reuse(
        "etl-faults",
        [
            "Second finding: on real faults, generic detectors are weak. These are processing errors that an open energy pipeline fixed, recovered from its public releases. Averaged over six incidents, four generic detectors stay close to chance; each finds one or two, mostly where values are missing, and none can score a row that is not there. The labels are differences between two releases of one producer.",
            "What helped was something to compare with: the previous release, the source form, the input tables. Those checks were written after the faults were known, so they are case studies. On a second producer, a statistics office, detectors were weak as well, and, when they were also given the previous release, worst where that release contained the same value.",
        ],
        title="Finding 2: on documented faults of real producers, generic detectors were weak",
    )

    rows = [
        [
            "A history containing the same value",
            f"{same:,} of {held:,} later-corrected values ({100 * same / held:.0f}%) were unchanged from the previous release (one statistics office)",
        ],
        [
            "A threshold set on 40 clean past loads, for 5% false alerts",
            f"on {n_time} time-ordered sources, four detectors: {alerts('recorded')} false alerts in time order, {alerts('exchangeable')} when shuffled",
        ],
        [
            "Accounting relations: declared, plus period sums inferred from history",
            f"cover on average {100 * unread['coverage']['mean']:.0f}% of an incident's corrected values (declared alone {declared:.0f}%), over {unread['coverage']['clusters']} unseen incident groups; inconclusive",
        ],
        [
            "A copy of the source that is later revised",
            "flagging any difference works where revisions are rare, but fires on every load where they are routine (injected losses, four producers)",
        ],
        ["Combining or selecting detectors", "no gain shown at the same number of alerts"],
    ]
    deck.add(
        "limits-found",
        "paper",
        "What checks rely on",
        "Finding 3: references, thresholds and combinations fail in identifiable ways",
        table(["What was relied on", "What happened"], rows, "l")
        + '<div class="abs" style="left:80px;top:745px;font-size:22px">Exploratory, with different data per row; some rest on a single producer.</div>',
        [
            "Third finding: the things a check relies on can fail, and we can say how.",
            "A comparison with the previous release cannot flag a value that has remained unchanged, even if it is corrected later. A threshold set on past loads raises more false alerts than planned when the data change over time. Documented accounting relations help only where they cover the wrong value. Sources that revise their own figures break a simple comparison. And combining detectors did not help. These negative results are part of the contribution. Each rests on limited data, sometimes a single producer.",
        ],
        layout="table",
    )

    cols = [
        (
            "Done",
            "ok",
            [
                "Corpus, protocols and detectors",
                "Exploratory studies, injected and natural faults",
                "Platform on synthetic data",
                "Draft manuscript",
            ],
        ),
        (
            "Supported so far",
            "data",
            [
                "Rankings depend on how the comparison is set up",
                "What is read bounds what is found",
                "References and thresholds can fail",
                "Detection depends on inputs, references and thresholds",
            ],
        ),
        (
            "Not established",
            "fault",
            [
                "Any confirmed result",
                "That one family is better",
                "Performance in production",
                "That these conditions predict detection rates",
            ],
        ),
    ]
    sv = ""
    for i, (head, role, items) in enumerate(cols):
        x = i * 490
        sv += G(
            rect(x, 0, 460, 8, role)
            + T(x, 70, head, 38, f"t-{role}", w=700)
            + "".join(
                TW(x, 140 + 104 * k, item, 27, 30, "tx", lh=34) for k, item in enumerate(items)
            ),
            i + 1,
            "rise",
        )
    sv += G(
        T(
            0,
            600,
            f"A 5-point recall test needs about {d.PROG['required']} clusters; the reserve has at most {d.PROG['usable_cap']} unexposed. Later candidates: still too few.",
            26,
            "tx",
        ),
        3,
        "fade",
    )
    deck.add(
        "standing",
        "paper",
        "Where it stands",
        "All findings so far are exploratory",
        svg(1440, 620, sv, "What is done, supported and not established", 80, 230),
        [
            "Where I stand.",
            "[step 1] Built: the corpus, the protocols, the detectors, many studies, the platform and a draft.",
            "[step 2] Supported, at an exploratory level: the three findings, and a synthesis that puts them in order.",
            f"[step 3] Not established: nothing is confirmed. The planned test, for a difference of five points of recall, needs about {d.PROG['required']} independent clusters under its assumptions. The reserve set aside for it has at most {d.PROG['usable_cap']} unused and unexposed, {d.PROG['strict_cap']} strictly eligible. A later list of candidates is larger, about two hundred, but their independence and eligibility are not established, and it is still far short, so I kept the reserve sealed instead of running an underpowered test.",
        ],
        steps=3,
        layout="three columns",
    )

    rows = [
        [
            "1",
            "Test finding 1 where it is weakest",
            "a registered equal-size test, a second repository",
        ],
        ["2", "Find more independently documented real faults", "the main evidence gap"],
        [
            "3",
            "Test fuller accounting relations on unseen incidents",
            "finding 3 left this open",
        ],
        [
            "4",
            "Score alerts recorded before any fix, once fixes are published",
            "a genuine forward test",
        ],
        ["5", "Decide on confirmation, or state the limit", "416 needed; candidates still too few"],
        ["6", "Complete the literature search; revise with your feedback", "scope and framing"],
    ]
    deck.add(
        "next",
        "paper",
        "Next steps",
        "What comes next, in order of priority",
        table(["", "Work", "Why"], rows, "l")
        + '<div class="abs" style="left:80px;top:700px;font-size:24px">Your view is welcome: is an exploratory account of when ETL faults are detectable, and when rankings hold, a sound scope?</div>',
        [
            "In the months that remain, in order of priority. First, test the ranking result where it is weakest, with equal family sizes and a second platform. Second, the main gap: more real, documented faults from independent producers. Third, fuller producer relations on new incidents. Fourth, score the alerts I recorded on a public release before any fix was known. Then decide on a confirmatory study, finish the literature search and revise the manuscript with your feedback.",
            "I would welcome your view on one question: is an exploratory account of when faults are detectable, and when rankings hold, a sound scope for this thesis? Thank you.",
        ],
        layout="table",
    )
    return deck.slides
