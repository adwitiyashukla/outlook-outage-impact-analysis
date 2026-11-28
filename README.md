# outlook-outage-impact-analysis

A data study of the Microsoft Outlook outage on Nov 12 to 13, 2026. I wanted to understand what broke, how the outage moved around the world, and how much money it cost. All the data comes from Microsoft's own incident report and public news coverage, and every row in `data/` keeps the link it came from.

![Where it was day, evening and night when Outlook went down](charts/spread_map.png)

## What happened

Outlook was down for 23 hours 50 minutes, from 16:20 UTC on Thursday Nov 12 to 16:10 UTC on Friday Nov 13. Exchange Online was the main service that failed, and 13 other Microsoft 365 services that depend on it were hit too, including Teams, Copilot, SharePoint and OneDrive. Microsoft's preliminary incident report from Nov 15 blames three problems that hit at the same time.

1. A bug came in with a fix Microsoft started rolling out to its Microsoft 365 networking gateway servers in July 2026. It sat quietly for more than three months and the lab load tests did not catch it.
2. At 01:07 UTC, about 15 hours before the outage, Teams failed over onto the same gateway that Exchange Online uses, which added load.
3. Nearly 14% of the gateway capacity was already out because of an unrelated issue from the day before.

The extra traffic overloaded the servers that were left, the bug spread across the whole fleet in under two hours, and at the worst point more than 80% of the gateway servers stopped responding. Restarts and traffic changes during the night kept failing. The fix that worked was an update that put the old code back, and it started going out at 07:20 UTC on Friday. Microsoft said it was not a cyberattack and that delayed emails were queued, not lost.

## How big it was

| What | Number | Source |
|---|---|---|
| Time Microsoft counts as impact | 23 h 50 min | [Microsoft PIR](https://next.ink/wp-content/uploads/2026/11/PostIncidentReport.pdf) |
| Gateway servers not responding at the worst point | more than 80% | [Microsoft PIR](https://next.ink/wp-content/uploads/2026/11/PostIncidentReport.pdf) |
| Peak US Outlook reports on Downdetector | 130,000 at 18:12 UTC | [WindowsForum](https://windowsforum.com/news/exchange-online-outage-failed-health-checks-and-how-to-track-ex1550543.452127/) |
| Peak report rate, five Microsoft services together | 19,650 a minute at 18:25 UTC, against under 15 on a normal Thursday | [Business Today](https://www.businesstoday.in/technology/story/microsoft-365-disruption-hits-74-countries-outlook-teams-and-copilot-knocked-offline-567213-2026-11-13) |
| Countries and territories with reports | 74, within about an hour | [Business Today](https://www.businesstoday.in/technology/story/microsoft-365-disruption-hits-74-countries-outlook-teams-and-copilot-knocked-offline-567213-2026-11-13) |
| Downdetector reports worldwide | more than 7.4 million | [Digital Trends](https://digitaltrends.com/computing/microsoft-365-outage-resolved) |
| Microsoft 365 paid seats | over 450 million (Jan 2026) | [SBS](https://www.sbs.com.au/news/article/20-000-complaints-per-minute-how-was-the-microsoft-outage-fixed/ts19if5en) |

Downdetector numbers are reports people sent in, not a count of the people affected. Microsoft never said how many users were hit.

## How the outage moved

The map at the top shows the local time when Microsoft's alert fired at 16:20 UTC. It was late morning in New York, evening in Europe, Africa and India, and past 1 am in Tokyo. Reports still jumped tenfold in the UK at 17:43, in India at 23:21 local time and in New Zealand at 06:55 Friday morning, which is within half an hour of the US reports taking off at 17:25 UTC.

The dots are the 13 countries where news reports named a specific impact. A few examples are Immigration New Zealand pausing all visa processing, Japan's Ministry of Finance not getting emails, a Toronto hospital network declaring a code grey, and a firm in Taiwan going back to fax machines to confirm trades.

## Outlook reports over time

![US Outlook reports on Downdetector](charts/reports_timeline.png)

US reports went from 2,400 to 130,000 in 22 minutes, between 17:50 and 18:12 UTC. They dropped slowly after that, but the restarts and health check changes during the night did not hold. The fix that worked only started at 07:20 UTC on Friday, and the counts quoted in the news were down to about 1,200 by 21:16 UTC on Friday. The points are snapshots that live blogs quoted, so the line between two points is just a straight join.

## Who lost the most work time

![Work hours lost in each region](charts/workday_overlap.png)

For each region I took one hub city, its time zone and its 9 to 5 workday, and counted the hours that overlapped the outage. Microsoft only gave its own recovery times for Asia Pacific (11:00 UTC) and Europe (11:35 UTC), so the other regions run until the global end at 16:10 UTC.

| Region | Hub | Work hours lost |
|---|---|---|
| North America | New York | 7.8 |
| Latin America & Caribbean | Sao Paulo | 7.8 |
| Europe & Central Asia | Berlin | 3.6 |
| Middle East & North Africa | Riyadh | 0.0 |
| Sub-Saharan Africa | Johannesburg | 8.0 |
| South Asia | Delhi | 7.5 |
| East Asia & Pacific | Tokyo | 8.0 |

The surprise for me was Europe. The outage started after 5 pm there and Europe was healthy again by 11:35 UTC on Friday, so Berlin lost about half a day. Asia Pacific had the worst timing because the outage covered its whole Friday. Riyadh lost nothing because Friday is the weekend in Saudi Arabia.

## How much money it cost

![How much money the outage cost](charts/cost_estimates.png)

Nobody measured the real loss, so this part compares estimates. For lost productivity, Anderson Economic Group said $7B, TalkEsport said $9B (anywhere from $2B to $27B) and Kovrr said $16B. Insurance numbers are much smaller, from about $100M (CyberCube) to $700M (Kovrr), since most of the loss was [short delays in work](https://www.insurancebusinessmag.com/us/news/cyber/microsoft-365-outage-loss-estimates-range-from-minimal-to-700-million-597443.aspx).

I also made my own low, mid and high estimate in `outage/cost.py`.

```
lost money = paid seats x users blocked x work hours lost x work lost while down x hourly labor cost
```

| Input | Low | Mid | High | Where it comes from |
|---|---|---|---|---|
| Paid seats | 450M | 450M | 450M | SBS, from Microsoft's Jan 2026 reporting |
| Users blocked | 50% | 70% | 90% | Microsoft's report says most users could not reach their mailbox |
| Work hours lost | 6.40 | 6.40 | 6.40 | the workday chart, averaged with each region's share of world GDP (World Bank 2024) |
| Work lost while email is down | 10% | 20% | 30% | my assumption |
| Hourly labor cost | $20 | $30 | $40 | my assumption |
| Result | $2.9B | $12.1B | $31.1B | |

GDP share is a rough stand-in for where Microsoft 365 users are. The mid case of $12.1B lands between the Anderson Economic Group and Kovrr numbers. Split by region, East Asia & Pacific ($4.4B) and North America ($4.2B) lost the most. Every input is in `config.toml`, so it is easy to try other values.

Microsoft also owes service credits. Exchange Online has a [99.9% monthly uptime SLA](https://learn.microsoft.com/training/modules/describe-support-offerings-for-microsoft-365-services/3-explain-service-level-agreements). A user who was cut off for the full 23 h 50 min gets 96.69% for November, which is the 50% credit tier. A company drops below 99% once 30.2% of its users were cut off for the whole window, and the 100% tier (below 95%) can not be reached by this outage alone. The credits are [not automatic](https://www.inc.com/liyana-illyas/microsoft-outlook-outage-could-qualify-business-50-percent-credit/91436775), an admin has to file a claim.

## Run it

Needs Python 3.11 or newer. On Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[test]"
outage summary
outage charts
pytest
```

On macOS or Linux, activate with `source .venv/bin/activate` instead. `outage summary` prints every number used in this README. `outage charts` redraws the four PNGs in `charts/`. The outage window, workday hours, cost inputs, map colors and map label spots all live in `config.toml`, and the config is checked when it loads.

## Data

| File | What is in it | Rows |
|---|---|---|
| `data/timeline.csv` | Microsoft's incident steps and status posts, in UTC | 44 |
| `data/reports.csv` | Downdetector counts quoted in news coverage | 26 |
| `data/countries.csv` | countries named in news reports and what happened there | 13 |
| `data/regions.csv` | 7 World Bank regions with a hub city, time zone, workweek, recovery time and 2024 GDP | 7 |
| `data/costs.csv` | published money estimates | 8 |
| `data/world.geojson` | country shapes from Natural Earth | 176 |

## Layout

```
config.toml    settings for the model and the charts
data/          the five CSVs and the map shapes
outage/        config.py, data.py, cost.py, charts.py, cli.py
tests/         pytest tests
charts/        the four PNGs in this README
```

## Sources

- Microsoft, [Preliminary Post Incident Report for Microsoft 365](https://next.ink/wp-content/uploads/2026/11/PostIncidentReport.pdf), incidents EX1550543 and MO1550821, Nov 15, 2026
- Downdetector numbers as quoted by [Business Today](https://www.businesstoday.in/technology/story/microsoft-365-disruption-hits-74-countries-outlook-teams-and-copilot-knocked-offline-567213-2026-11-13), [WindowsForum](https://windowsforum.com/news/exchange-online-outage-failed-health-checks-and-how-to-track-ex1550543.452127/), [Tom's Guide](https://www.tomsguide.com/news/live/microsoft-outlook-down-live-updates-outage-11-12-26) and [YourStory](https://yourstory.com/2026/11/one-outage-millions-affected-what-went-wrong-at-microsoft)
- Cost estimates from [Security Magazine](https://www.securitymagazine.com/articles/102736-microsoft-outage-could-lead-to-7b-in-losses), [Economie Matin](https://www.economiematin.fr/?p=241936), [TalkEsport](https://www.talkesport.com/editorials/microsoft-365-outage-cost-9-billion-who-paid/), [Archyde](https://www.archyde.com/microsoft-outage-disrupts-services-in-74-countries/), [Insurance Business](https://www.insurancebusinessmag.com/us/news/cyber/microsoft-365-outage-loss-estimates-range-from-minimal-to-700-million-597443.aspx), [FourWeekMBA](https://fourweekmba.com/ai-microsoft-365-outage-explained-cause-cost-and-7-numbers/), [YourLifeChoices](https://www.yourlifechoices.com.au/finance/10b-lost-microsoft-outage-exposes-a-worrying-global-weakness/) and [Communications Today](https://www.communicationstoday.co.in/?p=428818)
- GDP from the [World Bank API](https://api.worldbank.org/v2/country/NAC;LCN;ECS;MEA;SSF;SAS;EAS;WLD/indicator/NY.GDP.MKTP.CD?format=json&date=2024&per_page=50), and the AUD to USD rate (0.6775 on Nov 13, 2026) from [FRED](https://fred.stlouisfed.org/series/DEXUSAL)
- Map shapes from [Natural Earth](https://github.com/nvkelso/natural-earth-vector), public domain

## License

MIT
