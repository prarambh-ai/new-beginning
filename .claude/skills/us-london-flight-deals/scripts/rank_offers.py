#!/usr/bin/env python3
"""Rank nonstop US -> London flight offers by cabin tier and price them in
Chase Sapphire (Ultimate Rewards) points.

Input: a JSON array of normalized offers (see SKILL.md, step 2).
Output: a Markdown report on stdout (or JSON with --json).

Tier order is fixed: Business/First > Premium Economy > Economy. Tiers are never
mixed; inside a tier offers are sorted by the cheapest Chase-points path, then
by cash price.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

LONDON = {"LHR", "LGW", "STN", "LTN", "LCY", "SEN"}

# Major US gateways. Anything else with a US-looking code can be added via --us-airports.
US_AIRPORTS = {
    "ATL", "AUS", "BNA", "BOS", "BWI", "CHS", "CLT", "DEN", "DFW", "DTW", "EWR",
    "FLL", "HNL", "IAD", "IAH", "JFK", "LAS", "LAX", "MCO", "MIA", "MSP", "MSY",
    "ORD", "PDX", "PHL", "PHX", "PIT", "RDU", "SAN", "SEA", "SFO", "SLC", "TPA",
}

TIERS = {
    "first": (1, "Business / First"),
    "business": (1, "Business / First"),
    "premium_economy": (2, "Premium Economy"),
    "economy": (3, "Economy"),
}

# Chase Travel cents-per-point by card: (base, points_boost_max, legacy)
PORTAL_CPP = {
    "reserve": (1.0, 2.0, 1.5),
    "preferred": (1.0, 1.5, 1.25),
}

# Chase 1:1 airline transfer partners. ranges = indicative one-way (low, high) points.
PARTNERS = {
    "BA":  {"name": "British Airways Avios", "surcharge": "high",
            "ranges": {1: (50000, 100000), 2: (30000, 60000), 3: (13000, 35000)}},
    "IB":  {"name": "Iberia Avios", "surcharge": "high",
            "ranges": {1: (50000, 100000), 2: (30000, 60000), 3: (13000, 35000)}},
    "EI":  {"name": "Aer Lingus Avios", "surcharge": "high",
            "ranges": {1: (50000, 100000), 2: (30000, 60000), 3: (13000, 35000)}},
    "VS":  {"name": "Virgin Atlantic Flying Club", "surcharge": "moderate-high",
            "ranges": {1: (47500, 100000), 2: (27500, 60000), 3: (10000, 35000)}},
    "AC":  {"name": "Air Canada Aeroplan", "surcharge": "very low (+ partner fee)",
            "ranges": {1: (60000, 90000), 3: (30000, 45000)}},
    "UA":  {"name": "United MileagePlus", "surcharge": "very low",
            "ranges": {1: (60000, 150000), 2: (40000, 90000), 3: (20000, 60000)}},
    "AF":  {"name": "Air France-KLM Flying Blue", "surcharge": "low-moderate",
            "ranges": {1: (60000, 120000), 2: (40000, 70000), 3: (20000, 40000)}},
    "SQ":  {"name": "Singapore KrisFlyer", "surcharge": "very low",
            "ranges": {1: (70000, 100000), 3: (35000, 45000)}},
    "B6":  {"name": "JetBlue TrueBlue", "surcharge": "none",
            "revenue_cpp": 1.35},  # revenue-based: points ~= cash / 0.0135
    "EK":  {"name": "Emirates Skywards", "surcharge": "high", "ranges": {}},
}

# Which Chase partner programs can book each operating carrier on US-London nonstops.
CARRIERS = {
    "BA": ["BA", "IB", "EI"],
    "VS": ["VS"],
    "DL": ["VS", "AF"],
    "UA": ["AC", "UA", "SQ"],
    "AA": ["BA", "IB", "EI"],
    "B6": ["B6"],
}

# Surcharges depend on the operating carrier too: Avios on American-operated flights is far cheaper.
SURCHARGE_OVERRIDE = {
    ("BA", "AA"): "low-moderate", ("IB", "AA"): "low-moderate", ("EI", "AA"): "low-moderate",
    ("VS", "DL"): "low-moderate",
}

PROGRAM_ALIASES = {
    "british airways": "BA", "avios": "BA", "iberia": "IB", "aer lingus": "EI",
    "virgin": "VS", "virgin atlantic": "VS", "aeroplan": "AC", "air canada": "AC",
    "united": "UA", "mileageplus": "UA", "flying blue": "AF", "flyingblue": "AF",
    "krisflyer": "SQ", "singapore": "SQ", "jetblue": "B6", "trueblue": "B6",
    "emirates": "EK", "skywards": "EK",
}


def norm_program(p: str | None) -> str | None:
    if not p:
        return None
    up = p.strip().upper()
    if up in PARTNERS:
        return up
    return PROGRAM_ALIASES.get(p.strip().lower())


def is_valid(o: dict, us: set[str]) -> tuple[bool, str]:
    if (o.get("stops") or 0) > 0:
        return False, "not nonstop"
    if str(o.get("origin", "")).upper() not in us:
        return False, "origin not a recognised US airport"
    if str(o.get("destination", "")).upper() not in LONDON:
        return False, "destination not London"
    if str(o.get("cabin", "")).lower() not in TIERS:
        return False, "unknown cabin"
    return True, ""


def points_options(o: dict, tier: int, card: str, legacy: bool, cpp_floor: float) -> list[dict]:
    """Every Chase-points path for this offer, best (fewest points) first."""
    opts: list[dict] = []
    cash = o.get("cash_price_usd")
    base, boost, legacy_cpp = PORTAL_CPP[card]

    if cash:
        opts.append({"path": "Chase Travel (base)", "points": math.ceil(cash * 100 / base),
                     "cash_due": 0.0, "cpp": base, "kind": "exact"})
        opts.append({"path": f"Chase Travel (Points Boost, if offered, up to {boost}¢)",
                     "points": math.ceil(cash * 100 / boost), "cash_due": 0.0,
                     "cpp": boost, "kind": "best-case"})
        if legacy:
            opts.append({"path": f"Chase Travel (legacy {legacy_cpp}¢ points)",
                         "points": math.ceil(cash * 100 / legacy_cpp), "cash_due": 0.0,
                         "cpp": legacy_cpp, "kind": "exact"})

    # Real award data from an award-search tool takes priority over estimates.
    award = o.get("award") or {}
    real_prog = norm_program(award.get("program"))
    if real_prog and award.get("points"):
        taxes = float(award.get("taxes_usd") or 0)
        cpp = round((cash - taxes) / award["points"] * 100, 2) if cash else None
        opts.append({"path": f"Transfer 1:1 → {PARTNERS[real_prog]['name']}",
                     "points": int(award["points"]), "cash_due": taxes, "cpp": cpp,
                     "kind": "live award", "surcharge": PARTNERS[real_prog]["surcharge"]})

    carrier = str(o.get("operating_carrier", "")).upper()
    for code in CARRIERS.get(carrier, []):
        if code == real_prog:
            continue
        p = PARTNERS[code]
        if "revenue_cpp" in p:
            if cash:
                opts.append({"path": f"Transfer 1:1 → {p['name']} (revenue-based)",
                             "points": math.ceil(cash * 100 / p["revenue_cpp"]),
                             "cash_due": 5.60, "cpp": p["revenue_cpp"], "kind": "estimate",
                             "surcharge": p["surcharge"]})
            continue
        rng = p["ranges"].get(tier)
        if not rng:
            continue
        legs = 2 if o.get("return_depart") else 1
        pax = int(o.get("passengers") or 1)
        lo, hi = rng[0] * legs * pax, rng[1] * legs * pax
        # Upper bound only: ignores award taxes/surcharges, and assumes the low-end price.
        cpp_max = round(cash * 100 / lo, 2) if cash else None
        opts.append({"path": f"Transfer 1:1 → {p['name']}", "points": lo, "points_high": hi,
                     "cash_due": None, "cpp": None, "cpp_max": cpp_max,
                     "kind": "indicative — check award space",
                     "surcharge": SURCHARGE_OVERRIDE.get((code, carrier), p["surcharge"])})

    if not opts:
        opts.append({"path": "No Chase path found (no cash price and no partner)",
                     "points": None, "kind": "n/a"})

    rank = {"live award": 0, "exact": 1, "best-case": 2, "estimate": 3}

    def key(x: dict):
        return (x.get("points") is None, rank.get(x["kind"], 4), x.get("points") or 0)

    opts.sort(key=key)
    for x in opts:
        x["good_value"] = bool(x["kind"] in FIRM and x.get("cpp") and x["cpp"] >= cpp_floor)
    return opts


FIRM = ("exact", "live award")


def best_firm(opts: list[dict]) -> dict | None:
    """Option with the fewest points among confirmed paths (portal base/legacy, live award)."""
    firm = [x for x in opts if x.get("points") and x["kind"] in FIRM]
    return min(firm, key=lambda x: x["points"]) if firm else None


def best_potential(opts: list[dict]) -> dict | None:
    """Option with the fewest points among unconfirmed paths (Points Boost, estimates)."""
    pot = [x for x in opts if x.get("points") and x["kind"] not in FIRM]
    return min(pot, key=lambda x: x["points"]) if pot else None


def best_points(opts: list[dict]) -> float:
    b = best_firm(opts) or best_potential(opts)
    return b["points"] if b else math.inf


def fmt_pts(n) -> str:
    return "—" if n is None else f"{n:,}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("offers", help="JSON file with an array of normalized offers")
    ap.add_argument("--card", choices=PORTAL_CPP, default="reserve")
    ap.add_argument("--legacy", action="store_true", help="user holds legacy (pre-2025-change) points")
    ap.add_argument("--balance", type=int, default=None, help="UR points balance, to flag affordability")
    ap.add_argument("--top", type=int, default=5, help="offers to show per tier")
    ap.add_argument("--us-airports", default="", help="extra comma-separated US airport codes")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of Markdown")
    args = ap.parse_args()

    with open(args.offers, encoding="utf-8") as f:
        offers = json.load(f)
    us = US_AIRPORTS | {c.strip().upper() for c in args.us_airports.split(",") if c.strip()}
    cpp_floor = PORTAL_CPP[args.card][2] if args.legacy else PORTAL_CPP[args.card][0] + 0.25

    tiers: dict[int, list[dict]] = {1: [], 2: [], 3: []}
    excluded: list[tuple[dict, str]] = []
    # The same physical flights are often sold under several codeshare numbers and by
    # several sources: keep only the cheapest offer per (route, times, cabin, award).
    cheapest: dict[tuple, dict] = {}
    for o in offers:
        ok, why = is_valid(o, us)
        if not ok:
            excluded.append((o, why))
            continue
        key = (o["origin"], o["destination"], (o.get("depart") or "")[:16],
               (o.get("return_depart") or "")[:16], o["cabin"].lower(),
               json.dumps(o.get("award"), sort_keys=True))
        prev = cheapest.get(key)
        if prev is None or (o.get("cash_price_usd") or math.inf) < (prev.get("cash_price_usd") or math.inf):
            cheapest[key] = o
    for o in cheapest.values():
        tier = TIERS[o["cabin"].lower()][0]
        o["_options"] = points_options(o, tier, args.card, args.legacy, cpp_floor)
        o["_best"] = best_points(o["_options"])
        tiers[tier].append(o)

    for t in tiers:
        tiers[t].sort(key=lambda o: (o["_best"], o.get("cash_price_usd") or math.inf))

    if args.json:
        out = {TIERS_NAME: tiers[t][: args.top] for t, TIERS_NAME in
               ((1, "business"), (2, "premium_economy"), (3, "economy"))}
        out["excluded"] = [{"offer": o, "reason": r} for o, r in excluded]
        json.dump(out, sys.stdout, indent=2, default=str)
        return 0

    names = {1: "Tier 1 — Business / First", 2: "Tier 2 — Premium Economy", 3: "Tier 3 — Economy"}
    print(f"# Nonstop US → London — Chase Sapphire {args.card.title()}"
          f"{' (legacy points)' if args.legacy else ''}\n")
    for t in (1, 2, 3):
        rows = tiers[t][: args.top]
        print(f"## {names[t]}\n")
        if not rows:
            print("_No nonstop offers found in this cabin._\n")
            continue
        print("| # | Flight | Route | Dates | Cash | Best confirmed Chase option | Points | Cash due | ¢/pt "
              "| Could be lower via (verify) | Source |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for i, o in enumerate(rows, 1):
            b = best_firm(o["_options"]) or {"path": "—", "kind": "none", "points": None, "cash_due": None}
            pot = best_potential(o["_options"])
            potential = "—"
            if pot and (b.get("points") is None or pot["points"] < b["points"]):
                potential = f"{pot['path']}: {fmt_pts(pot['points'])}" + (
                    f"–{pot['points_high']:,}" if pot.get("points_high") else "")
            pts = fmt_pts(b.get("points"))
            if args.balance and b.get("points") and b["points"] > args.balance:
                pts += " ⚠️ over balance"
            cash = f"${o['cash_price_usd']:,.0f}" if o.get("cash_price_usd") else "—"
            due = "—" if b.get("cash_due") is None else f"${b['cash_due']:,.0f}"
            dates = o.get("depart", "?")[:10] + (f" → {o['return_depart'][:10]}" if o.get("return_depart") else "")
            print(f"| {i} | {'/'.join(o.get('flight_numbers') or [o.get('operating_carrier', '?')])} "
                  f"| {o['origin']}→{o['destination']} | {dates} | {cash} | {b['path']} ({b['kind']}) "
                  f"| {pts} | {due} | {b.get('cpp') or '—'} | {potential} | {o.get('source', '?')} |")
        top = rows[0]
        print(f"\n**All Chase paths for #1 ({'/'.join(top.get('flight_numbers') or [])}):**\n")
        for x in top["_options"]:
            rng = f"{fmt_pts(x.get('points'))}" + (f"–{x['points_high']:,}" if x.get("points_high") else "")
            extra = f"; surcharges: {x['surcharge']}" if x.get("surcharge") else ""
            star = " ✅ good value" if x.get("good_value") else ""
            cpp = x.get("cpp") or (f"≤{x['cpp_max']}" if x.get("cpp_max") else "—")
            print(f"- {x['path']}: {rng} pts, {x['kind']}, {cpp}¢/pt{extra}{star}")
        print()

    if excluded:
        print(f"_Excluded {len(excluded)} offer(s): "
              + ", ".join(sorted({r for _, r in excluded})) + "._")
    print("\n_Transfers are irreversible — confirm award space before moving points. "
          "Indicative ranges are estimates, not live availability._")
    return 0


if __name__ == "__main__":
    sys.exit(main())
