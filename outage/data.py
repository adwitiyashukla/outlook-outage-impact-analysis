import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

COLUMNS = {
    "timeline": ["time_utc", "source", "event", "chart_label", "source_url"],
    "reports": ["time_utc", "scope", "service", "metric", "value", "source_url"],
    "countries": [
        "country", "adm0_a3", "tz", "lat", "lon", "spike_local", "spike_source_url",
        "peak_reports", "peak_source_url", "impact", "impact_source_url",
    ],
    "regions": [
        "region", "wb_code", "hub", "tz", "workweek", "recovered_utc", "recovery_note",
        "recovery_source_url", "gdp_usd_2024", "gdp_source_url",
    ],
    "costs": ["estimator", "measure", "scope", "low", "mid", "high", "currency", "source_url"],
}
SOURCES = {
    "timeline": ["source_url"],
    "reports": ["source_url"],
    "countries": ["impact_source_url"],
    "regions": ["recovery_source_url", "gdp_source_url"],
    "costs": ["source_url"],
}
WORKWEEKS = {"Mon-Fri", "Sun-Thu"}
CURRENCIES = {"USD", "AUD"}


def linked(column):
    return column.fillna("").astype(str).str.startswith("https://")


def read(folder, name):
    path = Path(folder) / f"{name}.csv"
    frame = pd.read_csv(path)
    missing = [c for c in COLUMNS[name] if c not in frame.columns]
    if missing:
        raise ValueError(f"{path.name} is missing columns: {', '.join(missing)}")
    for column in SOURCES[name]:
        if not linked(frame[column]).all():
            raise ValueError(f"{path.name} has a row without an https link in {column}")
    return frame


def timeline(folder):
    frame = read(folder, "timeline")
    frame["time_utc"] = pd.to_datetime(frame["time_utc"], utc=True)
    frame["chart_label"] = frame["chart_label"].fillna("").astype(str)
    return frame.sort_values("time_utc", ignore_index=True)


def reports(folder):
    frame = read(folder, "reports")
    frame["time_utc"] = pd.to_datetime(frame["time_utc"], utc=True)
    if (frame["value"] <= 0).any():
        raise ValueError("reports.csv has a count that is not above zero")
    return frame.sort_values("time_utc", ignore_index=True)


def to_utc(local_text, tz):
    local = datetime.fromisoformat(local_text).replace(tzinfo=ZoneInfo(tz))
    return local.astimezone(timezone.utc)


def countries(folder):
    frame = read(folder, "countries")
    has_spike = frame["spike_local"].notna()
    if not linked(frame.loc[has_spike, "spike_source_url"]).all():
        raise ValueError("countries.csv has a spike time without a source")
    has_peak = frame["peak_reports"].notna()
    if not linked(frame.loc[has_peak, "peak_source_url"]).all():
        raise ValueError("countries.csv has a report count without a source")
    spikes = [
        to_utc(text, tz) if isinstance(text, str) else pd.NaT
        for text, tz in zip(frame["spike_local"], frame["tz"])
    ]
    frame["spike_utc"] = pd.to_datetime(pd.Series(spikes, dtype="object"), utc=True)
    return frame


def regions(folder):
    frame = read(folder, "regions")
    frame["recovered_utc"] = pd.to_datetime(frame["recovered_utc"], utc=True)
    unknown = sorted(set(frame["workweek"]) - WORKWEEKS)
    if unknown:
        raise ValueError(f"regions.csv has unknown workweek values: {unknown}")
    if (frame["gdp_usd_2024"] <= 0).any():
        raise ValueError("regions.csv has a GDP that is not above zero")
    return frame


def costs(folder):
    frame = read(folder, "costs")
    unknown = sorted(set(frame["currency"]) - CURRENCIES)
    if unknown:
        raise ValueError(f"costs.csv has unknown currencies: {unknown}")
    if not (frame["mid"].notna() | frame["high"].notna()).all():
        raise ValueError("every row in costs.csv needs a mid or a high value")
    return frame


def world(folder):
    with open(Path(folder) / "world.geojson", encoding="ascii") as f:
        return json.load(f)["features"]


def load_all(folder):
    return {
        "timeline": timeline(folder),
        "reports": reports(folder),
        "countries": countries(folder),
        "regions": regions(folder),
        "costs": costs(folder),
        "world": world(folder),
    }
