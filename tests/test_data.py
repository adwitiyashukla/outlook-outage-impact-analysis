from pathlib import Path

import pytest

from outage import config, data

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def frames():
    return data.load_all(config.load(ROOT / "config.toml")["data"])


def test_every_table_loads(frames):
    assert len(frames["timeline"]) >= 40
    assert len(frames["reports"]) >= 20
    assert len(frames["countries"]) >= 10
    assert len(frames["regions"]) == 7
    assert len(frames["costs"]) >= 5


def test_data_files_are_plain_ascii():
    for path in sorted((ROOT / "data").iterdir()):
        assert path.read_bytes().isascii(), path.name


def test_regions_match_the_map(frames):
    on_map = {feature["properties"]["region"] for feature in frames["world"]}
    assert set(frames["regions"]["region"]) == on_map


def test_countries_are_on_the_map(frames):
    on_map = {feature["properties"]["adm0_a3"] for feature in frames["world"]}
    assert set(frames["countries"]["adm0_a3"]) - on_map <= {"SGP"}


def test_local_spike_times_become_utc(frames):
    spikes = frames["countries"].set_index("adm0_a3")["spike_utc"]
    assert f"{spikes['USA']:%d %H:%M}" == "12 17:25"
    assert f"{spikes['GBR']:%d %H:%M}" == "12 17:43"
    assert f"{spikes['IND']:%d %H:%M}" == "12 17:51"
    assert f"{spikes['NZL']:%d %H:%M}" == "12 17:55"


def test_timeline_is_sorted_and_labeled(frames):
    timeline = frames["timeline"]
    assert timeline["time_utc"].is_monotonic_increasing
    assert (timeline["chart_label"] != "").sum() == 5


def test_missing_column_is_caught(tmp_path):
    (tmp_path / "costs.csv").write_text("estimator,mid\nAEG,1\n")
    with pytest.raises(ValueError, match="missing columns"):
        data.costs(tmp_path)


def test_row_without_https_source_is_caught(tmp_path):
    lines = (ROOT / "data" / "costs.csv").read_text().splitlines()
    lines[1] = lines[1].replace("https://", "http://")
    (tmp_path / "costs.csv").write_text("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="https"):
        data.costs(tmp_path)


def test_count_without_source_is_caught(tmp_path):
    lines = (ROOT / "data" / "countries.csv").read_text().splitlines()
    lines[2] = lines[2].replace("20000,https://cfjctoday.com/?p=1137794", "20000,")
    (tmp_path / "countries.csv").write_text("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="without a source"):
        data.countries(tmp_path)
