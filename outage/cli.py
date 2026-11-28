import argparse
import sys

from . import charts, config, cost, data


def summary(frames, cfg):
    hours = cost.region_hours(frames["regions"], cfg)
    result = cost.estimate(hours, cfg)
    sla = cost.sla(cfg)
    reports = frames["reports"]
    us = reports[(reports["scope"] == "US") & (reports["metric"] == "reports")]
    peak = us.loc[us["value"].idxmax()]
    rate = reports[reports["metric"] == "reports_per_minute"]
    top_rate = rate.loc[rate["value"].idxmax()]
    minutes = int(sla["minutes"])
    lines = [
        f"Outage window: {cfg['start']:%Y-%m-%d %H:%M} to {cfg['end']:%Y-%m-%d %H:%M} UTC "
        f"({minutes // 60} h {minutes % 60} min)",
        f"Peak US Outlook reports: {peak['value']:,.0f} at {peak['time_utc']:%H:%M} UTC",
        f"Peak rate: {top_rate['value']:,.0f} reports a minute across {top_rate['service']} "
        f"at {top_rate['time_utc']:%H:%M} UTC",
        f"Timeline events: {len(frames['timeline'])}, countries named: {len(frames['countries'])}",
        "Work hours lost and GDP weight:",
    ]
    for _, row in result["by_region"].iterrows():
        lines.append(f"  {row['region']:<28}{row['hub']:<14}{row['hours_lost']:>5.2f} h  "
                     f"{row['weight']:>6.1%}  mid {charts.money(row['mid_loss'])}")
    lines.append(f"GDP weighted average: {result['average_hours']:.2f} h")
    lines.append("This project's estimate: " + ", ".join(f"{level} {charts.money(result[level])}" for level in cost.LEVELS))
    lines.append(f"SLA: a user cut off for the whole window has {sla['uptime']:.2f}% uptime, "
                 f"the {sla['credit']:.0f}% credit tier")
    for floor, percent, share in sla["shares"]:
        if share > 1:
            lines.append(f"  below {floor:g}% ({percent:.0f}% credit) can not be reached by this window alone")
        else:
            lines.append(f"  below {floor:g}% ({percent:.0f}% credit) needs {share:.1%} of a tenant's users cut off "
                         "for the whole window")
    lines.append("Published estimates in US dollars:")
    for _, row in cost.costs_usd(frames["costs"], cfg).iterrows():
        lines.append(f"  {row['estimator']:<25}{row['measure']:<19}{row['scope']:<19}{charts.describe(row)}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="outage", description="Study of the Nov 12-13, 2026 Microsoft Outlook outage")
    parser.add_argument("command", choices=["charts", "summary"])
    parser.add_argument("--config", default="config.toml")
    args = parser.parse_args(argv)
    try:
        cfg = config.load(args.config)
        frames = data.load_all(cfg["data"])
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if args.command == "charts":
        for path in charts.build_all(frames, cfg, cfg["charts"]):
            print(f"wrote {path}")
    else:
        print(summary(frames, cfg))
    return 0
