# Boston 311 closure scorecard

**Operations question:** Which types of 311 requests should an operations manager review first if the goal is to reduce the number still without a recorded closure after seven days?

Across **306,756** requests opened in 2024, **70.0%** had a recorded closure within seven days and **77.3%** within 30. Parking Enforcement and two bulk-pickup request types accounted for **40.9%** of requests without a recorded closure by day seven. These are descriptive differences, not evidence of understaffing or missed city service targets.

![Scorecard: 306,756 recorded requests; 70.0% closed by day 7 and 77.3% by day 30. Monthly rates and five highest-volume types without a closure by day 7 follow.](results/scorecard.svg)

## What to investigate first

| Published request type | Requests | Not closed by day 7 | Closed by day 7 |
| --- | ---: | ---: | ---: |
| Parking Enforcement | 63,112 | 19,617 | 68.9% |
| Schedule a Bulk Item Pickup | 11,829 | 10,818 | 8.5% |
| Schedule a Bulk Item Pickup SS | 7,409 | 7,294 | 1.6% |
| Tree Maintenance Requests | 8,618 | 4,589 | 46.8% |
| Sidewalk Repair (Make Safe) | 5,664 | 4,247 | 25.0% |

- **Start with Parking Enforcement for volume.** It accounts for 21.3% of all requests without a closure by day seven. Check routing, escalation and timestamp practices before recommending staffing changes.
- **Review bulk pickup separately.** Verify whether these records should close at booking, after collection or in a different system. The two labels are displayed as published and are not assumed to represent the same workflow.
- **Keep both thresholds.** Recycling Cart Return went from 9.4% closed at seven days to 95.8% by 30. The seven-day metric alone would hide that catch-up. The monthly seven-day share ranged from 61.0% (November) to 77.6% (March); this is not a like-for-like mix or seasonal adjustment.

## Method and limits

- **Data and grain.** One row per unique case in the official legacy 2024 file [2]. Boston 311 routes non-emergency requests and questions [3]. The city documents a later migration to a differently structured system, so this project uses only the 2024 legacy cohort [1].
- **Cohort.** Group by opening date, not closure date. Every day from January 1 to December 31, 2024 is represented. A December request can qualify based on a closure the following year; the extract contains such follow-up. The study is retrospective, not a reconstruction of a live 2024 report or a measurement of today's queue.
- **Outcome.** A case with a recorded `Closed` timestamp at or before its seven- or 30-day cutoff is a success for that cutoff, including cases closed exactly on the boundary. Cases still marked `Open` stay in the denominator. Durations use publisher wall-clock timestamps (no offset supplied) without a daylight-saving adjustment. Closure is an administrative timestamp, not independently verified work completion, initial response time, or satisfaction. The analytic cutoffs are not the city's per-case SLA.
- **Checks and privacy.** The input has 306,756 distinct cases, no excluded rows and 366 observed opening dates. Duplicate or missing IDs fail validation; invalid opening labels, out-of-year openings and invalid outcomes have separate audit counts. Type rows with fewer than 100 requests are omitted from the type-level outputs but retained in overall and monthly counts. No records, addresses, photos or case descriptions are bundled.

## Reproduce

Python 3.11+ and `curl`; no Python packages to install. Run from the repo root:

```bash
python -m unittest discover -s tests -v
python scorecard.py
```

The first run downloads the 182 MB source into ignored `.data/` and verifies its size and SHA-256 against [`source-lock.json`](source-lock.json). Later runs verify the cache before reading. The source is a city-hosted extract, not an immutable archive: if it changes, the pipeline refuses to regenerate from different bytes. Published outputs can still be read without the raw file. Python validates the rows and computes durations; [`scorecard.sql`](scorecard.sql) builds all group totals in SQLite.

- [`results/summary.json`](results/summary.json): cohort audit, citywide totals, all 12 opening months and published request types.
- [`results/request-types.csv`](results/request-types.csv): aggregate counts for 90 request types, ordered by seven-day count without closure.
- [`results/scorecard.svg`](results/scorecard.svg): visual summary rendered from the same counts.

## Sources

[1] https://data.boston.gov/dataset/311-service-requests — City of Boston: 311 Service Requests
[2] https://data.boston.gov/dataset/311-service-requests/resource/dff4d804-5031-443a-8409-8344efd0e5c8 — City of Boston: 311 Service Requests — 2024
[3] https://www.boston.gov/departments/boston-311 — City of Boston: Boston 311

The city lists the source data under the Open Data Commons Public Domain Dedication and License (PDDL) [1].
