# Engine and arrangement comparison: measurement protocol

Recorded on 2026-12-22, before any run of this comparison (#332). A change after the first run is
added as a dated amendment with its reason; runs made before it are kept. Engineering measurement on
seeded synthetic data: no benchmark view, no detector, no scientific result. Earlier DuckDB and Spark
timings of this repository were not comparable and are not reused.

## Questions

1. For each workload family, which of pandas 3, DuckDB 2.0.1, Apache Spark 4.3.0 (local mode) and
   PostgreSQL 18.7 should the platform use, and how does that change with size?
2. For one order pipeline, what do ETL, ELT and a hybrid arrangement cost when they give the same result?
3. Is a rule that picks an engine per workload worth its cost over one fixed engine (#358)?

## Workload families

Wide aggregation; large join; skewed join (most rows share one key); window functions; nested records;
partitioned Parquet with partition pruning; incremental upsert; data quality profile; windows over an
event stream processed in micro-batches; relational ingestion with key, reference and range rules.

Each family reduces its output to a small table of integers and text. All amounts are integer cents,
so equal means equal: no tolerance. A tier of a family is timed only after every engine that runs it
has given the same result on that input.

## Environment

- Every engine runs in a Linux container on one Apple Silicon machine: 4 CPUs and 4 GB of memory for
  the process that does the work. PostgreSQL's server gets that limit; its client container only
  sends files and statements and is reported as a limit of the comparison.
- DuckDB: 4 threads, 3 GB memory limit. Spark: `local[4]`, 3 GB driver, 8 shuffle partitions.
  PostgreSQL: `shared_buffers=1GB`, `work_mem=256MB`, three parallel workers per gather, durable
  defaults kept. pandas is single threaded by design and keeps its defaults.
- One container at a time, no other test, build or campaign on the machine. Host load average, power
  source and free disk are recorded before each run.

## Measures

- A fresh container per repeat. Its first pass is the cold run, a second pass in the same process (and
  the same database server) is the warm run. Five repeats, so five cold and five warm values.
- Duration in two phases: load (input files into the engine's own representation) and process. End to
  end is their sum plus engine start for the cold run. The partitioned family has no separate load.
- Peak memory is the container's cgroup `memory.peak`, which includes page cache charged to it.
  It is read once after the cold pass and once after both passes.
- Reported: median and range. Failures and timeouts stay in the record with their message.

## Sizes and stop rule

Rows of the main table: 100 000, 1 000 000, 10 000 000, then tenfold again.

- A run that fails, runs out of memory or exceeds 300 seconds ends that engine's escalation for that family.
- A family stops escalating when fewer than two engines remain, when the next tier is predicted
  (ten times the last one) to take more than 60 minutes for all its repeats, or when free disk would
  fall under 20 GB.
- A tier above 10 000 000 is run only if the previous rule allows it; nothing forces a billion rows.

## Deciding

- An engine is preferred for a family and tier when its median warm end-to-end time is at least 20 %
  lower than the next one; otherwise the two are equivalent and the simpler one to operate is kept
  (DuckDB or pandas in process, then PostgreSQL, then Spark). Cold time is reported beside it and
  decides for jobs that run once.
- Peak memory and failures can overrule speed.
- Routing: a rule may use family and input size only. It is derived from seed 1 at the tiers above and
  judged on seed 2 at 300 000 and 3 000 000 rows, which the rule never saw. It is implemented only if
  it is at least 20 % faster in total than the best single engine there and never worse than that
  engine by more than 20 % on any family.

## Limits known in advance

One machine, one virtual machine, a shared page cache that cannot be dropped, synthetic data with
simple types, Spark in local mode only (no cluster behaviour can be concluded), and PostgreSQL measured
on unindexed analytical queries over freshly loaded tables.

## Record of the first campaign (seed 1), 2026-12-22

- Before it, the harness was checked at 20 000 and 100 000 rows in separate directories; none of those
  runs is in the record.
- The run was stopped once: each PostgreSQL container left its data volume behind, which filled the
  disk and ended the partitioned, upsert and quality profile families early. The volumes were removed,
  the runner now deletes them, and those families, with the three not yet started, were resumed. Earlier
  records were kept and not repeated; `stops_seed1.jsonl` keeps both sets of stop reasons.

## Routing rule under test, fixed before the seed 2 run

Derived from seed 1 by the rule above: pandas for incremental upserts and relational ingestion, and for
both joins up to 100 000 rows; DuckDB for everything else. The best single engine is DuckDB, the only
one with no failed size in any family.
