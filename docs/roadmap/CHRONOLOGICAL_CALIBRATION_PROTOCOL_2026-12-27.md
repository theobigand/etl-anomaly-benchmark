# Calibration on time-ordered sources: registered protocol (2026-12-27)

Registered before any rate was computed by source class or under block shuffling. Exploratory, injected faults,
exposed data, retained scores. No detector is refitted. The owner approved the design on 2026-12-27.

## Question

`HISTORY_LENGTH_PROTOCOL_2026-12-27.md` found that rank cutoffs behave as theory says when clean loads are
redrawn at random, and not in recorded order. Its limit: recorded order often stands for row order. Where the
order is a real time order, how much of the excess comes from change over long spans, and how much from
neighbouring loads resembling each other?

## Source classes, fixed from the time column alone

Loads are cut from rows sorted by the first column that parses as a date. What that column means:

| Class | Meaning | Sources |
|---|---|---|
| observation time | the column records when each row was observed; consecutive loads are consecutive spans | candanedo_umons, cnc_five_axis_milling, elder_home, german_water_demand, ingv_seismic, metropt_porto, nasa_omni_near_earth_solar_wind, ndbc_moored_buoys, nyc_tlc, rte_france_grid, steel_korea, tetouan_power |
| shared dates | real calendar, but many rows share a date, so order inside a date is arbitrary | cftc_cot_disaggregated, fta_national_transit_database, rki_surveillance, us_treasury_dts |
| not a load history | time of day, or a date belonging to the entity rather than to its collection | dft_stats19, ademe_dpe, cordis_horizon_europe, inpi_bce_ratios, uk_charity_commission, 3pfl |

The first class carries the question. The others are reported beside it and support no statement about drift.

## Conditions

History of `n` clean loads (20, 40, 80, 140), level 0.05, the four detectors of the earlier study.

| Condition | History and test |
|---|---|
| recorded | the last `n` validation loads; the untouched test loads, in place |
| block shuffled | the pooled clean loads are cut into blocks of `b` consecutive loads, the blocks are shuffled, the first `n` loads form the history and the following ones the test; 500 draws, fixed seed |
| exchangeable | single loads shuffled (as in the earlier study) |

`b = 10`; `b = 5` and `b = 20` as sensitivity.

## Contrasts and reading

Per source: false-alert rate and whether it is at most 0.10. Mean over the sources of a class with a 95% cluster
bootstrap.

- **Long-range change:** recorded minus block shuffled.
- **Local dependence:** block shuffled minus exchangeable.

A component is called **present** for a detector and length when its interval excludes zero, and **the larger**
when it is present, its mean exceeds the other's, and this holds for all three block lengths.

## Limits

Twelve sources, injected-study loads of 24 rows, clean data assumed clean. Block shuffling keeps dependence
inside a block and breaks it at the edges, so the split depends on the block length; it is a decomposition of
the rate, not an identification of causes.
