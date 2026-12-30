# Constraint mapping for corrections not yet published (frozen method, evaluation pending)

Frozen 2026-12-30, before any correction published after that date is read. It refines, for future incidents only,
`SEMANTIC_CONSTRAINTS_UNSEEN_PROTOCOL_2026-12-30.md`, whose eligibility, labels, measures and verdict it keeps.

## Sources of relations

In this order, each recorded with its edition date: (1) the producer's published code lists and aggregation
hierarchies for the dataset (classification codes such as the Standard International Trade Classification and the
European System of Accounts, and the producer's reference tables); (2) identities stated in the producer's
documentation; (3) period aggregation satisfied by history. Series titles are only used to match a series to a code.
Editions dated after the faulty release are reported apart as retrospective.

## Applicability without correction outcomes

A relation is kept if it holds, within rounding, on every release available before the faulty one, over at least five
releases or years. No correction notice, corrected file or label is used. A relation that was already broken is
reported and dropped.

## What history cannot show

A relation that has always held is consistent, not proven correct, and past values that satisfy it are not verified
clean: a fault present in every release since before the window is accepted as normal. Results are therefore reported
as agreement with history, and a producer's own documentation is the only independent support used.

## State

Pending. No correction published after this date has been read. Nothing is built to watch for one.
