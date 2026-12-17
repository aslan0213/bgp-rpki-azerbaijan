# Data

Measured on 16 December 2026 with the RIPEstat data API. Announcement window: 2–16 December 2026.

| File | Contents |
|---|---|
| `as_summary.csv` | One row per AS registered in Azerbaijan that announced at least one prefix: holder name, number of announced prefixes and how many are `valid`, `not_found` (no ROA), `invalid_asn` and `invalid_length`. |
| `non_valid_prefixes.csv` | Every announcement that was not RPKI-valid (122 rows). For invalid ones: the matching ROAs and RIS visibility (`ris_peers_seeing` out of `ris_peers_total`). |
| `vrp_history_yearly.csv` | Number of validated ROA payloads (VRPs) for country AZ in mid-December of each year, 2013–2026 (RIPEstat `rpki-history`). |
| `vrp_history_monthly.csv` | The same, on the first day of each month, June 2025 – December 2026. |
| `rov_rovista.csv` | ROV scores for selected Azerbaijani ASes from RoVista (last update 9 October 2026). |

AS holder names that are private individuals are replaced with `(private individual)`.

Status values follow RIPEstat's `rpki-validation` call:

- `valid` — a ROA covers the prefix and authorises the origin AS and prefix length
- `unknown` / `not_found` — no ROA covers the prefix
- `invalid_asn` — a ROA exists but authorises a different origin AS
- `invalid_length` — the announced prefix is more specific than the ROA's `maxLength`

Running `scripts/collect_ripestat.py` writes a fresh, complete per-announcement dataset to `data/raw/`
(ignored by git).
