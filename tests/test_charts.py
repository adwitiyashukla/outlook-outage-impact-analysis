from pathlib import Path

from outage import charts, cli, config, data

ROOT = Path(__file__).resolve().parents[1]


def test_every_chart_is_written(tmp_path):
    cfg = config.load(ROOT / "config.toml")
    paths = charts.build_all(data.load_all(cfg["data"]), cfg, tmp_path)
    assert [p.name for p in paths] == charts.NAMES
    for path in paths:
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        assert path.stat().st_size > 20000


def test_summary_prints_the_key_numbers(capsys):
    assert cli.main(["summary", "--config", str(ROOT / "config.toml")]) == 0
    out = capsys.readouterr().out
    assert "23 h 50 min" in out
    assert "130,000 at 18:12 UTC" in out
    assert "50% credit tier" in out
    assert out.isascii()


def test_bad_config_path_exits_with_error(tmp_path, capsys):
    assert cli.main(["summary", "--config", str(tmp_path / "missing.toml")]) == 1
    assert "error" in capsys.readouterr().err
