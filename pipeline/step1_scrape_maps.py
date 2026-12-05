"""Step 1: pull every landscaper, roofer and air-con business in Sydney, Melbourne
and Brisbane from Google Maps, using the official Places API (Text Search, New).

Usage:
    export GOOGLE_PLACES_API_KEY=...        # Google Cloud key with "Places API (New)" enabled
    python step1_scrape_maps.py                       # all cities, all niches
    python step1_scrape_maps.py --city Sydney --niche roofer --limit-suburbs 3   # quick test

Output: data/leads_raw.csv (deduped by place id, franchise/large chains filtered out)

Cost guide: each request returns up to 20 places. 3 niches x 3 queries x 54 suburbs x
up to 3 pages is at most ~1,450 requests. Check current Places pricing; Google gives
a monthly free allowance that usually covers a run like this.
"""

import argparse
import csv
import os
import sys
import time
from pathlib import Path

import requests

from config import CITIES, NICHES, FRANCHISE_KEYWORDS, MIN_REVIEWS, MAX_REVIEWS

API_URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.websiteUri",
    "places.nationalPhoneNumber",
    "places.internationalPhoneNumber",
    "places.rating",
    "places.userRatingCount",
    "places.businessStatus",
    "places.googleMapsUri",
    "nextPageToken",
])
OUT = Path(__file__).resolve().parent.parent / "data" / "leads_raw.csv"
COLUMNS = [
    "place_id", "name", "niche", "city", "suburb_searched", "address", "website",
    "phone", "phone_intl", "rating", "reviews", "maps_url",
]


def search(api_key: str, text: str):
    """Yield places for one text query, following up to 3 pages (60 results)."""
    token = None
    for _ in range(3):
        body = {"textQuery": text, "pageSize": 20, "regionCode": "AU"}
        if token:
            body["pageToken"] = token
        r = requests.post(
            API_URL,
            json=body,
            headers={"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": FIELDS},
            timeout=30,
        )
        if r.status_code != 200:
            print(f"  ! {r.status_code} for '{text}': {r.text[:200]}", file=sys.stderr)
            return
        data = r.json()
        yield from data.get("places", [])
        token = data.get("nextPageToken")
        if not token:
            return
        time.sleep(2)  # next page token needs a moment to become valid


def is_owner_led(name: str, reviews: int) -> bool:
    low = name.lower()
    if any(k in low for k in FRANCHISE_KEYWORDS):
        return False
    return MIN_REVIEWS <= reviews <= MAX_REVIEWS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", choices=list(CITIES), help="only this city")
    ap.add_argument("--niche", choices=list(NICHES), help="only this niche")
    ap.add_argument("--limit-suburbs", type=int, default=0, help="for testing: suburbs per city")
    ap.add_argument("--out", help="output CSV (default data/leads_raw.csv); use to run cities/niches in parallel")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = Path(args.out)

    api_key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not api_key:
        sys.exit("Set GOOGLE_PLACES_API_KEY first (Google Cloud > APIs > Places API (New)).")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen: dict[str, dict] = {}
    if OUT.exists():  # resume: keep what we already have
        with OUT.open() as f:
            for row in csv.DictReader(f):
                seen[row["place_id"]] = row

    cities = {args.city: CITIES[args.city]} if args.city else CITIES
    niches = {args.niche: NICHES[args.niche]} if args.niche else NICHES

    for city, suburbs in cities.items():
        if args.limit_suburbs:
            suburbs = suburbs[: args.limit_suburbs]
        for niche_key, niche in niches.items():
            for suburb in suburbs:
                for q in niche["queries"]:
                    text = f"{q} in {suburb}, {city}"
                    added = 0
                    for p in search(api_key, text):
                        pid = p.get("id")
                        if not pid or pid in seen:
                            continue
                        if p.get("businessStatus", "OPERATIONAL") != "OPERATIONAL":
                            continue
                        name = p.get("displayName", {}).get("text", "")
                        reviews = int(p.get("userRatingCount") or 0)
                        website = p.get("websiteUri") or ""
                        if not website or not is_owner_led(name, reviews):
                            continue
                        seen[pid] = {
                            "place_id": pid,
                            "name": name,
                            "niche": niche_key,
                            "city": city,
                            "suburb_searched": suburb,
                            "address": p.get("formattedAddress", ""),
                            "website": website,
                            "phone": p.get("nationalPhoneNumber", ""),
                            "phone_intl": p.get("internationalPhoneNumber", ""),
                            "rating": p.get("rating", ""),
                            "reviews": reviews,
                            "maps_url": p.get("googleMapsUri", ""),
                        }
                        added += 1
                    print(f"{text:<60} +{added}  (total {len(seen)})")
                # save after each suburb so a crash loses nothing
                with OUT.open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=COLUMNS)
                    w.writeheader()
                    w.writerows(seen.values())

    print(f"\nDone. {len(seen)} owner-led businesses with websites -> {OUT}")


if __name__ == "__main__":
    main()
