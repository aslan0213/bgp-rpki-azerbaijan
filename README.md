# BGP Hijacking and RPKI: A Measurement Study of Azerbaijan

How well is Azerbaijan's part of the Internet protected against BGP route hijacking?
This project measures it with open data: every BGP announcement made by autonomous systems (ASes)
registered in Azerbaijan was checked against RPKI, problem cases were traced to their causes,
and providers' route origin validation (ROV) was examined.

![RPKI status of prefixes announced by Azerbaijani ASes](figures/c1_status.png)

## Key findings (December 2026)

| | |
|---|---|
| ASes registered in Azerbaijan | 125 (105 announcing prefixes) |
| (AS, prefix) announcements checked | 1,241 |
| RPKI-valid | **90.2%** of prefixes, **91.7%** of IPv4 address space (world: 70.3% / 65.0%) |
| Without a ROA (not found) | 85 prefixes (6.8%) |
| RPKI-invalid | 37 prefixes (3.0%) — all caused by misconfiguration or address transfers, no sign of hijacks |
| Loose `maxLength` (forged-origin risk) | 2.3% of valid IPv4 announcements (world: 16.2%) |
| ROV (filtering invalid routes) | Only a few networks, most notably Delta Telecom since 2 February 2026 |

Other observations:

- An invalid /24 announced continuously by one operator is seen by only **27 of 323** RIPE RIS peers (8.4%),
  while its valid covering /20 is seen by all of them — global ROV at work.
- The number of validated ROA payloads for Azerbaijan grew from 806 to 1,426 in 2026 (+77%).
- Several financial-sector networks announce prefixes without any ROA.

The full write-up is in [`paper/paper.md`](paper/paper.md).

## Repository layout

```
paper/     research paper (Markdown and Word)
slides/    presentation (PowerPoint, with speaker notes)
data/      measurement results as CSV (see data/README.md)
figures/   charts used in the paper and README
scripts/   collect_ripestat.py — repeat the measurement; make_figures.py — rebuild the charts
tools/     rpki_check.py — check any AS, prefix or your own network against RPKI in real time
```

## Quick start

All scripts need only Python 3.9+; the chart script also needs matplotlib.

```bash
# Check your own network, an AS, a prefix, or simulate a hijack
python tools/rpki_check.py
python tools/rpki_check.py AS42779
python tools/rpki_check.py 77.244.124.0/24
python tools/rpki_check.py --hijack 213.172.64.0/19 AS666

# Repeat the measurement (writes data/raw/*.csv; about 1,500 API requests)
python scripts/collect_ripestat.py --country AZ

# Rebuild the figures from data/*.csv
pip install matplotlib
python scripts/make_figures.py
```

The collection script works for any country code, e.g. `--country GE`.
Please keep the default number of parallel workers to stay within RIPEstat's fair-use limits.

## Data sources

- [RIPEstat Data API](https://stat.ripe.net/docs/data-api/) — country resources, announced prefixes, RPKI validation, routing status, RPKI history
- [RoVista](https://rovista.netsecurelab.org) — ROV measurements per AS
- Global comparison: ipinfo (September 2026), Hurricane Electric (July 2026), APNIC (February 2026)

## Limitations

The study covers announcements by ASNs registered in Azerbaijan over a 14-day window (2–16 December 2026),
as seen by RIPE RIS. Routing changes quickly, so re-running the scripts will give different numbers.
Results describe the public routing state at the time of measurement; they are not an assessment
of any organisation's overall security.

## License

Code (`scripts/`, `tools/`) is released under the [MIT License](LICENSE).
The paper, slides, figures and data are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Citation

```
Mammadov, A. (2026). BGP Hijacking and RPKI: A Measurement Study of Azerbaijan.
https://github.com/aslan0213/bgp-rpki-azerbaijan
```
