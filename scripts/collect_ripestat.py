#!/usr/bin/env python3
"""
collect_ripestat.py - reproduce the measurement for any country.

Steps (all via the public RIPEstat data API, https://stat.ripe.net/docs/data-api/):
  1. country-resource-list  -> ASNs registered in the country
  2. announced-prefixes     -> prefixes each ASN announced in the last 14 days
  3. rpki-validation        -> RPKI status of every (ASN, prefix) pair
  4. routing-status         -> RIS visibility of every non-valid prefix
  5. as-overview            -> AS holder names
  6. rpki-history           -> daily VRP count for the country

Output (in --out, default ./data/raw):
  announcements.csv, visibility.csv, as_names.csv, vrp_history_daily.csv

Usage:
  python scripts/collect_ripestat.py --country AZ
Only the Python standard library is needed. A full run for Azerbaijan makes
about 1,500 requests and takes a few minutes; please keep --workers small.
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://stat.ripe.net/data/{}/data.json?{}"
SOURCEAPP = "bgp-rpki-azerbaijan"


def api(call, retries=3, **params):
    params["sourceapp"] = SOURCEAPP
    url = API.format(call, urllib.parse.urlencode(params))
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": SOURCEAPP})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["data"]
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", default="AZ")
    ap.add_argument("--out", default=os.path.join("data", "raw"))
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    pool = ThreadPoolExecutor(max_workers=args.workers)

    res = api("country-resource-list", resource=args.country)["resources"]
    asns = [str(a) for a in res["asn"]]
    print(f"{args.country}: {len(asns)} ASNs, {len(res['ipv4'])} IPv4 blocks, {len(res['ipv6'])} IPv6 blocks")

    def announced(asn):
        d = api("announced-prefixes", resource=f"AS{asn}")
        return asn, [p["prefix"] for p in d["prefixes"]]

    ann = dict(pool.map(announced, asns))
    pairs = [(a, p) for a, ps in ann.items() for p in ps]
    print(f"{sum(1 for v in ann.values() if v)} active ASNs, {len(pairs)} (ASN, prefix) pairs")

    def validate(pair):
        asn, prefix = pair
        d = api("rpki-validation", resource=f"AS{asn}", prefix=prefix)
        roas = "; ".join(f"AS{r['origin']} {r['prefix']} max{r['max_length']}"
                         for r in d.get("validating_roas", []))
        return asn, prefix, d["status"], roas

    rows = list(pool.map(validate, pairs))
    with open(os.path.join(args.out, "announcements.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["asn", "prefix", "status", "matching_roas"])
        for asn, prefix, st, roas in rows:
            w.writerow([f"AS{asn}", prefix, st, roas])

    counts = {}
    for _, _, st, _ in rows:
        counts[st] = counts.get(st, 0) + 1
    print("RPKI status:", counts)

    def vis(prefix):
        d = api("routing-status", resource=prefix)
        v = d["visibility"]["v6" if ":" in prefix else "v4"]
        return prefix, v["ris_peers_seeing"], v["total_ris_peers"]

    non_valid = sorted({p for _, p, st, _ in rows if st != "valid"})
    with open(os.path.join(args.out, "visibility.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["prefix", "ris_peers_seeing", "ris_peers_total"])
        w.writerows(pool.map(vis, non_valid))

    def holder(asn):
        return f"AS{asn}", api("as-overview", resource=f"AS{asn}").get("holder", "")

    with open(os.path.join(args.out, "as_names.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["asn", "holder"])
        w.writerows(pool.map(holder, asns))

    hist = api("rpki-history", resource=args.country)["timeseries"]
    with open(os.path.join(args.out, "vrp_history_daily.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "family", "vrp_count"])
        for t in hist:
            w.writerow([t["time"][:10], t.get("family", ""), t["rpki"].get("vrp_count", "")])

    print(f"Done. Files written to {args.out}")


if __name__ == "__main__":
    sys.exit(main())
