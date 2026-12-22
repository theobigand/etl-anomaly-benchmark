# Event-driven processing: requirements

Recorded on 2026-12-22, before any candidate is compared (#348). The workload is the reference order
scenario (`SCENARIO.md`): order events from several producers, read by the order marts and by one
independent second consumer. Batch and micro-batch stay; this adds the event arrangement.

## What the scenario requires

| Requirement | Test that decides it |
|---|---|
| Order per order: the events of one order are read in the order they were produced | keyed production; each consumer checks the sequence per order |
| No loss: an acknowledged event survives a consumer crash and a restart of the transport | kill the consumer between processing and commit; restart the server |
| No double effect: redelivery changes no result | marts equal the oracle after redelivery |
| Replay: a consumer can read again from an earlier point, within the retention period | reset the position and rebuild the marts from zero |
| Late events: accepted, applied and counted | events delayed beyond one hour of event time |
| Duplicates from the producer: recognised and counted | the same event produced twice |
| Backpressure: a slow consumer delays itself only, loses nothing and its backlog is measurable | pause one consumer while producing; read its lag |
| Consumer failure: another member or a restart takes over without operator edits | stop one member of a group |
| Decoupling: producers need not know consumers, and a second consumer gets every event independently | two consumer groups, different speeds |
| Latency: at 200 events per second, 95 % of events are in the sink within 2 seconds of production | measured from production to commit |

## Constraints

Apple Silicon (arm64) images or packages; a free-software licence for anything the platform depends
on; local only; the whole scenario, broker included, within 4 GB; no paid service. Among candidates
that meet every requirement, the one with the fewest moving parts is chosen (`DR-0003`).

## Candidates

A broker (Apache Kafka, Redpanda); Spark Structured Streaming; PostgreSQL change capture; a DuckDB
micro-batch loop over files. Spark and the DuckDB loop are processors, not transports: they are judged
with the source they would read. Licence, arm64 support and measured memory are recorded for each.

## What this does not claim

No throughput or durability claim beyond one machine and one broker node: replication, partition
rebalancing across hosts and cluster failure are not tested.
