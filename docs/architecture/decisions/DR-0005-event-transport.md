# DR-0005: event transport of the reference scenario

Status: approved by the owner, 2026-12-22 (#348). Requirements, recorded before the comparison:
[EVENT_REQUIREMENTS](../../roadmap/EVENT_REQUIREMENTS.md).

## Decision

Apache Kafka (one KRaft node, image `apache/kafka:4.3.2`) is the transport of the event arrangement.
Batch and micro-batch stay as they are. The consumer is the scenario sink (`research/event_stream.py`,
which applies events with the same transaction as the file-based stream), and its run record feeds
`mart_connector_delivery`.

## Candidates against the requirements

| Candidate | Result | Reason |
|---|---|---|
| Apache Kafka | meets all | Apache-2.0, arm64 image, 0.5 to 0.6 GiB resident in the runs below |
| Redpanda | rejected | its community edition is source available under Redpanda's own terms, not a free-software licence ([licensing](https://docs.redpanda.com/streaming/25.3/get-started/licensing.md)); not run |
| PostgreSQL change capture | does not meet replay | a slot cannot be rewound past what was confirmed; kept as the source connector |
| DuckDB micro-batch loop over files | does not meet takeover or measurable backlog without new code | a file has no consumer group; kept for batch and micro-batch |
| Spark Structured Streaming | not a transport | a processor over one of the sources above; it would add a JVM service without removing the broker |

The last four rows are judged from their documented behaviour and from the existing connectors; only
Kafka was run against every requirement.

## Live evidence

`verification/evidence/event_stream_2026-12-22/report.json`, Apple M4, 2 000 orders, 3 partitions:
`python research/event_stream.py run --out <dir> --orders 2000 --restart-container <broker>`. The broker
was restarted after production; a consumer died between the sink commit and the offset commit; a group
member was killed holding records (takeover about 12 s, with a 6 s session timeout); the stream carried
243 redeliveries or repeats and 39 late events; a second group read everything on its own; replay from
the start rebuilt the same marts; 95th percentile from production to commit 0.01 s at 200 events a
second. Every sink equalled the oracle.

## Cost and limits

One more service with a JVM and a client dependency (`kafka-python`). One node: replication, partition
movement across hosts and broker loss are not tested, and the restart kept the container's disk. The
latency figure is for one machine at a small rate and says nothing about throughput.
