"""Slides 1 to 16: problem, questions, corpus, experimental design, detectors, evaluation."""
from kit import *
import math


def build(deck, d):
    R, F = d.R, d.F
    n_g, n_c, n_p = R["groups_acquired"], R["clusters_total"], R["participations"]
    CATV = {c: R["by_category"][c]["groups"] for c in d.CATS}

    # ---------------------------------------------------------------- 1 title
    rings = (G(f'<circle cx="1370" cy="470" r="380" class="f-data"/>', 1, "pop", d=0) +
             G(f'<circle cx="1370" cy="470" r="255" class="f-fault"/>', 1, "pop", d=120) +
             G(f'<circle cx="1370" cy="470" r="125" style="fill:#0d0f3a"/>', 1, "pop", d=240))
    body = (svg(1600, 900, rings, "Concentric yellow, coral and ink circles", 0, 0) +
            '<div class="abs" style="left:80px;top:140px;width:800px"><div class="tag t-data">ESILV M2 Data and AI · Master thesis defence</div>'
            '<div style="font:700 66px/1.04 var(--head);letter-spacing:-.02em;margin-top:34px">When detector rankings change in ETL data quality benchmarks</div>'
            '<div class="lead" style="margin-top:40px;width:760px">A benchmark protocol and an observable data platform, with the scientific evidence kept apart from the engineering.</div>'
            '<div class="mono" style="margin-top:58px;font-size:22px;color:var(--mut)">Théo Bigand</div></div>')
    deck.add("title", "blue", "Thesis defence", None, body, [
        "Good morning. The thesis asks which data-quality faults a detector can see in the data loads of an ETL pipeline, and how to measure that without fooling ourselves.",
        "It has two halves that I keep apart on purpose. One half is a benchmark: a corpus of public data sources, five evaluation protocols and a set of detectors. The other half is a platform around it: data engineering, orchestration, MLOps, observability, AIOps and analytics.",
        "I will tell you plainly which parts have produced scientific results and which have not. The short version: the instrument is built and checked, the sealed scientific run has not been done.",
        "[step 1] The three circles are only a visual anchor for the opening. They carry no data.",
    ], steps=1, layout="title", status=False)

    # ---------------------------------------------------------------- 2 silent
    n_b, x0, dx, bad = 14, 330, 86, 8
    rows_ = ""
    bars_ = ""
    for b in range(n_b):
        cx = x0 + b * dx
        have = 5 if b == bad else 8
        for r in range(8):
            cy = 300 + r * 25
            if r < have:
                rows_ += G(f'<circle cx="{cx}" cy="{cy}" r="9" class="f-fg"/>', 1, "pop", d=min(b * 20, 260))
            else:
                rows_ += G(f'<circle cx="{cx}" cy="{cy}" r="9" class="k2 s-fault f-none dash" style="stroke-dasharray:4 4"/>', 1, "pop", d=min(b * 20, 260))
        hgt = 170 * have / 8
        bars_ += G(f'<rect x="{cx-26}" y="{790-hgt}" width="52" height="{hgt}" class="f-data"/>', 2, "gy", d=min(b * 20, 260))
    ann = (G(f'<rect x="{x0+bad*dx-26}" y="{790-170*5/8}" width="52" height="{170*5/8}" class="f-fault"/>', 3, "pop") +
           G(f'<rect x="{x0+bad*dx-26}" y="{790-170}" width="52" height="{170*3/8}" class="k s-fault f-none dash"/>', 3, "pop") +
           G(T(x0 + 3 * dx, 560, "This load is short.", 30, "t-fault") + T(x0 + 3 * dx, 594, "Every row that arrived is valid.", 24, "tx"), 3, "left"))
    body = svg(1500, 560, (T(0, 336, "Row view", 30) + T(0, 368, "each row looks plausible", 22, "tx m") +
                           T(0, 690, "Batch view", 30) + T(0, 722, "rows that arrived per load", 22, "tx m") +
                           f'<path d="M{x0-50} 792H{x0+13*dx+50}" class="k s-fg" style="stroke-width:3"/>' +
                           rows_ + bars_ + ann +
                           T(0, 868, "Schematic of fourteen consecutive loads, not measured data.", 22, "tx m")), "Schematic: fourteen loads seen by row and by batch; one load is short", 80, -60)
    deck.add("silent", "blue", "Research problem", "A load can fail while every row looks plausible", body, [
        "The problem starts from a plain observation. Most data-quality checks look at rows: a value out of range, a missing field, a bad code. A batch can be wrong without any single row being wrong. A partial load drops a third of the records, and every remaining record is perfectly valid.",
        "[step 1] Fourteen consecutive loads, seen row by row. Each dot is a row, and each dot looks fine. The dashed circles are rows that never arrived.",
        "[step 2] The same loads, summarised by how many rows arrived. At this level the picture changes.",
        "[step 3] One load is short. The unit at which you look decides which faults you can see. That is the thread of the whole thesis. The figure is a schematic, not data.",
    ], steps=3, frames=(1, 2), layout="two-lane schematic")

    # ---------------------------------------------------------------- 3 gap
    cs = [(650, 450, "data", "A"), (950, 450, "alt", "B"), (800, 625, "ok", "C")]
    circ = "".join(G(f'<circle cx="{x}" cy="{y}" r="185" class="k s-{r}" style="stroke-width:6"/>', i + 1, "pop") for i, (x, y, r, _) in enumerate(cs))
    mid = G(shape("d", 800, 525, 30, "fault") + cross(800, 525, 13, "bg", 5) + path("M770 525H470", "fault", sw=3), 4, "pop")
    lab = (G(TL(455, 330, ["Offline detector", "benchmarks"], 30, 36, "t-data", "end") + TL(455, 410, ["rank detectors by one", "aggregate score on tables"], 24, 30, "tx", "end"), 1, "left") +
           G(T(1170, 330, "Declarative rules", 30, "t-alt") + TL(1170, 372, ["check schema and constraints", "by row or by column"], 24, 30, "tx"), 2, "right") +
           G(T(1030, 740, "Runtime observability", 30, "t-ok") + TL(1030, 782, ["collect logs, traces, metrics", "and tell you that something ran"], 24, 30, "tx"), 3, "right") +
           G(T(455, 520, "The gap:", 30, "t-fault", "end") + T(455, 556, "silent batch-level faults", 26, "", "end"), 4, "rise"))
    body = svg(1600, 900, circ + mid + lab, "Three overlapping circles: benchmarks, rules and observability; their overlap is silent batch-level faults", 0, 0)
    deck.add("gap", "ink", "Motivation", "Three practices each see part of the problem", body, [
        "Today three practices touch ETL data quality, and they are usually separate.",
        "[step 1] Offline benchmarks of anomaly detectors rank methods on tables, with one aggregate score.",
        "[step 2] Declarative validation rules, such as Great Expectations or dbt tests, check schemas and constraints. They do not rank anything.",
        "[step 3] Runtime observability collects logs, traces and metrics and tells you that a job ran or failed.",
        "[step 4] Between them sits a gap: a load whose rows look valid but whose content is wrong at the level of the batch. No single practice is built to measure how well each detector family finds those faults, and that is the gap this thesis addresses.",
    ], steps=4, layout="venn")

    # ---------------------------------------------------------------- 4 faults
    stations = [("Extract", [("stale_batch", "an old extract is loaded again"), ("distribution_shift", "the source population changes")]),
                ("Transform", [("null_spike", "missing values jump"), ("schema_drop", "a column disappears"), ("unit_change", "values are rescaled"), ("silent_corruption", "values wrong, form intact")]),
                ("Load", [("partial_load", "part of the batch is lost"), ("duplicate_load", "the batch lands twice")])]
    assert {n for _, ops in stations for n, _ in ops} == d.batch_ops
    cw, gap = 410, 105
    inner = ""
    for i, (nm, ops) in enumerate(stations):
        x = i * (cw + gap)
        st = G(pill(x, 0, cw, 84, nm, "data", 32), i + 1, "rise")
        if i < 2:
            st += G(arrow(x + cw + 8, 42, x + cw + gap - 8, 42, "fg", 5), i + 1, "draw", extra='pathLength="1"')
        for kx, (op, gl) in enumerate(ops):
            y = 160 + kx * 96
            foc = op == "silent_corruption"
            ic = shape("d", x + 20, y - 8, 11, "fault") + cross(x + 20, y - 8, 5, "bg", 3)
            st += G(ic + T(x + 52, y, op.replace("_", " "), 28, "t-fault" if foc else "") + T(x + 52, y + 32, gl, 22, "tx m"), i + 1, "rise", d=60 + kx * 70)
        inner += st
        hl = G(f'<rect x="{(cw+gap)-12}" y="{160+3*96-40}" width="{cw+24}" height="88" rx="14" class="k s-fault" style="stroke-width:4"/>', 4, "pop")
    cap = G(T(0, 540, "Placement on the ETL path is the author's reading, for orientation. Operators are those registered for the temporal-batch path.", 22, "tx m"), 1, "fade")
    body = svg(1440, 560, inner + hl + cap + G(T(0, 584, "The ringed one is the hardest to see: nothing in any single row betrays it.", 26, "t-fault"), 4, "rise"), "Eight batch-level fault operators placed on extract, transform and load", 80, 236)
    deck.add("faults", "paper", "Motivation", "Eight batch-level faults enter at three ETL stages", body, [
        "To study detectors you need faults you control. The registry defines eight batch-level operators. I placed them where in an ETL path they would typically arise. That placement is my own reading, to give you a picture, not a measured classification.",
        "[step 1] Extract: a stale batch is loaded again, or the source population shifts.",
        "[step 2] Transform: nulls spike, a column disappears, units change, or values are corrupted while the form stays intact.",
        "[step 3] Load: part of the batch is lost, or the batch lands twice.",
        "[step 4] Silent corruption is the one to remember. The eight operators are not equally hard to see, and that is by design.",
    ], steps=4, layout="stage diagram")

    # ---------------------------------------------------------------- 5 research questions
    rq = [("Families", "Behind one interface, how do rule, classical and neural detectors compare, and does a larger registry change the answer?"),
          ("Faults", "Which fault types does each family see, and does that profile survive a new generator, other magnitudes and real tables?"),
          ("Threshold", "How far do conclusions depend on the operating point and on time?"),
          ("Cost", "What does a detector cost inside the pipeline, in time and memory?"),
          ("Telemetry", "Do telemetry signals from real containerised ETL services stay correlated under faults and collector outages?"),
          ("Text", "Can local text models and signal fusion separate silent data faults from infrastructure faults?")]
    ev = ["Earlier pool studies archived; protocol corpus exploratory only"] * 4 + ["Live run on a synthetic fixture", "Exploratory, synthetic corpus"]
    inner = ""
    for i, (rid, q) in enumerate(rq):
        y = i * 92 + (22 if i >= 4 else 0)
        stp = 1 if i < 4 else 2
        words = q.split()
        l1, l2 = [], []
        cur = l1
        n = 0
        for w in words:
            if n + len(w) > 56 and cur is l1:
                cur = l2; n = 0
            cur.append(w); n += len(w) + 1
        txt = T(230, y + 36, " ".join(l1), 25, "tx") + (T(230, y + 66, " ".join(l2), 25, "tx") if l2 else "")
        row = f'<path d="M0 {y-14}H1440" class="k2 s-mut" style="stroke-width:2"/>' + T(0, y + 46, rid, 34, "t-data" if i < 4 else "t-alt") + txt
        row += G("", None)
        inner += G(row, stp, "rise", d=(i % 4) * 70)
        if i >= 4:
            inner += G(rect(1090, y + 20, 22, 22, "ok") + T(1126, y + 40, ev[i], 21, "tx"), 3, "fade")
        else:
            inner += G(rect(1090, y + 8, 22, 22, "ok") + T(1126, y + 27, "Earlier pool studies, archived", 21, "tx") +
                       rect(1090, y + 42, 22, 22, "fg", hollow=True, dash=True, sw=3) + T(1126, y + 61, "Protocol corpus: exploratory", 21, "tx m"), 3, "fade")
    leg = G(T(0, 596, "Filled square: evidence exists, archived. Hollow dashed square: exploratory only, not confirmed.", 22, "tx m"), 3, "fade")
    body = svg(1440, 640, inner + leg, "Four research questions and two platform questions with evidence status", 80, 232)
    deck.add("rq", "paper", "Research questions", "Four research and two platform questions", body, [
        "[step 1] The four research questions are the benchmark half. The first compares the three detector families behind one interface. The second asks which fault types each family sees and whether that profile holds when the generator, the magnitude or the data changes. The third asks how much the answer depends on the operating point and on time. The fourth asks what a detector costs inside a pipeline.",
        "[step 2] Two further questions belong to the platform. The first: do telemetry signals stay correlated across real containerised services under faults and collector outages. The second: can local text models and signal fusion separate silent data faults from infrastructure faults.",
        "[step 3] Look at the markers. For the four research questions, earlier studies on a pool of tables exist and are archived. The protocol corpus I describe next is the planned replacement for that pool, and on it the answers so far are exploratory, with no confirmatory result. For the two platform questions evidence exists, but only on synthetic fixtures and a synthetic corpus, and I will keep saying so.",
    ], steps=3, layout="ruled rows")

    # ---------------------------------------------------------------- 6 contributions
    V, O = F["verification"], F["observability"]
    contrib = [("1", "A provenance-grouped corpus with a stage-by-stage readiness ledger", 1),
               ("2", f"A protocol engine and an {R['detector_cells_total']}-cell detector applicability matrix", 1),
               ("3", "A platform around it: data engineering, orchestration, MLOps, observability, AIOps, analytics", 2),
               ("4", f"A live {O['e2e_steps_verified']}-step observability run and exploratory AIOps on {F['aiops_v2']['episodes_total']} synthetic episodes", 3),
               ("5", f"Risk-tiered verification: {V['fast_tests']} tests, {V['faults']} deliberate faults", 4)]
    lst = ""
    for i, (a, b, st) in enumerate(contrib):
        lst += D(f'<div style="display:flex;gap:22px"><div style="font:700 54px/1 var(--head);width:48px;color:var(--data)">{a}</div><div class="txt" style="width:560px;font-size:25px">{esc(b)}</div></div>',
                 st, "rise", style=f"position:absolute;left:80px;top:{226+i*122}px", d=(i % 2) * 80)
    pl = ""
    pl += T(0, 20, "Benchmark plane", 22, "tag m")
    for i, (lab, foc) in enumerate([("Corpus registry", 0), ("Protocol engine", 1), ("Detectors", 0)]):
        x = i * 250
        pl += G(pill(x, 40, 220, 96, lab, "data" if foc else "fg", 24, sub=("alert budget" if i == 2 else None), fill=bool(foc)), 1, "rise", d=i * 90)
        if i < 2:
            pl += G(arrow(x + 224, 88, x + 246, 88, "fg", 4), 1, "fade")
    pl += G(f'<path d="M0 230H760" class="k2 s-mut dash" style="stroke-width:3"/>' + T(0, 214, "Fingerprinted scientific core", 22, "tx m") + T(0, 266, "Platform packages stay outside the research lock", 22, "tx m"), 2, "fade")
    pl += G(T(0, 330, "Platform plane", 22, "tag m"), 2, "fade")
    for i, lab in enumerate(["Data engineering", "Orchestration", "MLOps", "Observability", "AIOps", "Analytics"]):
        r_, c_ = divmod(i, 3)
        role = ["data", "fault", "ok", "alt", "data", "fault"][i]
        pl += G(pill(c_ * 250, 350 + r_ * 86, 232, 72, lab, role, 22), 2 if i < 3 else 3, "rise", d=c_ * 50)
    pl += G(f'<rect x="0" y="530" width="740" height="70" rx="12" class="k s-ok" style="stroke-width:4"/>' + T(370, 575, "Risk-tiered verification across both planes", 24, "", "middle"), 4, "rise")
    body = lst + svg(780, 610, pl, "Two planes: benchmark and platform, with verification across both", 760, 232)
    deck.add("contrib", "blue", "Contributions", "Five contributions on two separated planes", body, [
        "I claim five contributions, and the diagram shows where each one lives.",
        "[step 1] The benchmark plane is the scientific part: a corpus registry with provenance, a protocol engine that fixes the evaluation unit, and the detectors evaluated under an alert budget. The scientific core is fingerprinted, and platform packages stay outside its dependency lock, so adding a platform component should not silently change a scientific result.",
        "[step 2] The platform plane is the engineering part: data engineering, orchestration, MLOps, observability, AIOps and analytics.",
        "[step 3] The fourth contribution is evidence for the platform: a live observability run of eleven verified steps and an exploratory AIOps study on synthetic episodes.",
        "[step 4] The fifth is verification. It runs across both planes and gives bounded assurance about the code. It is not evidence that the science is valid, and I keep those two things separate.",
    ], steps=4, layout="two-plane diagram")

    # ---------------------------------------------------------------- 7 section: corpus
    body = ('<div class="abs" style="left:80px;top:150px;font:700 300px/.9 var(--head);letter-spacing:-.04em;color:var(--fg)">01</div>'
            '<div class="abs" style="left:80px;top:540px;width:1300px"><div style="font:700 78px/1.03 var(--head)">The corpus and the experimental design</div>'
            '<div class="lead" style="margin-top:26px">What is counted, how it is partitioned, and which faults are injected.</div></div>')
    deck.add("sec1", "sun", "Part one", None, body, [
        "First part: the corpus and the design. I want to be exact about how the corpus is counted, because three different numbers describe it and they answer three different questions.",
    ], layout="section", kicker="Part one", status=False)

    # ---------------------------------------------------------------- 8 counting
    cells = ""
    cols, pitch = 15, 34
    link_pairs = [(18, 19), (70, 71), (131, 132), (200, 201)]
    twice = [7, 40, 95, 120, 150, 180, 215]
    thrice = [60, 170]
    for i in range(n_g):
        c, r = i % cols, i // cols
        cells += f'<rect x="{c*pitch}" y="{r*pitch}" width="28" height="28" class="f-data"/>'
    base = G(cells, 0, "fade")
    links = ""
    for a, b in link_pairs:
        ca, ra, cb = a % cols, a // cols, b % cols
        links += f'<rect x="{ca*pitch-5}" y="{ra*pitch-5}" width="{(cb-ca)*pitch+38}" height="38" rx="6" class="k s-alt" style="stroke-width:4"/>'
    rings_ = ""
    for i in twice + thrice:
        c, r = i % cols, i // cols
        k = 1 if i in twice else 2
        for j in range(k):
            o = 6 + j * 7
            rings_ += f'<rect x="{c*pitch-o}" y="{r*pitch-o}" width="{28+2*o}" height="{28+2*o}" class="k s-fault" style="stroke-width:3"/>'
    sq = (G(links, 2, "pop") + G(rings_, 3, "pop"))
    once, tw, th = d.mult[1], d.mult[2], d.mult[3]
    assert once + 2 * tw + 3 * th == n_p
    right = (G(T(0, 100, str(n_g), 120, "t-data") + T(260, 56, "provenance groups", 32) + T(260, 94, "each source pinned by a verified digest", 24, "tx m"), 0, "rise") +
             G(T(0, 300, str(n_c), 120, "t-alt") + T(260, 256, "linked clusters", 32) + T(260, 294, f"groups sharing a creator are linked: {n_g-n_c} fewer", 24, "tx m"), 2, "rise") +
             G(T(0, 500, str(n_p), 120, "t-fault") + T(260, 456, "category participations", 32) + T(260, 494, f"{once} groups once, {tw} twice, {th} three times", 24, "tx m"), 3, "rise"))
    foot = G(T(0, 556, "Evaluation counts participations. Inference uses the source cluster.", 24, "tx") + T(0, 590, "Independence is judged at the cluster.", 24, "tx"), 3, "rise")
    body = (svg(520, 560, base + sq, f"Grid of {n_g} groups with four linked pairs and groups that take part more than once", 80, 235) +
            svg(840, 640, right + foot, "Three counts: groups, clusters, participations", 680, 235) +
            T(0, 0, "", 1))
    body = body.replace("<text", "<text", 1)
    body += '<div class="abs mut" style="left:80px;top:808px;font-size:20px">Grid positions of links and extra participations are schematic.</div>'
    deck.add("counting", "paper", "Corpus", "Three counts answer three different questions", body, [
        f"Groups, clusters, participations. {n_g} provenance groups is the count of sources, each pinned with a verified digest.",
        f"[step 1] Nothing yet but the {n_g} groups, one square each.",
        f"[step 2] {n_c} linked clusters is the count that matters for independence: groups with declared shared lineage are linked; shared curators are not, so statistical inference should treat them together. That is {n_g-n_c} fewer than the groups. The positions of the four links on the grid are schematic.",
        f"[step 3] {n_p} category participations is the count that matters for evaluation. A group can serve more than one category under different protocols: {once} groups take part once, {tw} twice and {th} three times, which gives {n_p}. The rings are the extra participations.",
        "Rows in a results table count participations, but the inference unit is the source cluster, never a group, table, row or seed; independence is judged at the cluster. Mixing the three would inflate the apparent sample size, so I keep them apart on every slide.",
    ], steps=3, layout="grid + readouts")

    # ---------------------------------------------------------------- 9 categories dot field
    SH = ["c", "s", "t", "d", "h", "c", "s"]
    CO = ["data", "fault", "ok", "alt", "data", "fault", "ok"]
    sv = ""
    for ci, c in enumerate(d.CATS):
        n = CATV[c]
        x0 = ci * 205
        stp = 1 if ci < 3 else (2 if ci < 5 else 3)
        col = ""
        for k in range(n):
            col += shape(SH[ci], x0 + 14 + (k % 5) * 33, 450 - (k // 5) * 33, 11, CO[ci])
        col += T(x0, 500, c, 32) + T(x0, 532, {"C2a": "Categorical", "C2b": "Transactional"}.get(c, d.CAT_NAME[c]), 21, "tx") + T(x0 + 100, 500, str(n), 32, "t-" + CO[ci])
        sv += G(col, stp, "rise", d=(ci % 3) * 90)
    body = svg(1440, 560, sv, f"{n_p} category participations in seven categories, one glyph each", 80, 236)
    body += f'<div class="abs mut" style="left:80px;top:806px;font-size:22px">One mark is one category participation. Shape and label identify the category; {n_c} linked clusters underlie {n_g} groups.</div>'
    deck.add("categories", "blue", "Corpus", f"{n_p} category participations across seven categories", body, [
        f"This is the corpus by category. Each mark is one participation: C1 flat tabular {CATV['C1']}, C2a categorical or mixed {CATV['C2a']}, C2b transactional {CATV['C2b']}, C3 time series {CATV['C3']}, C4 event sequences {CATV['C4']}, C5 relational {CATV['C5']}, C6 nested records {CATV['C6']}. C2 was split into C2a and C2b, so the registry carries seven labels.",
        "[step 1] The tabular categories: flat, categorical or mixed, and transactional.",
        "[step 2] Time series and event sequences, the two where order matters.",
        "[step 3] Relational and nested records, the two where structure matters.",
        f"Adding the columns gives {n_p}. The category tells you which protocol reads the data, which is the next slide.",
    ], steps=3, layout="dot field")

    # ---------------------------------------------------------------- 10 protocols
    pp = d.proto_part
    cfg = [("P-TAB", "row", "data"), ("P-TS", "time window", "fault"), ("P-SEQ", "event sequence", "ok"), ("P-REL", "relationship", "alt"), ("P-NEST", "nested path", "data")]
    inner = ""
    for i, (nm, unit, role) in enumerate(cfg):
        x = i * 292
        stp = 1 if i < 2 else 2
        g = ""
        cx, cy = x + 120, 150
        if i == 0:  # table with one row highlighted
            for r in range(5):
                for c in range(4):
                    g += f'<rect x="{cx-100+c*50}" y="{cy-70+r*28}" width="44" height="22" class="k2 s-fg f-none"/>'
            g += f'<rect x="{cx-104}" y="{cy-70+2*28-3}" width="204" height="28" class="k s-{role} f-none" style="stroke-width:5"/>'
        elif i == 1:
            g += f'<path d="M{cx-110} {cy+30} L{cx-80} {cy+10} L{cx-50} {cy+40} L{cx-20} {cy-10} L{cx+10} {cy+20} L{cx+40} {cy-30} L{cx+70} {cy+10} L{cx+100} {cy+0}" class="k2 s-fg" style="stroke-width:3"/>'
            g += f'<rect x="{cx-30}" y="{cy-60}" width="90" height="120" class="k s-{role} f-none" style="stroke-width:5"/>'
        elif i == 2:
            for j in range(5):
                g += shape("c", cx - 90 + j * 45, cy, 14, role if j == 2 else "fg", hollow=(j != 2))
                if j < 4:
                    g += f'<path d="M{cx-90+j*45+16} {cy}H{cx-90+(j+1)*45-16}" class="k2 s-fg"/>'
        elif i == 3:
            g += shape("s", cx - 60, cy - 30, 18, "fg", hollow=True) + shape("s", cx + 60, cy - 30, 18, "fg", hollow=True) + shape("s", cx, cy + 40, 18, "fg", hollow=True)
            g += f'<path d="M{cx-60} {cy-12}L{cx} {cy+22}" class="k s-{role}" style="stroke-width:6"/><path d="M{cx+60} {cy-12}L{cx} {cy+22}" class="k2 s-fg"/><path d="M{cx-42} {cy-30}H{cx+42}" class="k2 s-fg dash"/>'
        else:
            g += shape("c", cx, cy - 55, 14, "fg", hollow=True) + shape("c", cx - 55, cy, 14, "fg", hollow=True) + shape("c", cx + 55, cy, 14, "fg", hollow=True) + shape("c", cx - 85, cy + 55, 12, "fg", hollow=True) + shape("c", cx - 25, cy + 55, 12, "fg", hollow=True)
            g += f'<path d="M{cx} {cy-41}L{cx-55} {cy-14}M{cx-55} {cy+14}L{cx-25} {cy+43}" class="k s-{role}" style="stroke-width:6"/><path d="M{cx} {cy-41}L{cx+55} {cy-14}M{cx-55} {cy+14}L{cx-85} {cy+43}" class="k2 s-fg"/>'
        g += T(x, 296, nm, 40) + T(x, 336, f"unit: {unit}", 24, "tx m") + T(x, 436, str(pp[nm]), 72, "t-" + role) + T(x + 134, 436, "participations", 21, "tx m")
        inner += G(g, stp, "rise", d=(i % 3) * 80)
    inner += G(f'<path d="M0 470H1440" class="k2 s-mut" style="stroke-width:2"/>' +
               T(0, 520, "Temporal batch", 40) + T(0, 560, "unit: the whole load", 24, "tx m"), 3, "rise")
    bat = ""
    for b in range(12):
        bat += f'<rect x="{360+b*88}" y="496" width="76" height="52" class="{"f-data" if b < 5 else ("f-ok" if b < 7 else "f-alt")}"/>' if False else ""
    bat = "".join(f'<rect x="{360+b*88}" y="494" width="76" height="56" class="f-data" />' for b in range(7)) + "".join(f'<rect x="{360+(7+b)*88}" y="494" width="76" height="56" class="k s-data f-none"/>' for b in range(2)) + "".join(f'<rect x="{360+(9+b)*88}" y="494" width="76" height="56" class="k s-fg" style="fill:url(#hatch-ink)"/>' for b in range(3))
    inner += G(bat + T(360, 592, "reference batches", 22, "tx m") + T(360 + 7 * 88, 592, "validation", 22, "tx m") + T(360 + 9 * 88, 592, "test, sealed", 22, "tx m"), 3, "rise", d=120)
    body = svg(1440, 620, inner, "Five protocols with their evaluation unit, plus the temporal-batch path", 80, 240)
    body += f'<div class="abs mut" style="left:80px;top:830px;font-size:20px;display:none"></div>'
    deck.add("protocols", "paper", "Corpus", "A protocol fixes what one evaluated unit is", body, [
        f"The right unit depends on the data shape. The glyphs are schematic; the coloured part of each is the kind of unit that the protocol scores.",
        f"[step 1] P-TAB scores rows: {pp['P-TAB']} participations. P-TS scores time windows: {pp['P-TS']}.",
        f"[step 2] P-SEQ scores event sequences: {pp['P-SEQ']}. P-REL scores relationships between parent and child records: {pp['P-REL']}. P-NEST scores paths inside nested records: {pp['P-NEST']}. These add to {n_p}.",
        "[step 3] Underneath sits the temporal-batch unit, where the unit is the whole load, split in time order into reference, validation and a sealed test part. It is the path that the temporal-batch plan covers, with its own eight fault operators.",
    ], steps=3, layout="glyph columns")

    # ---------------------------------------------------------------- 11 cohorts
    co = R["allocation_cohorts"]
    segs = [("strict_confirmatory_holdout", "Strict confirmatory holdout", "data", "solid"),
            ("outcome_exposed_exploratory", "Outcome-exposed", "fault", "solid"),
            ("below_floor_descriptive_or_sensitivity", "Below structural floor", "alt", "solid"),
            ("unit_pilot_candidate", "Unit pilot candidates", "ok", "hatch"),
            ("technical_plumbing_calibration", "Plumbing", "fg", "solid")]
    assert sum(co[k]["groups"] for k, *_ in segs) == n_g
    sc = 1440 / n_g
    x = 0
    inner = ""
    lab_pos = {0: ("up", 0, "start"), 1: ("down", None, "start"), 2: ("up", None, "start"), 3: ("down", 1385, "end"), 4: ("down2", 1440, "end")}
    for i, (k, nm, role, kind) in enumerate(segs):
        w = co[k]["groups"] * sc
        fill = f'class="f-{role}"' if kind == "solid" else f'class="k s-{role}" style="fill:url(#hatch-sun)"'
        shp = f'<rect x="{x:.1f}" y="0" width="{w-4:.1f}" height="120" {fill}/>'
        num = str(co[k]["groups"])
        pos, lx, anc = lab_pos[i]
        lx = x if lx is None else lx
        col = "t-" + role if role != "fg" else ""
        off = 0 if anc == "end" else len(num) * 32 + 14
        sgn = -1 if anc == "end" else 1
        if pos == "up":
            txt = T(lx, -70, num, 56, col, anc) + T(lx + off, -66, nm, 24, "tx", anc) + T(lx + off, -38, f"{co[k]['clusters']} clusters", 21, "tx m", anc)
            conn = ""
        else:
            y0 = 196 if pos == "down" else 330
            if anc == "end":
                pass
            if anc == "end":
                txt = T(lx, y0, num + "  " + nm, 30, col, anc) + T(lx, y0 + 34, f"{co[k]['clusters']} clusters", 21, "tx m", anc)
                conn = f'<path d="M{x+w/2-2:.0f} 120V{y0-40}" class="k2 s-fg"/>'
            else:
                txt = T(lx, y0, num, 56, col, anc) + T(lx + off, y0 - 4, nm, 24, "tx", anc) + T(lx + off, y0 + 24, f"{co[k]['clusters']} clusters", 21, "tx m", anc)
                conn = f'<path d="M{x+w/2-2:.0f} 120V{y0-52}" class="k2 s-fg"/>'
        inner += G(shp + txt + conn, i + 1, "rise")
        x += w
    inner += G(T(0, 440, "Disjoint cohorts as allocated, before any detector result; later studies exposed more. Coverage is on slide 34.", 24, "tx m"), 5, "fade")
    body = svg(1440, 560, '<g transform="translate(0,120)">' + inner + "</g>", f"Stacked bar of {n_g} groups in five disjoint cohorts", 80, 250)
    deck.add("cohorts", "ink", "Corpus", "Data that designs a protocol stays apart from data that confirms it", body, [
        f"A corpus of this size is useful only if the data used to design a protocol is kept apart from the data that confirms it. The allocation policy splits the {n_g} groups into five disjoint cohorts.",
        f"[step 1] The strict confirmatory holdout: {co['strict_confirmatory_holdout']['groups']} groups in {co['strict_confirmatory_holdout']['clusters']} clusters, unexposed at allocation time. This is the design-time role: the pilot and the exploratory studies later used many of these groups, which is why only {d.PROG['usable_cap']} clusters remain usable for confirmation.",
        f"[step 2] At allocation time, {co['outcome_exposed_exploratory']['groups']} outcome-exposed groups, kept for external validity and never mixed into the confirmatory claim.",
        f"[step 3] {co['below_floor_descriptive_or_sensitivity']['groups']} groups fall below a structural floor and are descriptive or sensitivity only.",
        f"[step 4] {co['unit_pilot_candidate']['groups']} are candidates for a unit pilot; the hatching marks that they are still candidates.",
        f"[step 5] {co['technical_plumbing_calibration']['groups']} are plumbing groups used to calibrate the machinery. This is a design, and it does not depend on any detector result, because none exists.",
    ], steps=5, layout="stacked bar")

    # ---------------------------------------------------------------- 12 experimental design (partition + injection)
    units = 20
    sq = ""
    xs, ys = 0, 0
    uy = 90
    dx_units = [0] * 14 + [60] * 3 + [120] * 3
    for u in range(units):
        x1 = u * 56
        step2 = x1 + dx_units[u]
        tr_ = f'data-tr="0:{x1-0},0;1:{x1},0;2:{x1 + dx_units[u] - 0},0"'
        sq += (f'<g class="tr st a-fade" data-s="1" {tr_}>' f'<rect x="0" y="{uy}" width="44" height="44" class="f-data"/></g>')
    # recompute so squares start in a single row, then split: regroup via tracks with offsets
    sq = ""
    for u in range(units):
        x1 = u * 56
        off = dx_units[u]
        sq += f'<g class="st a-pop tr" data-s="1" data-tr="1:{x1},0;2:{x1+off},0"><rect x="0" y="{uy}" width="44" height="44" class="{"f-data" if u < 14 else ("f-ok" if u < 17 else "f-alt")}"/></g>'
    # partition boxes (appear at step 2)
    pb = G(f'<rect x="-10" y="{uy-14}" width="{14*56-6+8}" height="72" rx="10" class="k s-data f-none"/>' + T(0, uy - 30, "train: 70%", 24, "t-data") +
           f'<rect x="{14*56+60-10}" y="{uy-14}" width="{3*56-6+8}" height="72" rx="10" class="k s-ok f-none"/>' + T(14 * 56 + 60, uy - 30, "validation: 15%", 24, "t-ok") +
           f'<rect x="{17*56+120-10}" y="{uy-14}" width="{3*56-6+8}" height="72" rx="10" class="k s-alt f-none"/>' + T(17 * 56 + 120, uy - 30, "test: 15%", 24, "t-alt"), 2, "fade")
    seal = G(f'<rect x="{17*56+120-6}" y="{uy-8}" width="{3*56-6}" height="60" fill="url(#hatch-white)" opacity=".9"/>' +
             T(17 * 56 + 120 - 6, uy + 100, "sealed until the run is authorised", 22, "tx"), 3, "rise")
    inj = ""
    for u in (14, 16, 17, 19):
        x = u * 56 + dx_units[u] + 22
        inj += G(shape("d", x, uy + 22, 16, "fault") + cross(x, uy + 22, 6, "bg", 3), 4, "pop", d=(u - 14) * 40)
    inj += G(T(14 * 56 + 60, uy + 140, "faults injected after the split", 26, "t-fault") + T(14 * 56 + 60, uy + 172, "into the test partition only; train stays clean", 22, "tx"), 4, "rise")
    det = G(pill(0, 330, 360, 90, "Detector: fit on train", "data", 26) + arrow(360, 375, 520, 375, "fg", 4) +
            pill(530, 330, 380, 90, "Threshold from alert budget", "fg", 26, fill=False) + arrow(910, 375, 1070, 375, "fg", 4) +
            pill(1080, 330, 360, 90, "Score test, count recall", "alt", 26), 5, "rise")
    note = G(T(0, 480, "Temporal-batch path: 100 batches in time order, reference, validation, test. Thresholds never read a test label.", 24, "tx m"), 5, "fade")
    body = svg(1440, 600, "<g>" + sq + pb + seal + inj + det + note + "</g>", "Twenty units are split 70, 15, 15; faults are injected after the split; the detector is fitted on train only", 80, 232)
    body += D('<span class="tag t-data" style="font-size:22px">One group, one run. Illustration with twenty units.</span>', 1, "fade", style="position:absolute;left:80px;top:760px")
    deck.add("design", "blue", "Experimental design", "Partition first, inject second, fit on train only", body, [
        "The experimental design has three rules that I fix before any run.",
        "[step 1] The units of one source group, in order. For P-TAB these are rows, for P-TS windows, and so on. Twenty units here for illustration.",
        "[step 2] First, the partition: seventy, fifteen, fifteen, leak-free. For the temporal-batch path the split is by time instead.",
        "[step 3] The test part is sealed. It is not read until the run is authorised.",
        "[step 4] Second, injection happens after the split. The faults go into validation and test units, and never into train, so the fit never sees them.",
        "[step 5] Third, thresholds. An alert budget is a share of the unlabelled fit rows that a detector may flag. The threshold is the one minus budget quantile of scores on those rows. It never reads a test label, a test score or the training prevalence.",
    ], steps=5, frames=(2, 4, 5), layout="partition animation")

    # ---------------------------------------------------------------- 13 operators
    ops = {p: sorted(v) for p, v in d.unit_ops.items()}
    ops["Batch"] = sorted(d.batch_ops)
    order = ["P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST", "Batch"]
    tot = sum(len(ops[p]) for p in order)
    roles = ["data", "fault", "ok", "alt", "data", "fault"]
    sv = ""
    for i, p in enumerate(order):
        x = i * 240
        stp = 1 if i < 3 else 2
        col = G(T(x, 40, p if p != "Batch" else "Batch path", 32, "t-" + roles[i]) + T(x, 74, f"{len(ops[p])} mechanisms", 22, "tx m") + f'<path d="M{x} 92H{x+216}" class="k s-{roles[i]}" style="stroke-width:5"/>', stp, "rise")
        yy = 136
        for j, o in enumerate(ops[p]):
            ls = wrap(o.replace("_", " "), 21)
            col += G(shape(SH[i], x + 10, yy - 6, 7, roles[i]) + TL(x + 30, yy, ls, 20, 24, "tx"), stp, "rise", d=60 + j * 35)
            yy += 24 * len(ls) + 20
        sv += col
    body = svg(1440, 520, sv, f"{tot} fault mechanisms: counts per protocol and the temporal-batch path", 80, 236)
    body += f'<div class="abs mut" style="left:80px;top:790px;font-size:22px">{tot} registered mechanisms in total, each defined for its protocol: {len(ops["P-TAB"])}, {len(ops["P-TS"])}, {len(ops["P-SEQ"])}, {len(ops["P-REL"])}, {len(ops["P-NEST"])} and {len(ops["Batch"])}.</div>'
    deck.add("operators", "paper", "Experimental design", f"{tot} fault mechanisms, defined per protocol", body, [
        "Each protocol has its own set of fault mechanisms, because a fault that makes sense in a table is not a fault in a graph of relationships.",
        f"[step 1] Tabular, time-series and sequence mechanisms: {len(ops['P-TAB'])}, {len(ops['P-TS'])} and {len(ops['P-SEQ'])}. Missing values and duplicate rows for tables, level shifts and gradual drift for time series, order violations and missing events for sequences.",
        f"[step 2] Relational, nested and batch mechanisms: {len(ops['P-REL'])}, {len(ops['P-NEST'])} and {len(ops['Batch'])}. Referential violations for relations, missing required fields for nested records, partial and duplicate loads for batches.",
        f"Together they make {tot}. They are read from the ledger, not typed in. Detectors are compared on how many of them they can see, not on one pooled score.",
    ], steps=2, layout="columns of chips")

    # ---------------------------------------------------------------- 14 visibility ceiling
    tab = [("multivariate outlier", "visible", "moves the joint position of numeric values"),
           ("univariate outlier", "visible", "a numeric value out of range"),
           ("cross-field violation", "limited", "visible only if it moves the joint position"),
           ("duplicate rows", "invisible", "a duplicate row equals a normal row"),
           ("invalid category code", "invisible", "categorical columns are dropped"),
           ("missing values", "invisible", "train-only median imputation hides the gap"),
           ("abnormal entity behaviour", "invisible", "needs an entity key and per-entity features")]
    assert {t[0].replace(" ", "_").replace("-", "_") for t in tab} == {x for v in d.vis.values() for x in v}
    sv = G(T(0, 20, "Seven fault mechanisms of P-TAB", 26, "tag m"), 1, "fade")
    sv += G('<rect x="0" y="50" width="1440" height="130" rx="14" class="f-panel"/>' + T(24, 112, "Numeric featuriser", 32) + T(24, 148, "as a lens", 22, "tx m"), 1, "rise")
    for i, (nm, vis, why) in enumerate(tab):
        x = 400 + i * 148
        role = {"visible": "ok", "limited": "data", "invisible": "fault"}[vis]
        sv += G(shape(SH[i % 5], x + 50, 112, 22, "fg", hollow=True), 1, "rise", d=i * 50)
        sv += G(shape(SH[i % 5], x + 50, 112, 22, role) + (cross(x + 50, 112, 10, "bg", 4) if vis == "invisible" else ""), 2, "pop", d=i * 60)
        sv += G(T(x + 50, 168, vis, 20, "t-" + role, "middle"), 2, "fade", d=i * 60)
    for i, (nm, vis, why) in enumerate(tab):
        role = {"visible": "ok", "limited": "data", "invisible": "fault"}[vis]
        sv += G(shape(SH[i % 5], 12, 256 + i * 46, 9, role) + T(40, 264 + i * 46, nm, 23, "t-" + role) + T(420, 264 + i * 46, why, 23, "tx"), 3, "left", d=i * 50)
    body = svg(1440, 560, sv, "Seven P-TAB fault mechanisms passed through a numeric featuriser: two visible, one limited, four invisible", 80, 232)
    deck.add("visibility", "ink", "Experimental design", "A numeric featuriser caps what detectors see", body, [
        "Before any detector runs, there is a ceiling set by representation. For P-TAB, the applicability analysis asks of each fault type whether a numeric featuriser can even see it.",
        "[step 1] Seven fault mechanisms go through the lens of a numeric featuriser.",
        "[step 2] Two come out visible: univariate and multivariate outliers. One is limited, the cross-field violation, which shows only if it moves the joint position. Four do not come out at all.",
        "[step 3] The reasons: a duplicated row equals a normal row, categorical columns are dropped, train-only median imputation hides missing values, and entity behaviour needs an entity key.",
        "This is design analysis from metadata. No dataset was read and no detector was run. But it is the reason the thesis insists on protocol-aware evaluation: a detector that scores zero on a fault type may have been blind, not weak, and the evaluation has to be able to tell the difference.",
    ], steps=3, frames=(2,), layout="lens")

    # ---------------------------------------------------------------- 15 section: detection
    body = ('<div class="abs" style="left:80px;top:150px;font:700 300px/.9 var(--head);letter-spacing:-.04em">02</div>'
            '<div class="abs" style="left:80px;top:540px;width:1300px"><div style="font:700 78px/1.03 var(--head)">Detectors and the evaluation</div>'
            '<div class="lead" style="margin-top:26px">Which detectors, how a score becomes an alert, and what counts as one observation.</div></div>')
    deck.add("sec2", "sun", "Part two", None, body, ["Second part: the detectors, how a score becomes an alert at a fixed budget, and the statistical unit."], layout="section", kicker="Part two", status=False)

    # ---------------------------------------------------------------- 16 detector inventory
    fam = {"rule": ["z-score", "IQR", "Great Expectations", "schema and path rules", "sequence constraints", "foreign-key integrity"],
           "classical": ["COPOD", "ECOD", "HBOS", "isolation forest", "k-nearest neighbours", "LOF", "one-class SVM", "PCA"],
           "neural": ["autoencoder", "VAE", "deep SVDD", "DIF", "LUNAR", "AE-1SVM"]}
    assert sum(len(v) for v in fam.values()) == len(d.detectors)
    lists = ""
    for i, (fn, role) in enumerate([("rule", "data"), ("classical", "ok"), ("neural", "alt")]):
        x = i * 235
        c = T(x, 30, {"rule": "Rules", "classical": "Classical ML", "neural": "Neural"}[fn], 30, "t-" + role) + T(x, 62, f"{len(fam[fn])} detectors", 20, "tx m")
        for j, nme in enumerate(fam[fn]):
            c += T(x, 108 + j * 36, nme, 21, "tx")
        lists += G(c, 1, "rise", d=i * 80)
    lists += G(T(0, 410, f"The pool studies compare {d.OLD['detectors']} detectors.", 21, "tx") + T(0, 440, "The protocol matrix adds three rules: schema and", 21, "tx m") + T(0, 466, "path, sequence constraints, foreign-key integrity.", 21, "tx m"), 1, "fade", d=300)
    protos = d.PROTOS
    mat = ""
    fams = ["rule", "classical", "neural"]
    for r, p in enumerate(protos):
        y = 36 + r * 66
        mat += G(T(0, y + 26, p, 26, ""), 2, "fade")
        x = 130
        for fi, fn in enumerate(fams):
            tot_, tech = d.fam_cells[(p, fn)]
            for k in range(tot_):
                role = ["data", "ok", "alt"][fi]
                bad = k >= tech
                cx = x + k * 31
                if bad:
                    cc = G(f'<rect x="{cx}" y="{y}" width="26" height="26" class="k s-fault f-none" style="stroke-width:3"/>' + cross(cx + 13, y + 13, 7, "fault", 3), 3, "pop")
                    mat += G(f'<rect x="{cx}" y="{y}" width="26" height="26" class="f-{role}" opacity="0"/>', 2, "pop") + cc
                else:
                    mat += G(f'<rect x="{cx}" y="{y}" width="26" height="26" class="f-{role}"/>', 2, "pop", d=min(r * 40 + k * 12, 300))
            x += tot_ * 31 + 26
    mat += G(T(130, 380, "filled: a technical path exists", 21, "tx m") + T(130, 410, "crossed: judged inappropriate", 21, "t-fault"), 2, "fade")
    appr = G(T(0, 540, str(d.CELLS_EXECUTED), 110, "t-fault") + T(190, 506, f"of {R['detector_cells_total']} cells executed", 30) + T(190, 542, "implemented is not executed", 22, "tx m"), 4, "rise")
    body = svg(700, 490, lists, "Three detector families and their members", 80, 240) + svg(820, 600, mat + appr, f"Matrix of {R['detector_cells_total']} detector cells over five protocols", 760, 240, extra="")
    deck.add("detectors", "paper", "Detection approaches", f"{len(d.detectors)} detectors, {R['detector_cells_total']} cells, {R['detector_cells_technical']} with a technical path", body, [
        "The detectors come in three families behind one interface.",
        f"[step 1] Rules: schema and constraint checks, simple statistics such as z-score or IQR, and protocol-specific checks. Classical machine learning: isolation forest, ECOD, COPOD, HBOS, PCA, k-nearest neighbours, LOF and one-class SVM. Neural: autoencoder, variational autoencoder, deep SVDD, DIF, LUNAR and AE-1SVM, all used out of the box. That is {len(d.detectors)} detectors in the protocol matrix: the 17 compared in the pool studies, plus three rules written for the protocols (schema and path, sequence constraints, foreign-key integrity).",
        f"[step 2] The matrix counts detector by protocol cells: {R['detector_cells_total']} in total, one square each. {R['detector_cells_technical']} have a technical path: an adapter exists and passes on synthetic fixtures.",
        "[step 3] Three cells are different. Great Expectations on the sequence, relational and nested protocols is judged scientifically inappropriate, because generic expectation rules do not express those structures.",
        f"[step 4] Three counts, three states. Compatible and implemented is engineering: {R['detector_cells_technical']} cells. Scientifically executed is a different state: {d.CELLS_EXECUTED} cells have run in the exploratory studies, nine detectors on tabular and time-series units and seven learned detectors plus the native baseline on the structural units, and no neural cell of this matrix had run at unit level when it was drawn; six neural detectors have since run in exploratory studies on tables. The readiness ledger still lists 0 approved cells because it predates the unit approvals of 2026-12-04.",
    ], steps=4, layout="matrix")

    # ---------------------------------------------------------------- 17 fit, score, alert budget
    import random
    rnd = random.Random(11)
    hist_n = 14
    hv_ = [int(8 + 150 * math.exp(-((i - 4) ** 2) / 8) * (0.8 + 0.2 * rnd.random())) for i in range(hist_n)]
    hist = ""
    bw = 34
    for i, v in enumerate(hv_):
        hist += G(f'<rect x="{i*bw}" y="{290-v}" width="{bw-4}" height="{v}" class="f-data"/>', 1, "gy", d=i * 15)
    q_i = 11
    tail = G("".join(f'<rect x="{i*bw}" y="{290-hv_[i]}" width="{bw-4}" height="{hv_[i]}" class="f-fault"/>' for i in range(q_i, hist_n)) +
             f'<path d="M{q_i*bw-2} 90V300" class="k s-fault" style="stroke-width:5"/>' + T(q_i * bw - 12, 80, "threshold", 24, "t-fault", "end") +
             T(hist_n * bw, 338, "top share = alert budget", 22, "tx", "end"), 2, "rise")
    left = G(T(0, -20, "Fit: scores of unlabelled fit rows", 26, "") , 1, "rise") + hist + tail + f'<path d="M-6 291H{hist_n*bw}" class="k s-fg" style="stroke-width:3"/>' + T(0, 330 + 28, "score", 22, "tx m")
    n_t = 36
    inj_idx = {5, 13, 22, 30}
    tv = []
    rr = random.Random(4)
    for i in range(n_t):
        tv.append(.62 + rr.random() * .0 if False else rr.random() * .38 + .1)
    for i in sorted(inj_idx):
        tv[i] = .82 + rr.random() * .12
    tv[22] = .30  # one injected fault stays below the threshold (a miss)
    tv[9] = .74   # one false alert on a clean unit
    thr = .62
    right = ""
    bw2 = 21
    for i, v in enumerate(tv):
        alert = v > thr
        right += G(f'<rect x="{i*bw2}" y="{290-v*260}" width="{bw2-5}" height="{v*260}" class="{"f-fault" if alert else "f-fg"}" opacity="{1 if alert else .55}"/>', 3, "gy", d=min(i * 8, 280))
    right += G(f'<path d="M-4 {290-thr*260}H{n_t*bw2+4}" class="k s-fault dash" style="stroke-width:4"/>', 3, "gx")
    tp = sum(1 for i in inj_idx if tv[i] > thr)
    alerts = sum(1 for v in tv if v > thr)
    marks = "".join(shape("d", i * bw2 + 8, 322, 7, "fault") for i in sorted(inj_idx))
    right = G(T(0, -20, "Score: test units, threshold carried over", 26), 3, "rise") + right + G(marks + T(0, 358, "diamond: fault injected after the split", 22, "tx m"), 4, "rise")
    res = G(T(0, 34, f"{alerts} alerts", 38, "t-fault") + T(0, 74, f"{tp} of {len(inj_idx)} injected faults found: recall {tp}/{len(inj_idx)}", 28) + T(0, 108, f"{alerts-tp} alert on a clean unit", 24, "tx m"), 4, "rise")
    eq = G(T(0, 30, "Every detector gets the same alert volume: recall is compared at equal budget.", 28), 5, "rise")
    body = (svg(480, 380, left, "Histogram of fit scores with the alert-budget tail", 80, 280) +
            svg(760, 380, right, "Test unit scores with the carried-over threshold and alerts", 640, 280) +
            svg(800, 130, res, "Alert count and recall", 640, 670) + svg(1440, 60, eq, "Equal alert volume rule", 80, 805))
    body += D('<span class="tag" style="font-size:20px;color:var(--mut)">Illustration with synthetic scores</span>', 1, "fade", style="position:absolute;right:80px;top:46px;white-space:nowrap")
    deck.add("fitscore", "blue", "Detection approaches", "The alert budget fixes the threshold", body, [
        "How a detector turns scores into alerts, and why the comparison is fair. The scores on this slide are an illustration, not results.",
        "[step 1] A detector is fitted on the train part, and the unlabelled fit rows get scores.",
        "[step 2] The alert budget is a share of those fit rows that may be flagged. The threshold is the one-minus-budget quantile of the fit scores. It never reads a test label or a test score.",
        "[step 3] The same threshold is carried to the test units. Everything above it is an alert.",
        "[step 4] Because faults were injected after the split, we know which test units are faulty. Recall at this budget is the share of injected faults that raised an alert. In the illustration, one fault is missed and one clean unit raises an alert.",
        "[step 5] Without equal alert volume a detector can look better just by alerting more. So every detector is compared at the same budget.",
    ], steps=5, frames=(2, 4), layout="two-panel chart")

    # ---------------------------------------------------------------- 18 inference unit
    sv = ""
    gx = [0, 235, 470, 705, 940, 1175]
    rr = random.Random(2)
    link = None
    for gi, x in enumerate(gx):
        box = G(f'<rect x="{x}" y="0" width="205" height="250" rx="14" class="k s-fg f-none"/>' + T(x + 14, -14, f"group {gi+1}", 22, "tx m"), 1, "rise", d=gi * 50)
        dots = ""
        for k in range(30):
            dots += f'<circle cx="{x+24+(k%6)*30}" cy="{36+(k//6)*38}" r="9" class="f-fg" opacity=".7"/>'
        sv += box + G(dots, 1, "rise", d=gi * 50)
        sv += G(shape("d", x + 102, 330, 26, "fault") if False else shape("s", x + 102, 330, 22, "data"), 3, "pop", d=gi * 50)
        sv += G(f'<path d="M{x+102} 258V300" class="k s-data" style="stroke-width:4"/>', 3, "draw", extra='pathLength="1"', d=gi * 50)
    sv += G(f'<rect x="{gx[2]-12}" y="-46" width="{gx[3]-gx[2]+229}" height="448" rx="18" class="k s-alt dash" style="stroke-width:4"/>' + T(gx[2] + 16, 386, "one cluster: same creator", 24, "t-alt"), 4, "pop")
    sv += G(T(0, 440, "Rows inside a group are repeated measures: they tighten that group and nothing more.", 24, "tx m"), 2, "fade") + G(T(0, 484, "One paired difference per source group, at a matched alert budget", 28), 3, "rise")
    sv += G(T(0, 528, "Sample size: groups per stratum, nearer the cluster count. Holm or Bonferroni for many comparisons.", 24, "tx"), 5, "rise")
    body = svg(1440, 560, "<g transform=\"translate(0,40)\">" + sv + "</g>", "Six source groups, each with many rows, each reduced to one paired difference; two groups form one cluster", 80, 250)
    deck.add("inference", "paper", "Evaluation design", "The unit of inference is the source cluster", body, [
        "This is the evaluation design in one picture. A million rows from one source is one observation about that source, not a million observations about data in general.",
        "[step 1] Six source clusters, each with many rows, windows or batches.",
        "[step 2] Those inner units are repeated measures. They tighten the estimate for the group and nothing more.",
        "[step 3] So the comparison is paired. For each source cluster I compute one metric difference between two detector families at a matched alert budget. The sample size is the number of groups within a stratum.",
        "[step 4] Groups with declared shared lineage form a cluster; clusters that share a curator remain dependent, so the effective sample is smaller than the group count.",
        "[step 5] Multiple comparisons are handled with Holm or Bonferroni. The backup slides give the formulae.",
    ], steps=5, layout="hierarchy")
