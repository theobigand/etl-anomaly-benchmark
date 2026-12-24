# Proposal: first evaluation of the operational methods on the reserved scenario families (#176, #356)

Status: **proposal for the owner's review. Nothing in it is authorized and none of it has been run.**

## What would be run

One campaign of [AIOPS_PROTOCOL](AIOPS_PROTOCOL.md) revision 3 on the five reserved families (marts build fault,
clock-skewed telemetry, partial source outage, host memory leak, mixed bad data and backpressure), with healthy periods,
under the unchanged and the four changed workload conditions.

| Item | Proposed value |
|---|---|
| Periods per condition | 300, of which 30 % healthy (about 210 incidents and more than 50,000 healthy runs) |
| Fitting and calibration | development pool only, seeds already used by `make aiops`; nothing refitted on reserved periods |
| Reserved seeds | drawn once and recorded in the authorization record before any generation |
| Methods | those of section 8 as coded at the approved commit; no method added or retuned |
| Primary requirement | 5 false alerts per 1,000 healthy runs, at most 5 % of healthy runs flagged, recall at least 0.80 |
| Outputs | detection, correlation, diagnosis, prediction and qualification tables with intervals over periods |
| Cost | local, under one hour, no paid service |

## What has to be built first, and reviewed before approval

1. The five reserved generators. They do not exist: the code refuses the family names. Writing them after the methods
   are frozen keeps the methods blind to them, but the author still knows the methods.
2. An authorization record that binds protocol revision, commit, seeds and period counts, checked by the runner.

## What it could and could not show

It would estimate how the frozen methods behave on fault families they were not developed against, inside one simulator
written by one author. It could not show real-world accuracy, real incident rates, or readiness for automatic action.
The development results already predict a negative outcome on qualification: no model meets the requirement once the
workload changes.

## Owner decisions of 2026-12-24

Approved by the owner ([DR-0009](../architecture/decisions/DR-0009-advisory-operation-and-reserved-evidence.md)):

1. **Not now.** The reserved families are kept for a later evaluation and are not built or run.
2. **The limits stay**: 5 false alerts per 1,000 healthy runs and at most 5 % of healthy runs flagged, with the recall
   floor and other requirements unchanged.
3. Independent scenarios are wanted; no real or external data is authorized. Preparation:
   [AIOPS_INDEPENDENT_EVIDENCE](AIOPS_INDEPENDENT_EVIDENCE.md).

This proposal stays a draft. Before it is submitted again, the workload-change conditions need a decision: under
sudden change the simulated pipeline is saturated, so "healthy" there includes a half-hour data delay (see
[AIOPS_SYSTEM](AIOPS_SYSTEM.md)).
