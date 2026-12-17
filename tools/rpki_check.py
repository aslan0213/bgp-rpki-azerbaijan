#!/usr/bin/env python3
"""
rpki_check.py - check BGP routes against RPKI in real time.

Uses only the Python standard library. Data comes from the public
RIPEstat data API (https://stat.ripe.net).

Usage:
  python rpki_check.py                       # my network: IP -> prefix -> AS -> RPKI
  python rpki_check.py AS42779               # every prefix an AS announces
  python rpki_check.py 77.244.124.0/24       # one prefix (or an IP address)
  python rpki_check.py --hijack 213.172.64.0/19 AS666
                                             # "what if AS666 announced this prefix?"
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://stat.ripe.net/data/{}/data.json?{}"
SOURCEAPP = "bgp-rpki-azerbaijan"

# Enable UTF-8 and ANSI colours in the Windows console
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
if sys.platform == "win32":
    import os
    os.system("")

GREEN, RED, YELLOW, GREY, BOLD, RESET = (
    "\033[92m", "\033[91m", "\033[93m", "\033[90m", "\033[1m", "\033[0m")

STATUS = {
    "valid":          (GREEN,  "VALID",            "matches a ROA"),
    "unknown":        (YELLOW, "NOT FOUND",        "no ROA covers this prefix - not protected"),
    "invalid_asn":    (RED,    "INVALID (AS)",     "the ROA authorises a different AS - possible hijack"),
    "invalid_length": (RED,    "INVALID (length)", "prefix is more specific than the ROA's maxLength"),
}


def api(call, **params):
    params["sourceapp"] = SOURCEAPP
    url = API.format(call, urllib.parse.urlencode(params))
    req = urllib.request.Request(url, headers={"User-Agent": SOURCEAPP})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]


def label(status):
    colour, name, _ = STATUS.get(status, (GREY, status.upper(), ""))
    return f"{colour}{name:<18}{RESET}"


def explain(status):
    return STATUS.get(status, ("", "", ""))[2]


def as_name(asn):
    try:
        return api("as-overview", resource=f"AS{asn}").get("holder") or "?"
    except Exception:
        return "?"


def validate(asn, prefix):
    d = api("rpki-validation", resource=f"AS{asn}", prefix=prefix)
    return d["status"], d.get("validating_roas", [])


def visibility(prefix):
    d = api("routing-status", resource=prefix)
    fam = "v6" if ":" in prefix else "v4"
    v = d["visibility"][fam]
    origins = [str(o["origin"]) for o in d.get("origins", [])]
    return v["ris_peers_seeing"], v["total_ris_peers"], origins


def print_roas(roas):
    for r in roas:
        print(f"      ROA: {r['prefix']:<20} maxLength /{r['max_length']:<3} "
              f"authorised AS{r['origin']}")


# --- Modes ---------------------------------------------------------------

def my_network():
    ip = api("whats-my-ip")["ip"]
    print(f"\n{BOLD}Your public IP address:{RESET} {ip}")
    ni = api("network-info", resource=ip)
    prefix, asns = ni.get("prefix"), ni.get("asns", [])
    if not prefix or not asns:
        print("No BGP announcement found for this IP address.")
        return
    for asn in asns:
        print(f"{BOLD}Origin AS:{RESET}   AS{asn} - {as_name(asn)}")
        print(f"{BOLD}Prefix:{RESET}      {prefix}")
        st, roas = validate(asn, prefix)
        print(f"{BOLD}RPKI status:{RESET} {label(st)} {explain(st)}")
        print_roas(roas)
    print(f"\n{GREY}Does your provider drop invalid routes? Test it in a browser: "
          f"https://isbgpsafeyet.com{RESET}\n")


def check_as(asn):
    asn = asn.upper().removeprefix("AS")
    print(f"\n{BOLD}AS{asn} - {as_name(asn)}{RESET}")
    prefixes = [p["prefix"] for p in api("announced-prefixes", resource=f"AS{asn}")["prefixes"]]
    print(f"Prefixes announced in the last 14 days: {len(prefixes)}\n")
    if not prefixes:
        return
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda p: (p, *validate(asn, p)), prefixes))
    counts = {}
    for p, st, roas in sorted(results, key=lambda x: (x[1] == "valid", x[0])):
        counts[st] = counts.get(st, 0) + 1
        if st != "valid" or len(prefixes) <= 15:
            print(f"  {p:<22} {label(st)} {GREY}{explain(st)}{RESET}")
            if st.startswith("invalid"):
                print_roas(roas)
    print(f"\n{BOLD}Summary:{RESET} " + ", ".join(
        f"{STATUS.get(k, ('', k.upper()))[1]}: {v}" for k, v in sorted(counts.items())))
    share = 100 * counts.get("valid", 0) / len(prefixes)
    print(f"Valid share: {share:.1f}%\n")


def check_prefix(prefix):
    if "/" not in prefix:  # a single IP: find the covering prefix
        ni = api("network-info", resource=prefix)
        print(f"\n{prefix} -> {ni.get('prefix')} (AS{', AS'.join(ni.get('asns', []))})")
        prefix = ni.get("prefix")
        if not prefix:
            return
    seeing, total, origins = visibility(prefix)
    print(f"\n{BOLD}Prefix:{RESET} {prefix}")
    print(f"{BOLD}Visibility:{RESET} seen by {seeing} of {total} RIPE RIS peers "
          f"({100 * seeing / max(total, 1):.1f}%)")
    if not origins:
        print("Nobody announces this prefix right now, or the announcement is filtered everywhere.")
    for asn in origins:
        st, roas = validate(asn, prefix)
        print(f"  AS{asn:<8} {as_name(asn)[:40]:<40} {label(st)}")
        print(f"           {GREY}{explain(st)}{RESET}")
        print_roas(roas)
    if origins and seeing < total * 0.5:
        print(f"\n{YELLOW}Note:{RESET} the route is visible in only a small part of the Internet - "
              "networks that enforce ROV reject it.")
    print()


def simulate_hijack(prefix, attacker):
    attacker = attacker.upper().removeprefix("AS")
    print(f"\n{BOLD}Scenario:{RESET} AS{attacker} announces {prefix} as if it were the owner.\n")
    _, _, origins = visibility(prefix)
    if origins:
        print("Real origin(s): " + ", ".join(f"AS{o} ({as_name(o)})" for o in origins))
    st, roas = validate(attacker, prefix)
    print(f"RPKI result for the attacker's announcement: {label(st)}")
    print_roas(roas)
    if st.startswith("invalid"):
        print(f"\n{GREEN}Result:{RESET} routers that enforce ROV will REJECT this announcement. "
              "Networks without ROV may still accept it.")
    elif st == "unknown":
        print(f"\n{RED}Result:{RESET} there is no ROA - RPKI cannot stop this hijack. "
              "The prefix holder should create a ROA.")
    else:
        print(f"\n{RED}Result:{RESET} the announcement is valid (this AS is authorised).")

    # A subtler attack: a more specific prefix with the real owner's ASN (RFC 9319)
    if origins and "/" in prefix and ":" not in prefix:
        net, length = prefix.split("/")
        if int(length) < 24:
            sub = f"{net}/24"
            st2, _ = validate(origins[0], sub)
            print(f"\n{BOLD}Second scenario (forged origin):{RESET} the attacker announces {sub} "
                  f"and appends the real owner (AS{origins[0]}) to the end of the AS_PATH.")
            print(f"RPKI result: {label(st2)}")
            if st2 == "valid":
                print(f"{RED}The ROA's maxLength is too loose - this attack passes ROV.{RESET}")
            else:
                print(f"{GREEN}maxLength is tight - the more specific hijack is invalid too.{RESET}")
    print()


def main(argv):
    try:
        if len(argv) == 1:
            my_network()
        elif argv[1] == "--hijack" and len(argv) == 4:
            simulate_hijack(argv[2], argv[3])
        elif argv[1].upper().startswith("AS"):
            check_as(argv[1])
        elif argv[1] in ("-h", "--help"):
            print(__doc__)
        else:
            check_prefix(argv[1])
    except urllib.error.URLError as e:
        print(f"{RED}Could not reach RIPEstat:{RESET} {e}. Check your Internet connection.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
