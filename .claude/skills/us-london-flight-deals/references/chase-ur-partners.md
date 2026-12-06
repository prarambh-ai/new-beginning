# Chase Ultimate Rewards — reference for US → London nonstops

All figures here are **indicative** (as last reviewed, late 2026) and must be
verified on the partner or Chase site before transferring. The machine-readable
copy used by `scripts/rank_offers.py` lives in the `PARTNERS` and `CARRIERS`
tables at the top of that script — keep the two in sync.

## Chase Travel (portal) redemption value

| Card | Base | Points Boost (select flights) | Legacy rate* |
|---|---|---|---|
| Sapphire Reserve | 1.0¢ | up to 2.0¢ | 1.5¢ |
| Sapphire Preferred | 1.0¢ | up to 1.5¢ | 1.25¢ |

\* Legacy rate applies only to points earned before the 2025 card changes, for
cardholders who had the card then, and only through the transition period
(Oct 2027). Points Boost is shown per itinerary inside Chase Travel; premium
cabins on select airlines are the most commonly boosted.

## Airline transfer partners (all 1:1, 1,000-point increments)

Aer Lingus AerClub (Avios), Air Canada Aeroplan, Air France-KLM Flying Blue,
British Airways Club (Avios), Emirates Skywards, Iberia Plus (Avios), JetBlue
TrueBlue, Singapore KrisFlyer, Southwest Rapid Rewards, United MileagePlus,
Virgin Atlantic Flying Club.

## Who flies US → London nonstop, and how to book it with Chase points

| Operating carrier | Book with (Chase partner) | Surcharges | Notes |
|---|---|---|---|
| British Airways (BA) | BA Avios, Iberia Avios, Aer Lingus Avios | High | Peak/off-peak pricing; compare taxes across the three Avios programs |
| Virgin Atlantic (VS) | Virgin Flying Club | Moderate–high | Frequent Chase→Virgin transfer bonuses |
| Delta (DL) | Virgin Flying Club, Flying Blue | Low–moderate | Delta One to LHR via Virgin is often good value |
| United (UA) | United MileagePlus, Aeroplan, Singapore KrisFlyer | Very low | Aeroplan adds a small partner booking fee |
| American (AA) | BA / Iberia / Aer Lingus Avios | Low–moderate | AA isn't a direct Chase partner; use Avios |
| JetBlue (B6) | JetBlue TrueBlue | None | Revenue-based points (~1.3–1.5¢); Mint business to LHR/LGW |
| Norse Atlantic (N0), others | Chase Travel only | n/a | No transfer partner |

## Indicative one-way award ranges, US → London (points)

| Program | Business | Premium Economy | Economy |
|---|---|---|---|
| BA / Iberia / Aer Lingus Avios | 50k–100k+ | 30k–60k | 13k–35k |
| Virgin Flying Club | 47.5k–100k+ | 27.5k–60k | 10k–35k |
| Aeroplan (partner flights) | 60k–90k | — (UA has no bookable PE on most partners) | 30k–45k |
| United MileagePlus (dynamic) | 60k–150k+ | 40k–90k | 20k–60k |
| Flying Blue (on Delta) | 60k–120k+ | 40k–70k | 20k–40k |
| Singapore KrisFlyer (on United) | 70k–100k | — | 35k–45k |

## Valuing a redemption

```
cpp = (cash_price_usd - award_taxes_usd) / points * 100
```

Rules of thumb: Business ≥ 2.0¢ is strong, ≥ 1.5¢ beats portal Boost on the
Preferred; anything under the card's best portal rate means book via Chase
Travel instead.
