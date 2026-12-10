# Owner decisions, manual verification and roadmap (2026-12-10)

This is the single document for what only the owner can do. Everything else in the audit
(`PROJECT_AUDIT_2026-12-10.md`) was done or is tracked in an issue. Recommendations are advice:
nothing here records an approval, an attestation or a human check. A decision counts only when the
owner states it and it is written into the named issue.

Capacity note: one of the 22 usable clusters holds two below-floor groups and is not strict-eligible, so at most 21 clusters could serve and the deficit is at least 395. The registered figures (22, 394) are kept for traceability and the paper states this.

Evidence status of the thesis: all executed studies are exploratory (185 of 235 groups evaluated).
The confirmatory lock stays active: 416 clusters are required, 22 are unexposed and usable, the deficit is 394.

## 1. Recommended claim scope (decision D2)

| Class | Statements | Basis |
|---|---|---|
| Supported by the evidence, as stated | The instrument (corpus accounting, five protocols, injection operators, matched-alert-budget scoring, cluster-level inference) is built and verified; the corpus is acquired and technically executable | Verification, mutation and coverage records; corpus audit |
| Exploratory findings (report with the label) | The sign of the rule-minus-ML contrast depends on the fault mechanism (E1, E3, E4; E1 and E3 agree in sign on 4 of 5 P-TAB arms and E4 agrees with the pooled E1 and E3 contrast on 9 of 10 arms); rank fusion at an equal alert budget does not beat the leave-one-cluster-out member (F1); learned detectors on a diluted profile sit near the random floor; on injected faults, the unit-level rules are value thresholds and structural constraints | E1, E1b, E3, E4, F1 reports; intervals and Holm values are descriptive |
| Findings needing cautious wording | The pilot secondary pooled contrast (+0.237, n=22, p=0.007) mixes protocols and was not the registered primary; absolute recall levels depend on a prevalence close to the alert budget (P equals k in 450 of 675 E3 runs); curator dependence inflates precision of every interval | Pilot report; E3 results; limitations section |
| Not supported | Any statement about natural anomalies; any claim that rules or learned detectors win in general; any statement that a constraint layer should come first as a recommendation beyond the observed mechanisms; neural detectors at unit level (none executed) | No study measures these |
| Cannot be confirmed under the lock | Every contrast in the registered families; the narrowed D-06 contrast (needs 416 clusters) | Sizing; 22 unexposed clusters |
| Future confirmatory work | The D-06 contrast and per-arm contrasts (about 45 to 210 clusters per arm, D-15 review); the batch-level study (T424, T425); neural detectors | New outcome-blind acquisition under an authorization record |

Assessment: the thesis is defensible as an exploratory benchmark-design and evidence-mapping study that
reports its negative and mechanism-dependent results, with the confirmatory design stated as unexecuted.
It is not defensible as a confirmation of any detector-family ranking. Recommended option for D2: (a) exploratory
framing, title and abstract claims limited to the first three rows. Nothing in the registered protocol,
partitions, seeds or sizing is altered by this option.

## 2. Owner decisions

For each decision: the question, options, recommendation, consequences, affected issues, and the exact action.

| ID | Question | Options | Recommended | Consequence | Issues | Action |
|---|---|---|---|---|---|---|
| D1 | Approve the manuscript after the 2026-12-10 corrections? | approve / request changes | approve after reading the paper (24 pages) against `MANUSCRIPT_REVIEW_RECORD.md` | Closes the 28 review tasks; the model-assisted review is not human review | #99 | Comment the approval or the list of objections on #99 |
| D2 | Claim scope | (a) exploratory framing; (b) authorize outcome-blind acquisition and a confirmatory protocol; (c) leave open | (a), section 1 | Narrows title claims; the lock stays; (b) needs an amendment and is a large new study | #266, #269, #140 | State the option on #266 |
| D3 | Identifier series above T415 | T438 and above for amendments, `M001` for upkeep / a single labelled series | first | No renumbering | #200 | State the option on #200 |
| D4 | T424 `batch addendum` and T425 `relational_load` unit | approve for later / defer as future work / amend the batch claim | defer as future work | Two mandatory tasks close by decision, batch study is stated as plumbing only | #131 | State on #131 |
| D5 | The 94 limitation tasks and #80 to #82 (tuning, isolated timings, replay) | accept as stated limitations / authorize named runs | accept | Issues close with documented limits; no new runs | #80 to #82, #93 to #98, #103 | Comment on #80 |
| D6 | Release, DOI and new release | now / after the defense / never | after the defense | Release steps stay open; repository stays public | #100 | State on #100 |
| D7 | Second-machine attestation | authorize transfer / decline | decline unless a supervisor requests it | #84 becomes future work | #84 | State on #84 |
| D8 | T344, T404, T423, T428 and the outreach of T426 | authorize named actions / record as future work | future work | No external contact or spend | the issues named in the audit register (section 3) | Comment on the issue that carries the task |
| D9 | Optional Thesis 08 items | keep / close as future work | close as future work after D2 | Backlog shrinks | #77, #78, #102, #104 to #108 | State on #102 |
| D10 | Declarations and the school's rules | supply / defer | supply | Unblocks T372, T373, T378, T379 | #101 | Answer section 3 and edit the declarations |
| D11 | Accept the model-assisted review for the Statistical Validation milestone | accept / require human review | accept, because `REVIEW_POLICY.md` records that decision and the manuscript discloses the nature of the review | Milestone can close | Statistical Validation milestone, #153 (closed) | Comment on #153 |
| D12 | Scientific Results and Analysis milestone | close it as overlapping Thesis 04 and 05, or assign #97 and #98 to it | assign #97 and #98 | Removes an empty milestone with a real Definition of Done | #97, #98 | State on #97 |

## 3. D10, factual questions (the agent does not answer these)

1. Was the thesis funded in any way, and by whom (grant, employer, scholarship, none)?
2. Do you or a co-author hold any competing interest relevant to the datasets, detectors or tools compared?
3. Which academic integrity statement does the school require, and in what wording?
4. `REVIEW_POLICY.md` says the absence of human review is not restated in routine deliverables, while the delegated decisions record says the review must be described as it was. The manuscript now states the absence twice (status paragraph and declarations), at the owner's request for transparency. Do you want it kept, shortened, or removed? Also: what does the school's policy allow regarding language-model assistance, and what must be declared? The manuscript now discloses that language-model agents contributed to engineering, writing and, under your delegation, the registered design decisions and their review. Is that disclosure sufficient and acceptable to the school or your supervisor?
5. Did your supervisor or any other person read the design decisions D-01 to D-17 or the manuscript? If yes, who, when and in what capacity. Only this can be described as human review.
6. Did you personally make, approve or only delegate each of D-01 to D-17? The manuscript says they were taken by the implementing agent under your delegation; confirm or correct.
7. What are the school's formatting rules (template, page limit, language, front matter, bibliography style)? The paper is an IEEE-style manuscript; confirm that it is the required form or supply the template.
8. Do you accept sole academic accountability for the content, as the declarations say?

## 4. Manual verification checklist

None of these has been performed. The automated runs (axe on the deck, Playwright on Chromium and a WebKit engine run of the Explorer with 0 issues) are not native Safari, VoiceOver, a projector or a human reader. Record a result by ticking the issue checkbox and adding one line to `docs/thesis-remediation/MANUAL_VERIFICATION_LOG.md` (create it on first use) with date, device, version and outcome. Never record a pass for a check that was not run.

| # | Check | Issue | Equipment | Steps | Expected | Pass | Fail |
|---|---|---|---|---|---|---|---|
| M1 | Native Safari, deck | #260, #267 | Mac with current Safari | `make slides`, open `slides/deck.html`, step through all 69 pages with the keyboard | Layout equals the Chromium render | No clipping, fonts and figures load, animations run, no console errors | Any broken element |
| M2 | Native Safari, Explorer | #260 | Mac with Safari | `cd private/explorer && bun run dev`, open `http://localhost:5317`, visit every view at 1280 and 390 px | Same as WebKit run | No console error, tables reachable by keyboard | Any broken view |
| M3 | VoiceOver, deck and Explorer | #260, #267 | Mac, VoiceOver (Cmd+F5) | Navigate by headings, landmarks and the table rotor; read each chart's text alternative | Every title, chart and control is announced meaningfully; order follows reading order | No unlabelled control or focus trap | Any |
| M4 | Projector | #267 | Defense projector, cable, laptop | Present full screen at room resolution; read the smallest text from the back row | Legible text, intact contrast | Smallest text readable | Illegible text or lost contrast |
| M5 | Dark theme, narrow widths | #260 | Browser, devtools | Toggle the dark theme, test 320, 390 and 768 px | No overflow | Charts legible | Overflow |
| M6 | Human usability and second critique | #267 | A reader other than the author | Read the deck against the paper and list every claim the evidence does not support | Zero unsupported claims | None found, or each is fixed | Any left |
| M7 | Defense rehearsal | #272 | A listener, timer | Run `REHEARSAL_GUIDE.md` against the question bank | Within the allotted time and every claim traceable | Both | Over time or untraceable claim |

### Suggested order for M1 to M7 (least effort first)

1. M1 and M2 together: one Safari session on the deck and the Explorer.
2. M5 in the same sitting (dark theme and narrow widths use the same Explorer).
3. M3: one VoiceOver session over the deck and the Explorer.
4. M6: a second reader of the deck against the paper, ideally the supervisor.
5. M7: rehearsal with a listener, after M6 so that fixes are in.
6. M4 last, on the defense projector, once the deck is final.

Record each result as in the table above; none has been performed.

## 5. Roadmap

No academic deadline exists in the repository and none is invented here.

**State in GitHub:** every open issue carries its roadmap and status label and a status block (audit section 11).

**A, before submission:** D10 (declarations and school rules), D1, D2, D11, D12; D3, D4, D5, D8 recorded so that the limitation issues close with a disposition; the tracker #191.
**B, before the defense:** M1 to M7; packaging checklist of #272; D6 (release after the defense).
**C, optional:** #80 tuning, #81 isolated timings, #82 replay (each after a stated purpose and an authorization); further CI-time reduction; removal of the 41 public functions that only tests reference (see the audit), which needs a governance review of mutation scope.
**D, future research:** the attestation transfer of D7 (#84) if a supervisor requests it; confirmatory study on an outcome-blind sample of 416 clusters; batch-level study (T424, T425); neural detectors at unit level; optional Thesis 08 items.
