#!/usr/bin/env python3
"""Convert raw flight-search MCP results into the offers schema rank_offers.py reads.

Supported sources (auto-detected, or force with --source):
  expedia    Expedia `search_flights` JSON ({"options": [{"slices": [...], "price": {...}}]})
  autonomad  Autonomad `search_flights` JSON ({"data": [{"outbound": [...], "inbound": [...]}]}),
             or the saved tool-result file ([{"type":"text","text":...}, ...]) holding it.

Usage:
  normalize.py RAW.json [RAW2.json ...] --cabin business --passengers 2 [--source autonomad] \
      [--append offers.json] > offers.json

Only itineraries that are nonstop in every direction are emitted; everything else is
counted on stderr so the caller can say how many were dropped.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

AIRLINE_CODES = {"American Airlines": "AA", "British Airways": "BA", "Virgin Atlantic": "VS",
                 "Delta Air Lines": "DL", "United Airlines": "UA", "JetBlue": "B6",
                 "Iberia": "IB", "Finnair": "AY", "Norse Atlantic Airways": "N0"}
CABINS = {"BUSINESS": "business", "FIRST": "first", "PREMIUM_COACH": "premium_economy",
          "PREMIUMECONOMY": "premium_economy", "PREMIUM_ECONOMY": "premium_economy",
          "COACH": "economy", "ECONOMY": "economy"}


def iso(date: str, clock: str) -> str:
    """'2027-06-26', '6:15 PM' -> '2027-06-26T18:15' (same shape as Autonomad's times)."""
    return datetime.strptime(f"{date} {clock}", "%Y-%m-%d %I:%M %p").strftime("%Y-%m-%dT%H:%M")


def load(path: str):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    # Saved MCP tool-result files are a list of text blocks; the JSON payload is one of them.
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "text" in raw[0]:
        for block in raw:
            try:
                return json.loads(block["text"])
            except (json.JSONDecodeError, TypeError):
                continue
        raise ValueError(f"{path}: no JSON block found")
    return raw


def detect(d) -> str:
    if isinstance(d, dict) and "options" in d:
        return "expedia"
    if isinstance(d, dict) and "data" in d:
        return "autonomad"
    raise ValueError("unrecognised result format; pass --source")


def from_expedia(d, cabin_arg, pax):
    out, dropped = [], 0
    for opt in d.get("options", []):
        slices = opt["slices"]
        if any(s["number_of_stops"] or len(s["legs"]) != 1 for s in slices):
            dropped += 1
            continue
        ob = slices[0]
        ib = slices[1] if len(slices) > 1 else None
        legs = [s["legs"][0] for s in slices]
        seats = min((s.get("seats_left") for s in slices if s.get("seats_left") is not None), default=None)
        # seats_left 0 is ambiguous on Expedia: the same flights can show 0 under one
        # codeshare and 7 under another. Keep the offer; rank_offers shows the flag.
        out.append({
            "source": "expedia",
            "origin": ob["departure_airport_code"], "destination": ob["arrival_airport_code"],
            "depart": iso(ob["departure_date"], ob["departure_time"]),
            "return_depart": iso(ib["departure_date"], ib["departure_time"]) if ib else None,
            "operating_carrier": legs[0]["operating_airline_code"],
            "marketing_carrier": legs[0]["marketing_airline_code"],
            "flight_numbers": [f"{l['marketing_airline_code']}{l['flight_number']}"
                               + (f" ({l['operating_airline_code']}-op)"
                                  if l["operating_airline_code"] != l["marketing_airline_code"] else "")
                               for l in legs],
            "stops": 0,
            "cabin": CABINS.get(legs[0]["cabin_class"], cabin_arg),
            "passengers": pax,
            "cash_price_usd": float(opt["price"]["total_price"]["value"]),
            "seats_left": seats,
            "fare": (opt.get("fare_options") or [{}])[0].get("fare_name"),
        })
    return out, dropped


def from_autonomad(d, cabin_arg, pax):
    out, dropped = [], 0
    for f in d.get("data", []):
        ob, ib = f.get("outbound") or [], f.get("inbound") or []
        if len(ob) != 1 or (ib and len(ib) != 1):
            dropped += 1
            continue
        o = ob[0]
        op = AIRLINE_CODES.get(o.get("operated_by") or "", o["airline_code"])
        out.append({
            "source": "autonomad",
            "origin": o["origin"], "destination": o["destination"],
            "depart": o["departure_time"],
            "return_depart": ib[0]["departure_time"] if ib else None,
            "operating_carrier": op, "marketing_carrier": o["airline_code"],
            "flight_numbers": [s["flight_number"] for s in ob + ib],
            "stops": 0,
            "cabin": f.get("cabin_class") or cabin_arg,
            "passengers": int(f.get("passengers") or pax),
            "cash_price_usd": float(f["price_usd"]),
            "fare": f.get("fare_brand"),
            "refundable": f.get("refundable"),
            "booking_link": f.get("booking_link"),
        })
    return out, dropped


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--source", choices=["expedia", "autonomad"])
    ap.add_argument("--cabin", default="economy", help="cabin searched, used when a result omits it")
    ap.add_argument("--passengers", type=int, default=1)
    ap.add_argument("--append", help="existing offers.json to merge into the output")
    args = ap.parse_args()

    offers = []
    if args.append:
        with open(args.append, encoding="utf-8") as f:
            offers = json.load(f)
    for path in args.files:
        d = load(path)
        src = args.source or detect(d)
        conv = from_expedia if src == "expedia" else from_autonomad
        got, dropped = conv(d, args.cabin, args.passengers)
        print(f"{path}: {src}: {len(got)} nonstop kept, {dropped} dropped", file=sys.stderr)
        offers.extend(got)
    json.dump(offers, sys.stdout, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
