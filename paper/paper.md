# BGP Hijacking and RPKI: A Measurement Study of Routing Security in Azerbaijan

*Aslan Mammadov · December 2026*

> Also available as [Word document](BGP_RPKI_Azerbaijan.docx). Data: [`../data`](../data), figures: [`../figures`](../figures).

## Introduction

The Internet is not a single network. It is a federation of roughly 90,000 independent networks called autonomous systems (ASes). These networks tell each other which IP addresses can be reached through them using the Border Gateway Protocol (BGP). BGP was designed in 1989, when the Internet consisted of a few hundred organisations that knew one another, and it is built on trust: if an AS announces “these addresses are mine”, its neighbours accept the claim without checking it and pass it on to other networks.

Today this trust model is a serious weakness. In 2008 a configuration mistake at Pakistan Telecom made YouTube unreachable for most of the world for about two hours. In 2018 attackers used BGP to take over Amazon’s DNS addresses and steal cryptocurrency. In 2024 the password of a RIPE NCC account was stolen and Spain’s second-largest mobile operator was offline for hours. None of these attacks touched the victim’s own servers; all of them worked by falsifying the Internet’s “road map”.

The main technical answer to this problem is **RPKI** (Resource Public Key Infrastructure). RPKI lets address holders publish a cryptographically signed statement that “only this AS may announce this prefix”, and lets routers discard announcements that contradict it. This study measures how far this defence has actually been deployed in Azerbaijan’s part of the Internet.

**Goal:** to measure, using open data, how well the BGP announcements of autonomous systems registered in Azerbaijan are protected by RPKI, to explain the causes of the problems found, and to propose improvements.

The study answers three questions:

- **Q1.** What share of the prefixes announced by Azerbaijani ASes is covered by ROAs, and how does this compare with the global average?
- **Q2.** What causes the announcements that fail RPKI validation: attacks or misconfiguration?
- **Q3.** Do Azerbaijani providers filter RPKI-invalid routes (Route Origin Validation)?

A small Python tool written for this project (Appendix B) checks any AS, prefix or the user’s own network in real time and can be used for live demonstrations. The scripts, measurement data and figures are published in an open GitHub repository: https://github.com/aslan0213/bgp-rpki-azerbaijan.

## 1. How BGP works and why it is fragile

### 1.1. Autonomous systems and BGP

An autonomous system is a set of IP networks operated under a single routing policy. Each AS receives a unique number (ASN) from a regional Internet registry; for Azerbaijan this is RIPE NCC. For example, Delta Telecom is AS29049, Azercell is AS31721 and Bakcell is AS197830. Routes are exchanged between ASes with external BGP (eBGP) and inside an AS with internal BGP (iBGP) (RFC 4271).

BGP is a path-vector protocol. Every announcement has two key parts: a **prefix** (for example 77.244.112.0/20) and an **AS_PATH**, the sequence of ASes the announcement has passed through. The last element of the AS_PATH is the AS that first announced the prefix and is called the **origin AS**. When a router receives several paths for the same prefix, it picks the best one by its attributes: LOCAL_PREF, AS_PATH length, ORIGIN, MED and so on.

### 1.2. Longest prefix match

When a packet is forwarded, a simpler rule applies before any BGP attribute: **longest prefix match**. If the routing table contains both 208.65.152.0/22 and 208.65.153.0/24, a packet to 208.65.153.x is sent along the /24 route because it is more specific; AS_PATH length plays no role. This rule is the attacker’s most effective weapon: an AS that announces a narrower prefix pulls the traffic towards itself across the whole Internet.

### 1.3. Why BGP is vulnerable

Classic BGP has no mechanism to check whether an announcement is true. A router cannot tell whether the claim “AS X holds 203.0.113.0/24” is correct, nor can it verify the AS_PATH. For many years the main protection was prefix filters (prefix-lists) that providers wrote by hand for their customers, and route objects in IRR databases. IRR objects, however, are unsigned, quickly become outdated and can be created by almost anyone. As a result, BGP security has depended on the discipline of each individual provider.

In terms of the CIA triad, BGP attacks affect all three properties. Intercepting traffic breaks **confidentiality**. Redirecting traffic to a fake server (for example, forged DNS answers) breaks **integrity**. Sending traffic into a “black hole” breaks **availability**.

## 2. Types of BGP attacks

The literature and RFC 7908 classify BGP anomalies as shown below. The table also shows whether RPKI can stop each type.

*Table 1. BGP attack types and the effect of RPKI*

| Type | Mechanism | Does RPKI ROV stop it? |
| --- | --- | --- |
| Exact-prefix hijack | The attacker announces someone else’s prefix, with the same length, from its own AS. Part of the Internet prefers it because the path is shorter. | Yes: the origin AS does not match the ROA (invalid) |
| Sub-prefix hijack | A narrower prefix is announced (e.g. a /24 instead of a /22). Because of longest prefix match almost all traffic goes to the attacker. | Yes, if the ROA’s maxLength is kept tight |
| Forged-origin hijack | The attacker appends the real owner’s ASN to the end of the AS_PATH and pretends to be a transit network. | No: the origin looks correct. With a loose maxLength even the sub-prefix variant is valid (RFC 9319) |
| Route leak | An AS passes routes learned from one provider to another provider and becomes an unintended transit. | No: the origin is correct. ASPA and RFC 9234 (OTC) are needed |
| AS_PATH manipulation | ASes are removed from the path to make the route look shorter and more attractive. | No: BGPsec or ASPA is needed |

RPKI ROV therefore does not stop every attack. For the most common cases, however — accidental misconfiguration and simple hijacks — it is the first and most effective line of defence.

## 3. Real incidents

### 3.1. Pakistan Telecom and YouTube (2008)

On 24 February 2008 the Pakistani government ordered access to YouTube to be blocked inside the country. To do so, Pakistan Telecom (AS17557) routed YouTube’s prefix 208.65.153.0/24 into a black hole inside its network. The announcement, however, leaked to its transit provider PCCW Global (AS3491) in Hong Kong and from there to the rest of the world. YouTube itself announced 208.65.152.0/22, so Pakistan’s /24 was more specific and most of the world’s YouTube traffic went to Pakistan. About an hour later YouTube started announcing the same /24 and then /25 prefixes to win the traffic back, and a little over two hours after the start PCCW stopped the Pakistani announcements.

**Lesson:** the wrong announcement alone was not the problem. The transit provider’s failure to filter its customer turned a local mistake into a global incident.

### 3.2. Amazon Route 53 and MyEtherWallet (2018)

On 24 April 2018, for about two hours, the US provider eNet (AS10297) announced several /24 prefixes belonging to Amazon’s Route 53 DNS service. Using a compromised server, the attackers answered DNS queries sent to Route 53 and returned a fake IP address for myetherwallet.com, sending users to a phishing site. The fake site presented a self-signed certificate; users who ignored the browser warning lost about 150,000 US dollars’ worth of Ether.

**Lesson:** a BGP hijack can be the tool for an attack on a higher layer (DNS, web). Here TLS certificate validation was the last line of defence.

### 3.3. Rostelecom (2020)

On 1 April 2020 Russia’s largest operator Rostelecom (AS12389) announced, for about an hour, more than 8,800 prefixes belonging to over 200 networks, including Google, Amazon, Facebook, Akamai, Cloudflare and Hetzner. Experts believe an internal traffic-engineering system leaked the routes to the outside world by mistake. Large transit providers that enforced ROV, such as Telia and NTT, rejected the announcements, which considerably limited the spread. It was one of the first large-scale demonstrations of ROV working during a real incident.

### 3.4. Orange España: RPKI as a weapon (2024)

On 3 January 2024 an attacker logged into Orange España’s RIPE NCC account. The password had been stolen by malware on an employee’s computer, and two-factor authentication was not enabled. The attacker created bogus ROAs that authorised a different AS (AS49581) for Orange’s prefixes. Every RPKI-validating network then treated Orange’s own announcements as invalid and dropped them, and millions of the operator’s customers were offline for several hours.

**Lesson:** RPKI’s strength is also its risk. The account that manages ROAs must be protected like critical infrastructure: strong passwords, two-factor authentication and monitoring of logins and changes.

### 3.5. Cloudflare 1.1.1.1 (2024)

On 27 June 2024 a network in Brazil announced the route 1.1.1.1/32 for Cloudflare’s well-known DNS resolver. At the same time another AS (AS262504) leaked 1.1.1.0/24 without authorisation. Users in about 300 networks in 70 countries could not reach the service. Because Cloudflare’s prefixes are signed with ROAs, networks that enforce ROV rejected the bogus announcements automatically; the impact was felt mainly in networks without ROV.

### 3.6. Regional context: Azerbaijan

Azerbaijan has not been untouched by such events. In April 2008 an operator in Norway reported on the NANOG mailing list that it was receiving, via TeliaSonera, a suspicious prefix originated by AS29049 (Delta Telecom), and asked TeliaSonera to apply prefix filtering; the discussion did not establish who actually held the prefix. On 12 March 2023 Iran’s state operator TIC (AS49666) leaked more than 20,000 routes learned from Telecom Armenia for 20 minutes; according to Kentik’s analysis, the leak misdirected traffic from several countries, including Azerbaijan.

On 22 August 2025 the Ministry of Digital Development and Transport reported a DDoS attack against Delta Telekom, one of the country’s main international gateway operators. This was not a BGP hijack, but it showed BGP being used defensively: traffic was immediately rerouted through AzerTelecom and Aztelekom, preventing a full outage. The incident also showed how much the country’s international connectivity depends on a small number of operators — a dependency that is visible in the measurements below as well.

## 4. RPKI and route origin validation

### 4.1. Key concepts

RPKI (RFC 6480) is a certificate hierarchy that proves who holds which IP addresses and AS numbers. The trust anchors belong to the five regional Internet registries (RIPE NCC, ARIN, APNIC, LACNIC, AFRINIC). Each address holder uses its resource certificate to sign a **ROA** (Route Origin Authorization, RFC 9582). A ROA contains three pieces of information:

- **prefix**, e.g. 77.244.112.0/20;
- **authorised origin AS**, e.g. AS42779;
- **maxLength**, the most specific prefix length this AS may announce (e.g. with maxLength /20, announcing a /21 or a /24 is not allowed).

Providers run **relying party** (validator) software (Routinator, rpki-client, FORT) that downloads all ROAs and checks their signatures. The result is a list of **VRPs** (Validated ROA Payloads), which is sent to routers over the RTR protocol (RFC 8210). The router compares every BGP announcement with the VRPs. This process is called **Route Origin Validation (ROV)** (RFC 6811).

### 4.2. The three validation states

*Table 2. ROV validation states*

| State | Condition | Recommended action |
| --- | --- | --- |
| Valid | At least one covering VRP exists, the origin AS matches and prefix length ≤ maxLength | Accept |
| Invalid | Covering VRPs exist but none match: either the AS differs (invalid_asn) or the prefix is longer than maxLength (invalid_length) | Reject (drop) |
| Not found (unknown) | No VRP covers the prefix, i.e. the holder has not created a ROA | Accept (no protection) |

An important detail: ROV protects only prefixes **that have a ROA**. A prefix without a ROA is “not found” and can be hijacked by any AS. Defence therefore has two sides: address holders must create ROAs, and providers must filter invalid announcements. This study measures both sides separately.

### 4.3. Configuring ROV on a router

A minimal example for Cisco IOS XE is shown below. The router opens an RTR session to the validator at 10.0.0.10 and uses a route-map to reject invalid announcements from a neighbour:

```
router bgp 65001
 bgp rpki server tcp 10.0.0.10 port 3323 refresh 300
 address-family ipv4
  neighbor 203.0.113.1 route-map RPKI-IN in
!
route-map RPKI-IN deny 10
 match rpki invalid
route-map RPKI-IN permit 20
```

The logic is the familiar ACL and route-map logic; the difference is that the rules are not written by hand but come automatically from a cryptographically signed database.

### 4.4. Limitations of RPKI and next steps

- **Only the origin is checked.** The rest of the AS_PATH is not validated. **ASPA** (AS Provider Authorization) is being developed against forged-origin hijacks and route leaks; as of November 2026 the ASPA verification document is in the IESG stage at the IETF (draft-ietf-sidrops-aspa-verification-29). According to Hurricane Electric’s July 2026 report, only 2.5% of routed ASes have published an ASPA record.
- **Loose maxLength.** If a ROA’s maxLength is wider than needed, an attacker can announce a more specific prefix with a forged origin and the announcement is considered valid. RFC 9319 recommends using maxLength only when strictly necessary.
- **Account security.** The Orange España incident showed that if a registry account is compromised, ROAs can be turned into a weapon.
- **BGPsec** (RFC 8205) signs the whole path, but because of its computational cost and backward-compatibility issues it is practically not deployed.
- **MANRS** defines organisational norms for operators: route filtering, anti-spoofing measures, coordination between operators and global validation of routing information.

## 5. Methodology

All measurements were taken on 16 December 2026 using RIPE NCC’s public RIPEstat data API. A Python script that repeats the measurement (scripts/collect_ripestat.py) and all results are available in the https://github.com/aslan0213/bgp-rpki-azerbaijan repository. The steps were:

1. **Scope.** The country-resource-list call identified 125 ASNs, 232 IPv4 blocks and 75 IPv6 blocks registered in Azerbaijan (AZ).
2. **Announcements.** For each ASN, the announced-prefixes call collected the prefixes seen by RIPE RIS collectors in the previous 14 days (2–16 December 2026). 105 ASes announced at least one prefix, giving 1,241 (AS, prefix) pairs.
3. **RPKI validation.** For every pair, the rpki-validation call returned the status (valid, invalid_asn, invalid_length, unknown) and the matching ROAs.
4. **Visibility.** For all non-valid prefixes and a sample of 60 valid ones, the routing-status call returned how many RIS peers (out of 323) see the route.
5. **History.** The rpki-history call returned the daily number of VRPs for Azerbaijan from 2012 to 2026.
6. **ROV.** Data on whether providers filter invalid routes was taken from the public API of RoVista, a joint project of Virginia Tech, IIJ and RIPE NCC (38 Azerbaijani ASes, last updated 9 October 2026).
7. **Comparison.** Global figures come from reports by ipinfo (September 2026), Hurricane Electric (July 2026) and APNIC (February 2026).

**Limitations.** (1) “Azerbaijani networks” means announcements by ASNs registered in AZ; Azerbaijani addresses announced by foreign ASes are not included. (2) The 14-day window also captures short-lived announcements. (3) RIS reflects what 323 BGP peers see, not the whole Internet. (4) RoVista has recently measured with few invalid targets, so its results should be interpreted with care. (5) The global sources use slightly different methods, so the comparison shows the general trend rather than an exact difference.

## 6. Results

### 6.1. Overall picture

Of the 1,241 announcements, 1,119 (**90.2%**) were valid, 85 (6.8%) had no ROA and 37 (3.0%) were invalid. Of the invalid ones, 28 failed because of prefix length and 9 because of an origin AS mismatch.

![Figure 1. RPKI status of prefixes announced by Azerbaijani ASes](../figures/c1_status.png)

*Figure 1. RPKI status of prefixes announced by Azerbaijani ASes*

*Table 3. Breakdown by address family*

|  | Valid | Not found | Invalid | Total | Valid % |
| --- | --- | --- | --- | --- | --- |
| IPv4 prefixes | 1056 | 76 | 37 | 1169 | 90.3% |
| IPv6 prefixes | 63 | 9 | 0 | 72 | 87.5% |
| IPv4 address space (/24 blocks) | 2401 | 216 | 1 | 2618 | 91.7% |

### 6.2. Comparison with the world

According to ipinfo’s September 2026 report, 70.3% of routed prefixes and 65.0% of routed IPv4 address space worldwide are RPKI-valid. Azerbaijan’s figures (90.2% and 91.7%) are 20–27 percentage points higher. A likely explanation is that Azerbaijani operators belong to the RIPE NCC region: RIPE NCC has made creating ROAs in its portal very simple, and the region has historically led ROA adoption.

![Figure 2. Share of RPKI-valid routes: Azerbaijan vs. world](../figures/c2_compare.png)

*Figure 2. Share of RPKI-valid routes: Azerbaijan vs. world*

### 6.3. Growth over time

From 2013 to 2017 there were only 37–41 VRPs for Azerbaijan. Rapid growth started in 2022 (from 135 to 296) and accelerated in 2026: within one year the number of VRPs rose from 806 to 1,426, an increase of 77%.

![Figure 3. Number of VRPs for Azerbaijan](../figures/c3_history.png)

*Figure 3. Number of VRPs for Azerbaijan*

The daily data show two jumps. First, on **30 January 2026** the number of VRPs rose in a single day from 789 to 989. Three days later, on **2 February 2026**, RoVista recorded that Delta Telecom (AS29049) had started filtering invalid routes (section 6.8). The two changes happening only three days apart may point to a single project, but the open data are not enough to confirm this. The second jump happened between September and November 2026 (+410 VRPs).

![Figure 4. VRP count over the last 18 months](../figures/c4_monthly.png)

*Figure 4. VRP count over the last 18 months*

### 6.4. Anatomy of the invalid announcements

Each of the 37 invalid announcements was examined individually. None showed signs of an external attack. Every one was caused either by misconfiguration or by a transition window while address space was being moved from one AS to another.

*Table 4. Classification of invalid announcements*

| AS | Prefixes | Cause | Current state |
| --- | --- | --- | --- |
| AS13099 AZ-Evro Tel | 23 × /24 (inside 213.172.64.0/19) | ROA for the /19 has maxLength 19, so the /24s are not allowed (invalid_length) | Announced for a few hours on 13–14 December, now withdrawn. The covering /19 is valid |
| AS29049 Delta Telecom | 31.171.24.0/24 … 31.171.31.0/24 (8) | The ROA now authorises AS200446 (SELNET) (invalid_asn) | Withdrawn at 08:00 on 2 December; AS200446 announces the /21 validly from 16:00 the same day |
| AS29049 Delta Telecom | 94.20.41.0/24 | Delta’s ROA is for the /16 (maxLength 16); the ROA for the /24 authorises AS200446 | AS200446 announces the same prefix validly (MOAS) |
| AS42779 Azerfon | 77.244.124–127.0/24 (4) | ROAs exist for the /23s and the /20; the /24s are not allowed (invalid_length) | Announced continuously, but seen by only 8.4% of RIS peers |
| AS219343 TTC Service | 79.182.136.0/24 | The ROA authorises AS834 (invalid_asn) | Withdrawn on 2 December |

The most instructive case is the one between Delta Telecom and SELNET. While address space was being handed over, the ROA was changed to the new AS in advance, but the old announcement kept propagating for a while. The correct order is: first create an additional ROA for the new AS, then move the announcement, and delete the old ROA last. This order also prevents short periods of unreachability.

![Figure 5. ASes with at least one non-valid prefix (selection)](../figures/c5_as.png)

*Figure 5. ASes with at least one non-valid prefix (selection)*

### 6.5. What happens to invalid routes: does ROV work?

The Azerfon case shows ROV working in real time. The prefix 77.244.124.0/24 is announced continuously, but only 27 of RIPE RIS’s 323 BGP peers (8.4%) see it, while all 323 peers see the same company’s valid 77.244.112.0/20. In other words, the world’s major transit providers reject the invalid /24s. Traffic still arrives via the covering /20, so users do not notice a problem, but the operator’s traffic engineering with the /24s effectively does not work.

![Figure 6. Visibility of valid and invalid routes](../figures/c6_visibility.png)

*Figure 6. Visibility of valid and invalid routes*

Overall, 32 of the 37 invalid prefixes are currently seen by no peer at all, i.e. they have been withdrawn. The median visibility of the valid sample is 99.7%.

### 6.6. Networks without ROAs

The 85 prefixes without ROAs are also concentrated in a few ASes: Metronet (14/14), Teleport (10/10), AzInTelecom (8/21), Araz Tech (8/15), the State Service of Special Communication and Information Security (7/26), Caspel (5/11), Caspian Telecom (5/17) and TransEuroCom (5/18). Any AS can hijack these prefixes, and ROV will not protect them.

The **financial sector** deserves special attention. No ROA covers the prefixes announced by the Central Bank (AS209374), Xalq Bank (AS213379), Unibank (AS215800), PASHA Technology (AS209700) or Xalq Sigorta (AS204840), and two of Kapital Bank’s three prefixes have none either. By contrast, the International Bank of Azerbaijan (AS204016) and Azericard (AS201390) have created ROAs. The 2018 MyEtherWallet incident showed that financial services are an attractive target for BGP attacks.

### 6.7. maxLength risk

Only 24 valid IPv4 announcements (2.3%) are covered by a ROA whose maxLength is greater than the announced prefix length; in these cases a forged-origin sub-prefix hijack is possible. 15 of them belong to AG Telekom (AS57293), 4 to Uninet (AS39232) and 3 to AzInTelecom (AS200729). ipinfo puts the global average at 16.2%, so Azerbaijani operators have mostly created tight, correct ROAs. The invalid announcements of AZ-Evro Tel and Azerfon also show that with a tight maxLength, unauthorised sub-prefixes really do become invalid.

### 6.8. ROV deployment

*Table 5. ROV in Azerbaijani networks (RoVista)*

| AS | ROV score | Note |
| --- | --- | --- |
| AS29049 Delta Telecom | 100% | Since 2 February 2026 (0% before) |
| AS34170 Aztelekom | 100% | Since the same day; probably thanks to upstream filtering |
| AS202993 Institute of Information Technology (ANAS) | 100% | Since 2021 |
| AS204986 Sparktel, AS205367 NetPoint | 100% | Since March 2025 |
| AS196925 AzerTelecom | 0% | — |
| AS31721 Azercell, AS197830 Bakcell | 0% | — |
| AS28787 Aztelekom, AS39232 Uninet, AS15723 AzerOnline, AS200729 AzInTelecom | 0% | — |

Of the 38 Azerbaijani ASes measured by RoVista, only a few filter invalid routes. The most important change happened at Delta Telecom in February 2026. Because Delta is one of the country’s main international gateways, networks that reach the Internet through it are partially protected. According to RoVista, however, traffic of subscribers of large operators such as AzerTelecom, Azercell and Bakcell can still follow invalid routes.

## 7. Discussion and recommendations

### 7.1. Answers to the research questions

- **Q1.** 90.2% of Azerbaijani prefixes (91.7% of IPv4 address space) are covered by ROAs — well above the global average (70.3% and 65.0%).
- **Q2.** All 37 invalid announcements are explained by misconfiguration or by address transfers. No sign of an external hijack was found during the measurement period.
- **Q3.** ROV is the weak side. Most large operators do not filter invalid routes. Address holders have protected their own prefixes, but users in the country are not yet fully protected from being routed along hijacked paths.

### 7.2. Checklist for operators

1. Create ROAs for all announced prefixes and limit maxLength to the lengths actually announced.
2. If you announce /24s for traffic engineering, create separate ROAs for them (see the Azerfon and AZ-Evro Tel cases).
3. Follow the right order when moving address space: new ROA → move the announcement → delete the old ROA.
4. Enforce ROV on border routers: run at least two independent validators (Routinator, rpki-client) and reject invalid announcements.
5. Make two-factor authentication mandatory on the RIPE NCC account and monitor ROA changes (the Orange España lesson).
6. Set up BGP monitoring for your prefixes (RIPEstat, BGPalerter) and receive automatic hijack alerts.
7. Join MANRS and start publishing ASPA records now.

### 7.3. For regulators and organisations

Creating ROAs could be made a minimum requirement for critical information infrastructure, starting with banks and government bodies. It takes a few minutes of administrative work and requires no hardware. Requiring ROV from providers in public Internet procurement could also be an effective incentive; the US FCC and NIST have been discussing similar approaches in recent years.

## 8. Reproducing the results and live demo

The measurements can be repeated with the scripts in the repository, and the results can be shown live with tools/rpki_check.py (Appendix B) and Cloudflare’s isbgpsafeyet.com. A suggested demo scenario:

1. **Is your network protected?** Run python tools/rpki_check.py on the audience’s network. The tool shows the public IP address, the AS that announces it and its RPKI status.
2. **An invalid route in real time.** python tools/rpki_check.py 77.244.124.0/24 shows Azerfon’s invalid /24 and that only about 8% of RIS peers see it.
3. **Hijack simulation.** python tools/rpki_check.py --hijack 213.172.64.0/19 AS666 answers “what if AS666 hijacked this prefix?”. The result is invalid, and a router that enforces ROV rejects the announcement.
4. **Does your provider filter?** Open isbgpsafeyet.com on a phone, first over Wi-Fi and then over mobile data, and compare the results.

## Conclusion

This study examined the threats that follow from BGP’s trust-based design, real incidents and the RPKI defence mechanism, and — most importantly — carried out an original measurement of Azerbaijan’s Internet. 1,241 announcements from 105 active ASes were checked. 90.2% of prefixes are protected by RPKI, well above the global average. Every problematic announcement was caused by misconfiguration or address transfers. The Azerfon case showed that invalid routes are rejected by 92% of RIS peers, i.e. that global ROV works in real time.

Azerbaijan’s main gap is on the ROV side: most of the country’s large operators do not yet filter invalid routes. Address holders have protected their prefixes, but providers do not yet fully protect their subscribers from hijacked routes. Delta Telecom’s move to ROV in 2026 is the first big step. The recommended measures — creating ROAs, enforcing ROV and protecting registry accounts — are mostly a matter of configuration and discipline and do not require major investment.

## References

1. Rekhter Y., Li T., Hares S. RFC 4271: A Border Gateway Protocol 4 (BGP-4). IETF, 2006.
2. Lepinski M., Kent S. RFC 6480: An Infrastructure to Support Secure Internet Routing. IETF, 2012.
3. Mohapatra P. et al. RFC 6811: BGP Prefix Origin Validation. IETF, 2013.
4. Sriram K. et al. RFC 7908: Problem Definition and Classification of BGP Route Leaks. IETF, 2016.
5. Lepinski M., Sriram K. RFC 8205: BGPsec Protocol Specification. IETF, 2017.
6. Bush R., Austein R. RFC 8210: The RPKI to Router Protocol, Version 1. IETF, 2017.
7. Gilad Y. et al. RFC 9319: The Use of maxLength in the RPKI. IETF, 2022.
8. Snijders J. et al. RFC 9582: A Profile for Route Origin Authorizations (ROAs). IETF, 2024.
9. Azimov A. et al. BGP AS_PATH Verification Based on ASPA Objects. draft-ietf-sidrops-aspa-verification-29, 2026.
10. RIPE NCC. YouTube Hijacking: A RIPE NCC RIS case study. https://www.ripe.net/publications/news/youtube-hijacking-a-ripe-ncc-ris-case-study/
11. Internet Society (MANRS). What Happened? The Amazon Route 53 BGP Hijack to Take Over Ethereum Cryptocurrency Wallets, 2018.
12. Catchpoint. April Fools’ BGP Hijack (Rostelecom), 2020. https://www.catchpoint.com/blog/bgp-hijack-april-fools
13. Madory D. Digging into the Orange España Hack. Kentik, 2024. https://www.kentik.com/blog/digging-into-the-orange-espana-hack
14. Cloudflare. Cloudflare 1.1.1.1 incident on June 27, 2024. https://blog.cloudflare.com/cloudflare-1111-incident-on-june-27-2024
15. Kentik. BGP leak in Iran impacts 20,000+ routes, 2023. https://www.kentik.com/analysis/bgp-leak-in-iran-affects-20-000-routes/
16. JAM News. Expert: Russia may be behind attack on Delta Telekom in Azerbaijan, 22.08.2025. https://jam-news.net/?p=216205
17. NANOG mailing list. Calling TeliaSonera – time to implement prefix filtering, 15.04.2008.
18. Li W. et al. RoVista: Measuring and Analyzing the Route Origin Validation (ROV) in RPKI. ACM IMC, 2023. https://rovista.netsecurelab.org
19. ipinfo. RPKI now protects 65.0% of the world’s IPv4 address space, 2026. https://ipinfo.io/reports/rpki-country
20. Hurricane Electric. RPKI and ASPA adoption report. https://bgp.he.net/report/rpki_and_aspa
21. APNIC Blog. Routing security in APAC: Trends from the APNIC region, 24.03.2026.
22. RIPE NCC. RIPEstat Data API. https://stat.ripe.net/docs/data-api/
23. Cloudflare. Is BGP Safe Yet? https://isbgpsafeyet.com
24. Mammadov A. BGP Hijacking and RPKI: A Measurement Study of Azerbaijan — code and data. GitHub, 2026. https://github.com/aslan0213/bgp-rpki-azerbaijan

## Appendix A. Prefixes without ROAs

Measurement period: 2–16 December 2026. Invalid announcements are listed in detail in Table 4; here the prefixes without a ROA (not found) are grouped by AS. The full list is also available as data/non_valid_prefixes.csv.

*Table A1. Prefixes without ROAs*

| AS | Prefixes |
| --- | --- |
| AS39397 Metronet | 89.147.192.0/18, 89.147.207.0/24, 89.147.208.0/24, 89.147.254.0/24, 185.34.72.0/24, 185.34.74.0/23, 185.34.74.0/24, 185.34.75.0/24, 185.40.176–179.0/24 (4), 2a04:4b80::/29, 2a04:8380::/29 |
| AS199985 Metronet | 185.34.73.0/24 |
| AS48542 Start Telecom | 89.147.193.0/24, 89.147.194.0/24 |
| AS196961 Teleport | 109.205.160.0/21, 109.205.160.0/22, 109.205.160–167.0/24 (8) |
| AS200729 AzInTelecom | 188.72.128.0/18, 188.72.128.0/20, 188.72.128.0/24, 188.72.138.0/24, 188.72.144.0/21, 188.72.168.0/21, 188.72.176.0/20, 188.72.189.0/24 |
| AS203680 Araz Tech | 185.47.4–6.0/24 (3), 185.77.248.0/24, 193.143.231.0/24, 194.39.184.0/24, 194.39.243.0/24, 2a13:9c80::/29 |
| AS206977 State Service of Special Communication | 178.76.0.0/22, 178.76.4–7.0/24 (4), 185.93.90.0/24, 91.103.137.0/24 |
| AS207251 Caspel | 185.161.224.0/22, 185.161.224–227.0/24 (4) |
| AS201167 Caspian Telecom | 185.43.188–191.0/24 (4), 2a01:49e0::/32 |
| AS48830 TransEuroCom | 93.88.80.0/20, 185.36.200–203.0/24 (4) |
| AS209700 PASHA Technology | 91.132.192–195.0/24 (4) |
| AS210293 Kapital Bank | 160.202.24.0/22, 160.202.26.0/24 |
| AS209360 Bulud Telecom | 130.193.74.0/24, 2a0d:2700::/29 |
| AS29049 Delta Telecom | 2a01:6480:44::/48, 2a01:6480:45::/48 |
| Single-prefix ASes | AS209374 Central Bank 5.252.48.0/22; AS213379 Xalq Bank 193.41.128.0/24; AS215800 Unibank 91.220.216.0/24; AS204840 Xalq Sigorta 167.150.216.0/24; AS210665 IDDA 31.222.225.0/24; AS202993 ANAS IIT 185.147.24.0/24; AS211995 A2Z 195.26.9.0/24; AS44725 Sinam 92.39.80.0/21; AS29584 AzEduNet 2a00:8d40::/32; AS214682 Epro.io 2a0b:f5c0::/29 |

## Appendix B. Scripts and GitHub repository

All code and data for this study are published in an open GitHub repository: **https://github.com/aslan0213/bgp-rpki-azerbaijan**. It contains:

- **tools/rpki_check.py** — checks any AS, prefix or your own network against RPKI in real time (used for the live demo);
- **scripts/collect_ripestat.py** — repeats the measurement in this study for any country (e.g. --country AZ);
- **scripts/make_figures.py** — rebuilds the figures from the CSV files in the data folder;
- **data/** — measurement results (AS summary, 122 non-valid prefixes, VRP history, RoVista scores);
- **paper/** and **slides/** — this paper and the presentation.

The scripts require Python 3.9+ and no third-party packages (only the figure script needs matplotlib). Data comes from the public RIPEstat API. Examples:

```
git clone https://github.com/aslan0213/bgp-rpki-azerbaijan.git
cd bgp-rpki-azerbaijan
python tools/rpki_check.py                      # my network
python tools/rpki_check.py AS42779              # all prefixes of an AS
python tools/rpki_check.py 77.244.124.0/24      # a prefix or an IP address
python tools/rpki_check.py --hijack 213.172.64.0/19 AS666
python scripts/collect_ripestat.py --country AZ # repeat the measurement
```

In hijack mode the tool checks two scenarios. In the first, the attacker announces the prefix from its own AS and the result is invalid_asn. In the second, a more specific /24 is announced with the real owner’s ASN (forged origin). With a tight maxLength this is also invalid_length; with a loose one it would be valid. This illustrates why RFC 9319 recommends a tight maxLength.
