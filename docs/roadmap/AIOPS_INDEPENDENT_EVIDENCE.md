# Obtaining evidence the method author did not shape (#493)

Status: preparation only. Nothing was requested, generated or run. No external or real incident data is authorized.

## Options, strongest first

| Source | What it would add | Limits |
|---|---|---|
| Annotated real incidents under a suitable licence | behaviour that no simulator author imagined | needs explicit authorization, licence and suitability checks, exposure record; may not match the signals or components |
| A person who has not seen the project | independent judgement of what goes wrong | one person; still judged in the simulator unless real traces come with it |
| A separate, isolated model session | cheap breadth, no memory of this project's results | **not independent validation**: it can share training data and assumptions with the tools used to build the methods, and it is not real-world evidence |

## Isolation procedure

1. The author receives only [AIOPS_SCENARIO_BRIEF](AIOPS_SCENARIO_BRIEF.md): no method, threshold, result, family name,
   issue or code. A model session runs in an empty directory without network or repository access. The repository is
   public, so a human author is asked to confirm not having read it.
2. The answer is committed unchanged, with its SHA-256, before anyone maps it to code.
3. Before mapping, detectors, rules, thresholds and abstention weights are frozen at a recorded commit.
4. An implementer turns each description into a generator. What cannot be expressed in the simulator is listed as not
   covered, not rewritten.
5. Review before any run: each generator does what its description says (checked on the twin difference, never on
   detector output); no description was dropped or edited because of an expected result.
6. One evaluation, under an authorization record that binds commit, seeds, period counts and metrics. Results are
   reported apart from all development results, whatever they are.

## Requirements before it could start

An owner decision naming the source; for a person or a session, the person or model; for data, the dataset and licence.
The reserved families stay separate from this set and keep their own authorization.
