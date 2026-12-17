"""Regenerate the figures in ../figures from the CSV files in ../data."""
import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

plt.rcParams.update({
    "font.family": ["Carlito", "Calibri", "DejaVu Sans"],
    "font.size": 13,
    "axes.edgecolor": "#c2c2c2",
    "axes.labelcolor": "#666666",
    "xtick.color": "#666666",
    "ytick.color": "#666666",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "figure.facecolor": "#ffffff",
    "axes.facecolor": "#ffffff",
    "text.color": "#191919",
})
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
GOOD, WARN, CRIT = "#0aac23", "#fbb315", "#dc3c3d"
S1, S2 = "#257de0", "#f47230"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "figures") + os.sep


def read(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


AS = read("as_summary.csv")
TOTAL = sum(int(r["announced_prefixes"]) for r in AS)
VALID = sum(int(r["valid"]) for r in AS)
UNKNOWN = sum(int(r["not_found"]) for r in AS)
INVALID = sum(int(r["invalid_asn"]) + int(r["invalid_length"]) for r in AS)


def save(fig, name):
    fig.savefig(OUT + name, dpi=200, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def title(ax, t, sub=None):
    ax.set_title(t, loc="left", fontsize=17, fontweight="bold", color=INK, pad=24 if sub else 10)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=12, color=INK2, va="bottom")


# 1. Status distribution -------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 3.6))
cats = ["Valid", "Not found (no ROA)", "Invalid"]
vals = [VALID, UNKNOWN, INVALID]
cols = [GOOD, WARN, CRIT]
y = [2, 1, 0]
ax.barh(y, vals, color=cols, height=0.55, edgecolor="white", linewidth=2)
for yi, v, c in zip(y, vals, cats):
    ax.text(v + 15, yi, f"{v}  ({100*v/TOTAL:.1f}%)", va="center", fontsize=14, color=INK, fontweight="bold")
ax.set_yticks(y, cats, fontsize=14, color=INK)
ax.set_xlim(0, 1400)
ax.xaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Number of prefixes")
title(ax, f"RPKI status of the {TOTAL:,} prefixes announced by Azerbaijani ASes",
      "Source: RIPEstat, 2–16 December 2026, own measurement")
save(fig, "c1_status.png")

# 2. AZ vs World ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 4.2))
groups = ["Share of valid prefixes", "Share of valid IPv4 address space"]
# Azerbaijan: own measurement (address space = /24 blocks, see paper Table 3); world: ipinfo, Sep 2026
az, world = [round(100 * VALID / TOTAL, 1), 91.7], [70.3, 65.0]
x = [0, 1]; w = 0.34
b1 = ax.bar([i - w/2 - 0.01 for i in x], az, w, color=S1, label="Azerbaijan (own measurement)")
b2 = ax.bar([i + w/2 + 0.01 for i in x], world, w, color=S2, label="World (ipinfo, Sep 2026)")
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.1f}%",
                ha="center", fontsize=14, fontweight="bold", color=INK)
ax.set_xticks(x, groups, fontsize=14, color=INK)
ax.set_ylim(0, 105); ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=12)
title(ax, "Azerbaijan is 20–27 percentage points ahead of the world",
      "Share of RPKI-valid routes, %")
save(fig, "c2_compare.png")

# 3. Yearly VRP history ---------------------------------------------------
H = read("vrp_history_yearly.csv")
yrs = [int(r["year"]) for r in H]
vrp = [int(r["vrp_count_mid_december"]) for r in H]
fig, ax = plt.subplots(figsize=(10, 4.4))
ax.plot(yrs, vrp, color=S1, linewidth=2.5, marker="o", markersize=7,
        markeredgecolor="white", markeredgewidth=2)
for yv, v in zip(yrs, vrp):
    if yv in (2013, 2020, 2022, 2024, 2025, 2026):
        ax.text(yv, v + 55, str(v), ha="center", fontsize=13, color=INK, fontweight="bold")
ax.set_xticks(yrs, [str(v) if v % 2 == 0 or v == 2013 else "" for v in yrs])
ax.set_ylim(0, 1600)
ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.set_ylabel("VRP count")
title(ax, "Validated ROA payloads (VRPs) for Azerbaijan, 2013–2026",
      "Mid-December of each year; source: RIPEstat rpki-history, country = AZ")
save(fig, "c3_history.png")

# 4. Monthly -------------------------------------------------------------
M = read("vrp_history_monthly.csv")
NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
mon = [NAMES[int(r["month"][5:]) - 1] + (("\n" + r["month"][2:4]) if i == 0 or r["month"].endswith("-01") else "") for i, r in enumerate(M)]
mv = [int(r["vrp_count_first_day"]) for r in M]
fig, ax = plt.subplots(figsize=(10, 4.4))
xs = list(range(len(mv)))
ax.plot(xs, mv, color=S1, linewidth=2.5, marker="o", markersize=6,
        markeredgecolor="white", markeredgewidth=1.5)
ax.annotate("30 January 2026: +200 in one day.\n3 days later Delta Telecom\nstarts filtering invalid routes",
            xy=(8, 1005), xytext=(1.2, 1180), fontsize=12, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=1))
ax.annotate("September–November: +410", xy=(17, 1380), xytext=(11.2, 1330), fontsize=12, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=1))
ax.set_xticks(xs, mon, fontsize=11)
ax.set_ylim(600, 1550)
ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.set_ylabel("VRP count")
title(ax, "Two jumps in the last 18 months", "VRP count on the 1st of each month, Azerbaijan")
save(fig, "c4_monthly.png")

# 5. AS breakdown (ASes with non-valid) -----------------------------------
SHORT = {"AS13099": "AZ-Evro Tel", "AS39397": "Metronet", "AS196961": "Teleport", "AS29049": "Delta Telecom",
         "AS200729": "AzInTelecom", "AS203680": "Araz Tech", "AS206977": "State Special Comm.",
         "AS42779": "Azerfon", "AS207251": "Caspel", "AS201167": "Caspian Telecom",
         "AS48830": "TransEuroCom", "AS209700": "PASHA Technology"}
by_asn = {r["asn"]: r for r in AS}
rows = []  # name, valid, unknown, invalid
for asn, short in SHORT.items():
    r = by_asn[asn]
    rows.append((f"{asn} {short}", int(r["valid"]), int(r["not_found"]), int(r["invalid_asn"]) + int(r["invalid_length"])))
rows = rows[::-1]
fig, ax = plt.subplots(figsize=(10, 6))
ys = list(range(len(rows)))
tot = [r[1] + r[2] + r[3] for r in rows]
pv = [100 * r[1] / t for r, t in zip(rows, tot)]
pu = [100 * r[2] / t for r, t in zip(rows, tot)]
pi = [100 * r[3] / t for r, t in zip(rows, tot)]
ax.barh(ys, pv, color=GOOD, height=0.62, edgecolor="white", linewidth=2, label="Valid")
ax.barh(ys, pu, left=pv, color=WARN, height=0.62, edgecolor="white", linewidth=2, label="Not found")
ax.barh(ys, pi, left=[a + b for a, b in zip(pv, pu)], color=CRIT, height=0.62,
        edgecolor="white", linewidth=2, label="Invalid")
for yi, r, t in zip(ys, rows, tot):
    ax.text(101.5, yi, f"{t} prefixes", va="center", fontsize=11, color=INK2)
ax.set_yticks(ys, [r[0] for r in rows], fontsize=12, color=INK)
ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.4, -0.06), ncol=3, fontsize=12)
title(ax, "Problem prefixes are concentrated in a few networks",
      "ASes with at least one non-valid prefix (selection), share of prefixes")
save(fig, "c5_as.png")

# 6. Visibility -------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 3.6))
lab = ["77.244.112.0/20  (Azerfon, VALID)", "Valid prefixes (median of 60 samples)",
       "77.244.124.0/24  (Azerfon, INVALID)"]
val = [100.0, 99.7, 8.4]
col = [GOOD, GOOD, CRIT]
yy = [2, 1, 0]
ax.barh(yy, val, color=col, height=0.55, edgecolor="white", linewidth=2)
for yi, v in zip(yy, val):
    ax.text(v + 1.2, yi, f"{v:.1f}%", va="center", fontsize=14, fontweight="bold", color=INK)
ax.set_yticks(yy, lab, fontsize=13, color=INK)
ax.set_xlim(0, 112); ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
ax.xaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
title(ax, "Only 8% of the Internet sees the invalid route",
      "Share of RIPE RIS's 323 BGP peers that see the route (16 December 2026)")
save(fig, "c6_visibility.png")
print("ok")
