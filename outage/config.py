import re
import tomllib
from datetime import datetime
from pathlib import Path

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
SIDES = {"left", "right", "above", "below"}


def utc(text):
    value = datetime.fromisoformat(text)
    if value.tzinfo is None or value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{text} is not a UTC time")
    return value


def positive(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ValueError(f"{name} must be a number above zero")
    return value


def triple(name, values, top=None):
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError(f"{name} needs three values: low, mid and high")
    low, mid, high = (positive(name, v) for v in values)
    if not low <= mid <= high:
        raise ValueError(f"{name} must go low <= mid <= high")
    if top is not None and high > top:
        raise ValueError(f"{name} can not go above {top}")
    return [float(low), float(mid), float(high)]


def window(name, start_text, end_text):
    start, end = utc(start_text), utc(end_text)
    if start >= end:
        raise ValueError(f"{name} start must be before its end")
    return start, end


def check_tiers(tiers):
    if not tiers or any(len(t) != 2 for t in tiers):
        raise ValueError("sla tiers must be [uptime, credit] pairs")
    floors = [t[0] for t in tiers]
    credits = [t[1] for t in tiers]
    if floors != sorted(floors, reverse=True) or len(set(floors)) != len(floors):
        raise ValueError("sla uptime floors must go from high to low")
    if credits != sorted(credits) or len(set(credits)) != len(credits):
        raise ValueError("sla credits must grow as uptime drops")
    if not all(0 < f <= 100 for f in floors) or not all(0 < c <= 100 for c in credits):
        raise ValueError("sla numbers must be percentages between 0 and 100")
    return [(float(f), float(c)) for f, c in tiers]


def check_day_parts(parts):
    if not parts or any(len(p) != 3 for p in parts):
        raise ValueError("map day_parts must be [label, start hour, color] lists")
    hours = [p[1] for p in parts]
    if not parts or hours[0] != 0 or hours != sorted(hours) or len(set(hours)) != len(hours):
        raise ValueError("map day_parts must start at hour 0 and go up")
    if hours[-1] >= 24:
        raise ValueError("map day_parts hours must stay below 24")
    for label, hour, color in parts:
        if not HEX.match(color):
            raise ValueError(f"map color {color} is not a #rrggbb hex color")
    return [(label, hour, color) for label, hour, color in parts]


def validate(raw, base):
    cfg = {"data": base / raw["paths"]["data"], "charts": base / raw["paths"]["charts"]}
    cfg["start"], cfg["end"] = window("outage", raw["outage"]["start_utc"], raw["outage"]["end_utc"])
    start_hour, end_hour = raw["workday"]["start_hour"], raw["workday"]["end_hour"]
    if not 0 <= start_hour < end_hour <= 24:
        raise ValueError("workday hours must sit inside 0 to 24 with start before end")
    cfg["workday"] = (start_hour, end_hour)
    model = raw["model"]
    cfg["seats"] = int(positive("paid_seats", model["paid_seats"]))
    cfg["blocked"] = triple("blocked_share", model["blocked_share"], 1)
    cfg["hit"] = triple("productivity_hit", model["productivity_hit"], 1)
    cfg["wage"] = triple("hourly_cost_usd", model["hourly_cost_usd"])
    cfg["aud_usd"] = float(positive("aud_usd", model["aud_usd"]))
    cfg["month_minutes"] = float(positive("month_minutes", raw["sla"]["month_minutes"]))
    cfg["tiers"] = check_tiers(raw["sla"]["tiers"])
    cfg["day_parts"] = check_day_parts(raw["map"]["day_parts"])
    sides = raw["map"]["label_side"]
    if not isinstance(sides, dict) or not set(sides.values()) <= SIDES:
        raise ValueError(f"map label_side values must be one of {sorted(SIDES)}")
    cfg["label_side"] = dict(sides)
    charts = raw["charts"]
    if not isinstance(charts["dpi"], int) or charts["dpi"] < 72:
        raise ValueError("charts dpi must be a whole number of at least 72")
    cfg["dpi"] = charts["dpi"]
    cfg["timeline"] = window("timeline", charts["timeline_start_utc"], charts["timeline_end_utc"])
    cfg["week"] = window("week", charts["week_start_utc"], charts["week_end_utc"])
    return cfg


def load(path="config.toml"):
    path = Path(path)
    with path.open("rb") as f:
        raw = tomllib.load(f)
    try:
        return validate(raw, path.resolve().parent)
    except KeyError as missing:
        raise ValueError(f"config.toml is missing {missing}") from None
