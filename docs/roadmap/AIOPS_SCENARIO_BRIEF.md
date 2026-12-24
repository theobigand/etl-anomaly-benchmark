# Brief for an independently written set of operational incidents

This file is everything the author of the set receives. Please do not read other files, the project's repository or its
website, and say so in your answer.

## The system

A data pipeline runs on one machine: a **source** application produces events, a **broker** queues them, a **processor**
consumes and transforms them, a **warehouse** stores them and **marts** publish tables from the warehouse. The broker,
processor and warehouse share the **host**. It is observed once per minute, for four hours at a time.

| Component | Observed signals |
|---|---|
| source | events per minute; request latency; error count |
| broker | waiting events; error count |
| processor | batch latency; events per minute; error count; restarts |
| warehouse | load latency; error count; lock wait |
| marts | age of the newest data; share of rejected rows; share of repeated rows |
| host | processor use; memory use |

Signals can arrive late, be missing for a while or be noisy. Normal operation includes traffic peaks, harmless error
messages and isolated spikes. The workload can rise or the platform slow down without anything being broken.

## What to write

Between 12 and 20 incident descriptions that you consider realistic, and 5 descriptions of healthy but unusual periods.
For each incident:

1. What goes wrong, where, and by what mechanism, in plain words.
2. When it starts, how long it lasts, whether it comes on suddenly, gradually or in bursts, and how severe it is.
3. What it changes first, and what you expect to follow.
4. Whether someone looking only at the signals above could identify the cause, and if not, why.
5. What would count as recovered.

Include some cases with several causes at once and some where information is missing or misleading. Do not try to make
them easy or hard for any particular analysis method.
