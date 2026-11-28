from pathlib import Path

import pytest

from outage import config, cost, data

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def cfg():
    return config.load(ROOT / "config.toml")


@pytest.fixture(scope="module")
def hours(cfg):
    return cost.region_hours(data.regions(cfg["data"]), cfg)


def lost(hours, hub):
    return hours.set_index("hub").loc[hub, "hours_lost"]


def test_new_york_loses_thursday_afternoon_and_friday_morning(hours):
    assert lost(hours, "New York") == pytest.approx(5 + 40 / 60 + 2 + 10 / 60)


def test_berlin_only_loses_friday_morning(hours):
    assert lost(hours, "Berlin") == pytest.approx(3 + 35 / 60)


def test_riyadh_loses_nothing_because_friday_is_weekend(hours):
    assert lost(hours, "Riyadh") == 0


def test_asia_pacific_loses_its_friday(hours):
    assert lost(hours, "Tokyo") == pytest.approx(8)
    assert lost(hours, "Delhi") == pytest.approx(7.5)


def test_weights_add_up(hours):
    assert hours["weight"].sum() == pytest.approx(1)


def test_estimate_is_ordered_and_splits_by_region(cfg, hours):
    result = cost.estimate(hours, cfg)
    assert result["low"] < result["mid"] < result["high"]
    assert result["by_region"]["mid_loss"].sum() == pytest.approx(result["mid"])


def test_sla_tier_for_the_outage_window(cfg):
    result = cost.sla(cfg)
    assert result["minutes"] == 1430
    assert result["uptime"] == pytest.approx(96.69, abs=0.01)
    assert result["credit"] == 50
    assert result["shares"][1][2] == pytest.approx(0.302, abs=0.001)


def test_aud_estimate_is_converted(cfg):
    converted = cost.costs_usd(data.costs(cfg["data"]), cfg).set_index("estimator")
    assert converted.loc["AMP", "mid"] == pytest.approx(930e6 * 0.6775)


@pytest.mark.parametrize("old, new, message", [
    ("blocked_share = [0.5, 0.7, 0.9]", "blocked_share = [0.5, 0.7, 1.5]", "blocked_share"),
    ("hourly_cost_usd = [20.0, 30.0, 40.0]", "hourly_cost_usd = [40.0, 30.0, 20.0]", "hourly_cost_usd"),
    ('end_utc = "2026-11-13T16:10:00Z"', 'end_utc = "2026-11-12T10:00:00Z"', "outage start"),
    ("start_hour = 9", "start_hour = 18", "workday"),
    ("dpi = 160", "dpi = 20", "dpi"),
    ('"#2370cd"', '"blue"', "hex"),
])
def test_bad_config_is_rejected(tmp_path, old, new, message):
    text = (ROOT / "config.toml").read_text()
    assert old in text
    (tmp_path / "config.toml").write_text(text.replace(old, new))
    with pytest.raises(ValueError, match=message):
        config.load(tmp_path / "config.toml")
