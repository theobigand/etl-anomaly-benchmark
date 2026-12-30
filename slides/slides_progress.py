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
    found = [
        chrono[k, "within_limit"] for k in ("distribution_distance", "knn", "isolation_forest")
    ]
    n_time = found[0]["sources"]

    def span(order):
        values = [100 * r[order]["mean"] for r in found]
        return min(values), max(values)

    mix, order = span("exchangeable"), span("recorded")
    summary = _report("unseen_constraints_2026-12-30")["summary"]
    unread = summary["kept"]
    declared = 100 * summary["declared only"]["coverage"]["mean"]

    def reuse(key, notes, **over):
        deck.slides.append(dict(by_key[key], notes=notes, **over))

    title = by_key["title"]["body"]
    for old, new in (
        ("Master thesis defence", "Thesis progress report · December 2026"),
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
            "[step 1] About six to seven months remain, so this is a stage, not a conclusion. I will cover the question, what is built, three findings, where the work stands and what comes next.",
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
            "Deequ, Redyuk et al., Gate",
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
            "BART; Jung et al.",
            "how errors are made shapes results",
        ],
    ]
    deck.add(
        "related",
        "paper",
        "State of the art",
        "Each line of work answers part of the question",
        table(["Line of work", "Examples", "What it shows"], rows, "l")
        + '<div class="abs" style="left:80px;top:740px;width:1440px;font-size:24px">This thesis combines them for data-quality checks: a unit per data shape, the information each method reads, a stated operating point and the source as the unit of inference. The literature search was not systematic.</div>',
        [
            "What is already known. Tools such as Deequ validate data as it arrives, and some research learns checks from past batches. Work on error detection finds that no single tool wins, and that tools differ by what they are allowed to read.",
            "Large detector benchmarks show that the best method depends on the data. Other work, on supervised learning, shows that rankings change with the tasks chosen, and for outlier detection that choosing a model without labels did not work well. Finally, when real labels are missing, how you create errors shapes what you measure.",
            "What I add is not a new detector. It is putting these together for data-quality checks and stating, for each comparison, what was read and at which operating point. I did not run a systematic review, and I read several of these works only in part.",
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
            "Inject versioned faults into real data; read natural faults",
        ],
        [
            "Can a threshold set on past data be kept?",
            "Evaluate in time order and on revised references",
        ],
        ["What does detection cost?", "Time runs one at a time"],
    ]
    deck.add(
        "questions",
        "paper",
        "Questions and method",
        "Four research questions",
        table(["Question", "How it is studied"], rows, "l")
        + '<div class="abs" style="left:80px;top:660px;font-size:24px">Protocols are recorded before runs; negative results are kept; the source, not the row, is the unit of inference.</div>',
        [
            "There are four questions. Which family of detectors finds more faults. Which fault mechanisms each one sees. Whether a threshold chosen on past data still holds later. And what it costs.",
            "Because real labelled ETL faults are rare, most experiments inject controlled faults into real public data. Detectors are compared at the same number of alerts, so none wins by alerting more. Protocols are written before runs, and results that go against the idea are kept.",
        ],
        layout="table",
    )

    rows = [
        [
            "Corpus",
            f"{n_g} public datasets in {n_c} linked clusters; {d.EVALUATED} evaluated",
            "built",
        ],
        [
            "Benchmark",
            "five evaluation protocols: rows, time windows, event sequences, relations, nested paths; plus whole loads",
            "built",
        ],
        ["Detectors", "rules, classical and neural methods behind one interface", "built"],
        [
            "Platform",
            "data engineering, orchestration, MLOps, observability, incident analysis, analytics",
            "synthetic data only",
        ],
        [
            "Assurance",
            f"{d.F['verification']['fast_tests']} fast tests and mutation testing on the code",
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

    reuse(
        "ranking",
        [
            "First finding: no family wins in general. These are the same tables and faults, read three ways.",
            "[step 1] Averaging every member of each family, rules lead classical detectors by about nineteen points of recall.",
            "[step 2] Choosing each family's member on other tables, as a deployment would, there is no clear difference, which does not show that the two are equivalent.",
            "[step 3] Picking the best member after seeing the results, classical detectors lead. Part of this is family size, seven classical detectors against two rules: with two members per family, rules lead whichever way the member is chosen. So the conclusion depends on how the question is asked. With family averages the fault mechanism changes it too: a thirty-fold scale error favours rules, a small shift favours learned detectors. Twenty-five tables, from one platform, several with no stated origin, so the intervals are descriptive. Injected faults, exploratory.",
        ],
        title="Finding 1: the ranking depends on how it is asked",
    )

    reuse(
        "etl-faults",
        [
            "Second finding: on real faults, generic detectors are weak. These are processing errors that an open energy pipeline fixed, recovered from its public releases. Averaged over six incidents, four generic detectors stay close to chance; each finds one or two, mostly where values are missing, and none can score a row that is not there. The labels are differences between two releases of one producer.",
            "What helped was something to compare with: the previous release, the source form, the input tables. Those checks were written after the faults were known, so they are case studies. On a second producer, a statistics office, detectors were weak as well, and, when they were also given the previous release, worst where that release already held the error.",
        ],
        title="Finding 2: generic detectors are weak on real pipeline faults",
    )

    rows = [
        [
            "A history that already holds the fault",
            f"{same:,} of {held:,} wrong values that existed one release earlier were already the same there (one statistics office)",
        ],
        [
            "Threshold set on 40 clean loads",
            f"false alerts within twice the target in {mix[0]:.0f} to {mix[1]:.0f}% of shuffled histories, {order[0]:.0f} to {order[1]:.0f}% in time order ({n_time} sources; three learned or distance detectors)",
        ],
        [
            "Accounting relations: declared, plus period sums inferred from history",
            f"cover on average {100 * unread['coverage']['mean']:.0f}% of an incident's wrong values over {unread['coverage']['clusters']} incidents not examined before (declared alone {declared:.0f}%); inconclusive",
        ],
        [
            "Sources that are later revised",
            "no single threshold rule worked for all four producers",
        ],
        ["Combining or selecting detectors", "no gain shown at the same number of alerts"],
    ]
    deck.add(
        "limits-found",
        "paper",
        "Finding 3",
        "Finding 3: references and thresholds fail in identifiable ways",
        table(["What was relied on", "What happened"], rows, "l")
        + '<div class="abs" style="left:80px;top:745px;font-size:22px">Exploratory, with different data per row; some rest on a single producer.</div>',
        [
            "Third finding: the things a check relies on can fail, and we can say how.",
            "A history that already contains the error makes the error look normal. A threshold set on past loads does not hold as well when loads are read in their recorded order. Documented accounting relations help only where they cover the wrong value. Sources that revise their own figures break a simple comparison. And combining detectors did not help. These negative results are part of the contribution. Each rests on limited data, sometimes a single producer.",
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
                "Rankings depend on the protocol",
                "What is read bounds what is found",
                "References and thresholds can fail",
                "A way to order the conditions of detection",
            ],
        ),
        (
            "Not established",
            "fault",
            [
                "Any confirmed result",
                "That one family is better",
                "Performance in production",
                "The account as a predictor",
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
            f"The planned confirmatory test needs about {d.PROG['required']} independent clusters; at most {d.PROG['usable_cap']} unused ones remain ({d.PROG['strict_cap']} strictly eligible). The reserve stays sealed.",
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
            "[step 2] Supported, at an exploratory level: the three findings.",
            f"[step 3] Not established: nothing is confirmed. The planned test, for a difference of five points of recall, needs about {d.PROG['required']} independent clusters under its assumptions; at most {d.PROG['usable_cap']} unused ones remain, {d.PROG['strict_cap']} strictly eligible, so I kept that data sealed instead of running an underpowered test.",
        ],
        steps=3,
        layout="three columns",
    )

    rows = [
        ["1", "Read and tighten the whole manuscript", "clear argument, no overclaim"],
        [
            "2",
            "Take in feedback on scope and framing; rehearse",
            "this presentation is a first step",
        ],
        ["3", "Look for more independently documented real faults", "the main evidence gap"],
        ["4", "Score alerts already recorded, when fixes are published", "a genuine forward test"],
        ["5", "Decide whether a confirmatory study is feasible", "currently it is not"],
    ]
    deck.add(
        "next",
        "paper",
        "Next steps",
        "What comes next, in order of priority",
        table(["", "Work", "Why"], rows, "l")
        + '<div class="abs" style="left:80px;top:700px;font-size:24px">Your view is welcome: is an exploratory study of when rankings change a sound scope for the thesis?</div>',
        [
            "In the months that remain, in order of priority. First, read and tighten the manuscript myself. Second, take in your feedback and rehearse. Third, the main gap: more real, documented faults from independent producers. Fourth, I have recorded the alerts of my checks on one public release, before any fix was known; when fixes are published I can score them. Fifth, decide whether a confirmatory study is possible; today it is not.",
            "I would welcome your view on one question: is an exploratory study of when detector rankings change a sound scope for this thesis? Thank you.",
        ],
        layout="table",
    )
    return deck.slides
