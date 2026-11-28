from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

WORKDAYS = {"Mon-Fri": {0, 1, 2, 3, 4}, "Sun-Thu": {6, 0, 1, 2, 3}}
LEVELS = ("low", "mid", "high")


def work_blocks(start, end, tz, workweek, workday):
    zone = ZoneInfo(tz)
    day = start.astimezone(zone).date() - timedelta(days=1)
    last = end.astimezone(zone).date() + timedelta(days=1)
    blocks = []
    while day <= last:
        if day.weekday() in WORKDAYS[workweek]:
            opens = datetime.combine(day, time(), zone) + timedelta(hours=workday[0])
            closes = opens + timedelta(hours=workday[1] - workday[0])
            if closes > start and opens < end:
                blocks.append((opens, closes))
        day += timedelta(days=1)
    return blocks


def overlap_hours(blocks, start, end):
    seconds = 0.0
    for opens, closes in blocks:
        seconds += max((min(closes, end) - max(opens, start)).total_seconds(), 0.0)
    return seconds / 3600


def region_hours(regions, cfg):
    rows = []
    for _, region in regions.iterrows():
        end = min(region["recovered_utc"].to_pydatetime(), cfg["end"])
        blocks = work_blocks(cfg["start"], end, region["tz"], region["workweek"], cfg["workday"])
        rows.append({
            "region": region["region"],
            "hub": region["hub"],
            "tz": region["tz"],
            "workweek": region["workweek"],
            "end": end,
            "hours_lost": overlap_hours(blocks, cfg["start"], end),
            "gdp": region["gdp_usd_2024"],
        })
    frame = pd.DataFrame(rows)
    frame["weight"] = frame["gdp"] / frame["gdp"].sum()
    return frame


def estimate(hours, cfg):
    average = float((hours["hours_lost"] * hours["weight"]).sum())
    result = {"average_hours": average}
    for i, level in enumerate(LEVELS):
        result[level] = cfg["seats"] * cfg["blocked"][i] * average * cfg["hit"][i] * cfg["wage"][i]
    mid_rate = cfg["seats"] * cfg["blocked"][1] * cfg["hit"][1] * cfg["wage"][1]
    result["by_region"] = hours.assign(mid_loss=mid_rate * hours["weight"] * hours["hours_lost"])
    return result


def sla(cfg):
    minutes = (cfg["end"] - cfg["start"]).total_seconds() / 60
    month = cfg["month_minutes"]
    uptime = 100 * (month - minutes) / month
    credit = 0.0
    for floor, percent in cfg["tiers"]:
        if uptime < floor:
            credit = percent
    shares = [(floor, percent, (100 - floor) / 100 * month / minutes) for floor, percent in cfg["tiers"]]
    return {"minutes": minutes, "uptime": uptime, "credit": credit, "shares": shares}


def costs_usd(costs, cfg):
    rate = costs["currency"].map({"USD": 1.0, "AUD": cfg["aud_usd"]})
    frame = costs.copy()
    for column in LEVELS:
        frame[column] = frame[column] * rate
    return frame
