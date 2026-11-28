from datetime import timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib
import pandas as pd
from matplotlib import patheffects
from matplotlib.collections import PolyCollection
from matplotlib.dates import DateFormatter, HourLocator, date2num
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from . import cost

INK = "#191919"
SOFT = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
BLOCK = "#d9d9d9"
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": SOFT,
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": SOFT,
    "ytick.color": SOFT,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "legend.frameon": False,
    "savefig.facecolor": "white",
}
NAMES = ["spread_map.png", "reports_timeline.png", "workday_overlap.png", "cost_estimates.png"]
HALO = [patheffects.withStroke(linewidth=3, foreground="white")]
UTC_TICKS = DateFormatter("%a %H:%M", tz=timezone.utc)
PLACES = {
    "right": (1, 0, "left", "center"),
    "left": (-1, 0, "right", "center"),
    "above": (0, 1, "center", "bottom"),
    "below": (0, -1, "center", "top"),
}


def heading(fig, title, subtitle):
    fig.text(0.015, 0.965, title, fontsize=15, fontweight="bold", color=INK, va="top")
    fig.text(0.015, 0.912, subtitle, fontsize=10.5, color=SOFT, va="top")


def money(value):
    if value >= 1e9:
        return f"${value / 1e9:.1f}B".replace(".0B", "B")
    return f"${value / 1e6:.0f}M"


def describe(row):
    low, mid, high = (row[c] for c in cost.LEVELS)
    if pd.notna(low) and pd.notna(mid):
        return f"{money(mid)} ({money(low)} to {money(high)})"
    if pd.notna(low):
        return f"{money(low)} to {money(high)}"
    if pd.notna(high):
        return f"{money(mid)}, up to {money(high)}"
    return money(mid)


def compact(value, _=None):
    return f"{value / 1000:.0f}K" if value >= 1000 else f"{value:.0f}"


def clock(moment, tz):
    return f"{moment.astimezone(ZoneInfo(tz)):%a %H:%M}"


def part_of_day(moment, tz, parts):
    local = moment.astimezone(ZoneInfo(tz))
    hour = local.hour + local.minute / 60
    chosen = parts[0]
    for part in parts:
        if hour >= part[1]:
            chosen = part
    return chosen[0], chosen[2], local.utcoffset().total_seconds()


def outer_rings(geometry):
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"][0]]
    return [polygon[0] for polygon in geometry["coordinates"]]


def nums(series):
    return date2num(series.dt.tz_convert(None).to_numpy())


def spread_map(frames, cfg, path):
    shade, groups = {}, {}
    for _, region in frames["regions"].iterrows():
        label, color, offset = part_of_day(cfg["start"], region["tz"], cfg["day_parts"])
        shade[region["region"]] = color
        groups.setdefault((label, color), []).append((offset, f"{region['hub']} {clock(cfg['start'], region['tz'])}"))
    fig = Figure(figsize=(12, 6.3), dpi=cfg["dpi"])
    heading(
        fig,
        "Where it was day, evening and night when Outlook went down",
        f"Local time at {cfg['start']:%H:%M} UTC on Thu Nov 12, 2026, when Microsoft's alert fired. "
        "Dots are countries named in news reports.",
    )
    ax = fig.add_axes([0.01, 0.105, 0.98, 0.75])
    rings, colors = [], []
    for feature in frames["world"]:
        for ring in outer_rings(feature["geometry"]):
            rings.append(ring)
            colors.append(shade.get(feature["properties"]["region"], GRID))
    ax.add_collection(PolyCollection(rings, facecolors=colors, edgecolors="white", linewidths=0.4))
    countries = frames["countries"]
    peaks = countries["peak_reports"].fillna(0)
    sizes = 40 + 460 * (peaks / peaks.max()) ** 0.5
    ax.scatter(countries["lon"], countries["lat"], s=sizes, color=ORANGE, edgecolor="white", linewidth=1.5, zorder=3)
    for (_, row), size in zip(countries.iterrows(), sizes):
        text = row["country"]
        if pd.notna(row["spike_utc"]):
            text += f"\nspike {clock(row['spike_utc'], row['tz'])}"
        gap = 4 + (size ** 0.5) / 2
        dx, dy, ha, va = PLACES[cfg["label_side"].get(row["adm0_a3"], "right")]
        ax.annotate(text, (row["lon"], row["lat"]), xytext=(dx * gap, dy * gap), textcoords="offset points",
                    fontsize=8.5, color=INK, ha=ha, va=va, path_effects=HALO, zorder=4)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-57, 84)
    ax.set_aspect("equal")
    ax.axis("off")
    handles = []
    for (label, color), hubs in groups.items():
        names = ", ".join(name for _, name in sorted(hubs))
        handles.append(Patch(facecolor=color, label=f"{label.capitalize()}: {names}"))
    handles.append(Line2D([], [], marker="o", linestyle="", markerfacecolor=ORANGE, markeredgecolor="white",
                          markersize=10, label="Country named in news reports, bigger dot = more Downdetector reports"))
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.015, 0.012), ncol=2, fontsize=9.5,
               labelcolor=INK, handlelength=1.4, columnspacing=2.2)
    fig.savefig(path, dpi=cfg["dpi"])


def reports_timeline(frames, cfg, path):
    reports = frames["reports"]
    us = reports[(reports["scope"] == "US") & (reports["metric"] == "reports")]
    rate = reports[reports["metric"] == "reports_per_minute"]
    top_rate = rate.loc[rate["value"].idxmax()]
    peak = us.loc[us["value"].idxmax()]
    fig = Figure(figsize=(12, 6.4), dpi=cfg["dpi"])
    heading(
        fig,
        "US Outlook reports on Downdetector, Nov 12 to 13, 2026",
        "Snapshots quoted in live news coverage, times in UTC. Gray lines are steps from Microsoft's incident report.",
    )
    ax = fig.add_axes([0.065, 0.1, 0.915, 0.72])
    x = nums(us["time_utc"])
    ax.fill_between(x, us["value"], color=BLUE, alpha=0.1, linewidth=0)
    ax.plot(x, us["value"], color=BLUE, linewidth=2, marker="o", markersize=7, markeredgecolor="white",
            markeredgewidth=1.5, solid_joinstyle="round", solid_capstyle="round", zorder=3)
    ax.annotate(f"{peak['value']:,.0f} reports at {peak['time_utc']:%H:%M} UTC",
                (date2num(peak["time_utc"].to_pydatetime()), peak["value"]), xytext=(10, 0),
                textcoords="offset points", va="center", fontsize=10, color=INK, path_effects=HALO)
    top = 160000
    events = frames["timeline"][frames["timeline"]["chart_label"] != ""]
    for i, (_, event) in enumerate(events.iterrows()):
        spot = date2num(event["time_utc"].to_pydatetime())
        level = top * (0.985 if i % 2 == 0 else 0.93)
        ax.vlines(spot, 0, level, color=AXIS, linewidth=0.9, zorder=1)
        ax.text(spot, level, f" {event['chart_label']} {event['time_utc']:%H:%M}", fontsize=9, color=SOFT,
                va="top", ha="left", path_effects=HALO)
    ax.text(0.99, 0.6, f"Peak rate: {top_rate['value']:,.0f} reports a minute\nacross {top_rate['service']}\n"
            f"at {top_rate['time_utc']:%H:%M} UTC", transform=ax.transAxes, ha="right", va="top", fontsize=10,
            color=INK, linespacing=1.4)
    ax.set_ylim(0, top)
    ax.set_xlim(date2num(cfg["timeline"][0]), date2num(cfg["timeline"][1]))
    ax.yaxis.set_major_formatter(FuncFormatter(compact))
    ax.xaxis.set_major_locator(HourLocator(byhour=range(0, 24, 3), tz=timezone.utc))
    ax.xaxis.set_major_formatter(UTC_TICKS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(path, dpi=cfg["dpi"])


def workday_overlap(hours, cfg, path):
    week_start, week_end = cfg["week"]
    fig = Figure(figsize=(12, 6.6), dpi=cfg["dpi"])
    heading(
        fig,
        "Work hours lost in each region",
        "Each region's 9 to 5 workday on Thu Nov 12 and Fri Nov 13, drawn on UTC time. Riyadh's weekend is Friday and Saturday.",
    )
    ax = fig.add_axes([0.2, 0.1, 0.68, 0.67])
    count = len(hours)
    for i, (_, row) in enumerate(hours.iterrows()):
        y = count - 1 - i
        for opens, closes in cost.work_blocks(week_start, week_end, row["tz"], row["workweek"], cfg["workday"]):
            ax.barh(y, date2num(closes) - date2num(opens), left=date2num(opens), height=0.42, color=BLOCK, zorder=1)
            lost_from, lost_to = max(opens, cfg["start"]), min(closes, row["end"])
            if lost_to > lost_from:
                ax.barh(y, date2num(lost_to) - date2num(lost_from), left=date2num(lost_from), height=0.42,
                        color=ORANGE, zorder=2)
        ax.barh(y, date2num(row["end"]) - date2num(cfg["start"]), left=date2num(cfg["start"]), height=0.1,
                color=BLUE, zorder=3)
        ax.text(1.015, y, f"{row['hours_lost']:.1f} h lost", transform=ax.get_yaxis_transform(), va="center",
                fontsize=10, color=INK)
    ax.set_yticks(range(count))
    ax.set_yticklabels([f"{r['region']}\n{r['hub']}" for _, r in hours.iloc[::-1].iterrows()], fontsize=9.5,
                       color=INK)
    ax.set_xlim(date2num(week_start), date2num(week_end))
    ax.set_ylim(-0.6, count - 0.4)
    ax.xaxis.set_major_locator(HourLocator(byhour=range(0, 24, 6), tz=timezone.utc))
    ax.xaxis.set_major_formatter(UTC_TICKS)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    handles = [
        Patch(facecolor=BLOCK, label="Local workday"),
        Patch(facecolor=ORANGE, label="Work hours lost"),
        Line2D([], [], color=BLUE, linewidth=3, label="Outage still on in that region"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.012, 0.79), ncol=3, fontsize=9.5, labelcolor=INK,
               handlelength=1.4, columnspacing=2.2)
    fig.savefig(path, dpi=cfg["dpi"])


def estimate_rows(frames, cfg, result):
    published = cost.costs_usd(frames["costs"], cfg)
    rows = [("This project", result["low"], result["mid"], result["high"], BLUE, "D")]
    for measure, color in (("lost productivity", BLUE), ("insured losses", ORANGE)):
        part = published[(published["measure"] == measure) & (published["scope"] == "global")]
        part = part.assign(order=part["mid"].fillna((part["low"] + part["high"]) / 2))
        for _, row in part.sort_values("order", ascending=False).iterrows():
            rows.append((row["estimator"], row["low"], row["mid"], row["high"], color, "o"))
    for _, row in published[published["scope"] != "global"].iterrows():
        rows.append((f"{row['estimator']}, {row['scope']}", row["low"], row["mid"], row["high"], AQUA, "o"))
    return rows


def cost_estimates(frames, cfg, result, path):
    fig = Figure(figsize=(14, 7), dpi=cfg["dpi"])
    heading(
        fig,
        "How much money the outage cost",
        "No one measured the real loss. Dots are point estimates, lines are ranges, all in US dollars.",
    )
    left = fig.add_axes([0.165, 0.09, 0.3, 0.62])
    rows = estimate_rows(frames, cfg, result)
    count = len(rows)
    for i, (name, low, mid, high, color, marker) in enumerate(rows):
        y = count - 1 - i
        start = low if pd.notna(low) else mid
        if pd.notna(high):
            left.hlines(y, start, high, color=color, linewidth=2, zorder=2)
        if pd.notna(mid):
            left.scatter([mid], [y], s=70 if marker == "D" else 64, marker=marker, color=color, edgecolor="white",
                         linewidth=1.5, zorder=3)
        else:
            left.scatter([low, high], [y, y], s=36, color=color, edgecolor="white", linewidth=1.5, zorder=3)
        left.text(1.02, y, describe({"low": low, "mid": mid, "high": high}), transform=left.get_yaxis_transform(),
                  va="center", fontsize=9.5, color=INK, parse_math=False)
    left.set_yticks(range(count))
    left.set_yticklabels([r[0] for r in rows[::-1]], fontsize=9.5, color=INK)
    left.set_xscale("log")
    left.set_xlim(5e7, 6e10)
    left.xaxis.set_major_locator(FixedLocator([1e8, 1e9, 1e10]))
    left.xaxis.set_minor_locator(NullLocator())
    left.xaxis.set_major_formatter(FuncFormatter(lambda v, _: money(v)))
    left.set_ylim(-0.7, count - 0.3)
    left.grid(axis="x", color=GRID, linewidth=0.8)
    left.set_axisbelow(True)
    left.spines["left"].set_visible(False)
    right = fig.add_axes([0.8, 0.09, 0.14, 0.62])
    by_region = result["by_region"].sort_values("mid_loss")
    spots = list(range(len(by_region)))
    right.barh(spots, by_region["mid_loss"], height=0.5, color=BLUE)
    for y, value in zip(spots, by_region["mid_loss"]):
        right.text(value, y, f" {money(value)}", va="center", fontsize=9.5, color=INK, parse_math=False)
    right.set_yticks(spots)
    right.set_yticklabels(by_region["region"], fontsize=9.5, color=INK)
    right.set_xlim(0, by_region["mid_loss"].max() * 1.35)
    right.xaxis.set_major_locator(NullLocator())
    right.spines["bottom"].set_visible(False)
    fig.text(0.015, 0.74, "Published estimates and this project", fontsize=11, color=INK, va="bottom")
    fig.text(0.655, 0.74, f"This project's mid case by region, {money(result['mid'])} in total", fontsize=11,
             color=INK, va="bottom", parse_math=False)
    handles = [
        Line2D([], [], marker="o", linestyle="", color=BLUE, markersize=8, label="Lost productivity, whole world"),
        Line2D([], [], marker="o", linestyle="", color=ORANGE, markersize=8, label="Insured losses, whole world"),
        Line2D([], [], marker="o", linestyle="", color=AQUA, markersize=8, label="One country or sector"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.012, 0.8), ncol=3, fontsize=9.5, labelcolor=INK,
               handletextpad=0.4, columnspacing=2.2)
    fig.savefig(path, dpi=cfg["dpi"])


def build_all(frames, cfg, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    hours = cost.region_hours(frames["regions"], cfg)
    result = cost.estimate(hours, cfg)
    paths = [folder / name for name in NAMES]
    with matplotlib.rc_context(STYLE):
        spread_map(frames, cfg, paths[0])
        reports_timeline(frames, cfg, paths[1])
        workday_overlap(hours, cfg, paths[2])
        cost_estimates(frames, cfg, result, paths[3])
    return paths
