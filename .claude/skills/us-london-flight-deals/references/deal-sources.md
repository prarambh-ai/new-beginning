# Web deal sources and search methods for US → London business class

Used by SKILL.md step 1b (web deal sweep), step 2b (flexible-date sweep) and the
watch mode. Treat everything found on the web as a lead to verify, never as a
bookable price: only an MCP flight tool result or the airline's own checkout
confirms a fare.

## 1. Query templates (WebSearch)

Fill in `{ORIG}`, `{city}`, `{month}`, `{year}`. Send them in one turn. Use
`extended` mode for fare and award queries, since they're time-sensitive.

| Purpose | Query |
|---|---|
| Airline sales | `British Airways Club World sale {year} United States London` |
| | `American Airlines Flagship Business sale London {year}` |
| | `Virgin Atlantic Upper Class sale {year} US London` |
| | `Delta One sale London Heathrow {year}` / `United Polaris sale London {year}` |
| Route deals | `{city} {ORIG} London Heathrow business class deal {month} {year}` |
| | `business class sale US to London {year} fares` |
| Mistake fares / fare filings | `London business class mistake fare {year}` / `{ORIG} London business class fare filing` |
| Award space | `business class award availability {ORIG} LHR Avios American Airlines {year}` |
| | `Virgin Atlantic Upper Class reward seat availability {ORIG} London {year}` |
| Chase levers | `Chase Ultimate Rewards transfer bonus {month} {year}` |
| | `Chase Points Boost business class London` |

## 2. Where the good leads come from

| Kind | Sources (as they appear in search results) | What to take from them |
|---|---|---|
| Airline sale pages | ba.com/en-us/offers/sale, aa.com deals pages, virginatlantic.com offers, BA media centre press releases | Sale fares and **travel windows**. A summer sale only helps if the user's dates fall inside the window. |
| Award-space trackers | AwardTool, seats.aero, point.me, Roame, AwardTravelFinder | Which programs show space on the route, the **lowest points + taxes**, how many dates were seen, release windows |
| Transfer-bonus trackers | Thrifty Traveler, AwardWallet, Doctor of Credit, The Points Guy, One Mile at a Time, Upgraded Points | Live Chase bonuses and **end dates** |
| Deal blogs | The Points Guy deal alerts, Thrifty Traveler, Mighty Travels, Frequent Miler | Fare-sale and mistake-fare alerts. Mighty Travels-style "fare filing" posts are often not ticketable; verify at checkout. |
| Fare benchmarks | Kayak / Momondo route pages, Google Flights route pages, Simple Flying cost articles | Typical prices, cheapest months. **Not** sale prices. |
| Consolidators / "unpublished fare" sites | businessclass.com, bestbusinessclass.com, ceoflights, biirdee, businessclassconsolidator | Advertised "from" prices are bait-like and unverifiable; mention them only as unverified, never recommend. |

Network note: cloud sessions need these hosts on the environment's allowlist.
The personal environment "new-beginning (award travel sites)" allows AwardTool,
seats.aero, point.me, Roame, AwardTravelFinder, the points blogs, and the BA, AA
and Virgin Atlantic sites. flightpoints.com and aa.com still answer 403 from their own
bot protection (Cloudflare / Akamai), which no allowlist fixes. If a fetch fails,
work from search snippets and say so; don't keep retrying the same host.

AwardTool route pages (`awardtool.com/award-flights/<from-slug>-<iata>-to-<to-slug>-<iata>/business-class`)
read fine with `curl` + HTML-to-text. Pull the "Compare programs" table and the
month-by-month table ("A record, not a forecast"). Columns run from the current
month forward.

## 3. Flexible-date sweep (step 2b)

Business fares on the same flights can differ by hundreds of dollars between
nearby days. With any MCP flight tool:

1. Keep the user's dates as the baseline.
2. Query departure −3, +3 (and −1, +1 if time allows) with the return fixed, then
   return −3, +3 with the departure fixed. Use `limit=1` (cheapest only) to keep
   results small.
3. Also price the **one-way** legs. If two one-ways beat the round trip,
   suggest mixing (e.g. cash one way + award the other).
4. Report only date pairs that beat the baseline, with the saving.

Observed 2026-12-08 (Expedia, DFW⇄LHR business, 2 adults, round trip):

| Dates | Total for 2 | vs. Jul 26–Aug 4 |
|---|---|---|
| Jul 26 – Aug 4 | $12,326.98 | baseline |
| Jul 23 – Aug 4 | $12,326.98 | same |
| Jul 29 – Aug 4 | $15,026.98 | +$2,700 |
| Jul 26 – Aug 1 | $15,526.98 | +$3,200 |
| Jul 26 – Aug 7 | $12,826.98 | +$500 |

Of that total, $7,166.98 is taxes and carrier fees, the same on every date; only
the base fare moves. Same week in June (Jun 26 – Aug 4) was $12,826.98, and a
one-way Jun 26 alone was $9,777, so a round trip beats two one-ways here.

### Split-ticket check (points one way, cash the other)

When the points balance can't cover the round trip, price **each one-way in
cash** and compare against `round trip − one-way`. Put the points on the leg
whose cash one-way costs the most per point saved, usually the US → London leg,
because award taxes are lower departing the US.

Observed 2026-12-08 for Jul 26 – Aug 4, 2 adults: round trip $12,326.98. One-way
Jul 26 out $8,777.00; one-way Aug 4 back $6,375.78 (Business Saver). AwardTool
showed BA/Qatar Avios at 99,000 per person one-way for July 2027 and 110,000 for
August. Outbound on Avios (2 × 99,000 = 198,000) plus cash home ($6,375.78)
replaces $5,951 of the round trip, about 3¢ per point before award taxes, and
fits a 300k balance.

## 4. Timing rules for future searches (watch mode)

| Event | When | Why it matters |
|---|---|---|
| American / BA award calendars open | ~331 days (AA) / ~355 days (BA) before departure | First shot at saver business seats for 2 |
| BA summer sale (US) | Usually late Feb – early Mar; past ones covered Jul travel | Club World round trips have been ~$3,400–$4,100 NYC–LON in sales |
| BA winter / Travel Tuesday sale | Early December | Covers Jan–Mar travel only |
| Chase transfer bonuses | Change monthly; often 30–40% to Virgin or Avios | Check before every transfer |
| Close-in AA award releases | Weeks to days before departure | AA often opens business saver space late |

## 5. Programs that price this route but are not Chase partners

Award trackers often show the **cheapest** DFW–LHR business awards in programs
Chase can't transfer to: Alaska Atmos (about 55k + ~$26) and AAdvantage (about
57.5k + ~$19) one-way, observed on AwardTool in Dec 2026. Chase's path is Avios,
which AwardTool showed at about 85k + ~$1,558 in taxes. Say this plainly, so the
user knows a cheaper award exists if they hold those currencies (e.g. Bilt →
Alaska, Citi → AAdvantage). Check current partner lists; they change.
