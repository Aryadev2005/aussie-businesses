"""Step 3: turn each enriched lead into a demo config the web app renders at
/demo/<slug>: chatbot knowledge, seasonal offer, and the SMS their past
customers would get.

Usage:
    python step3_build_demos.py                  # only leads that have an email
    python step3_build_demos.py --include-no-email
    python step3_build_demos.py --season autumn  # override the auto-picked season

Output: web/data/businesses/<slug>.json  (commit + push, Vercel redeploys)
        data/demos_index.csv               (slug -> lead, used by step 4)
"""

import argparse
import csv
import json
import re
from pathlib import Path

from config import NICHES, DEMO_BASE_URL, next_campaign_season

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "data" / "leads_enriched.csv"
SITES = ROOT / "data" / "sites"
OUT_DIR = ROOT / "web" / "data" / "businesses"
INDEX = ROOT / "data" / "demos_index.csv"

SERVICE_KEYWORDS = {
    "landscaper": ["lawn", "turf", "hedge", "paving", "retaining wall", "garden design", "mulch",
                   "irrigation", "decking", "tree", "planting", "garden maintenance", "artificial grass"],
    "roofer": ["roof restoration", "re-roof", "metal roof", "colorbond", "tile", "gutter", "downpipe",
               "leak", "re-bed", "re-point", "skylight", "whirlybird", "insulation", "roof repair"],
    "aircon": ["split system", "ducted", "reverse cycle", "evaporative", "installation", "service",
               "repair", "daikin", "mitsubishi", "fujitsu", "panasonic", "commercial", "heat pump"],
}
SUGGESTED_QUESTIONS = {
    "landscaper": ["Do you service my suburb?", "How much for a garden tidy?", "Do you do paving or retaining walls?"],
    "roofer": ["Can you check a leak this week?", "Do you do Colorbond roofs?", "How much is a roof restoration?"],
    "aircon": ["How much to install a split system?", "Can you service my ducted aircon?", "Which brands do you install?"],
}


def slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:50].strip("-") or "business"


def short_name(name: str) -> str:
    """'Smith Bros Roofing Pty Ltd' -> 'Smith Bros Roofing'."""
    name = re.sub(r"\s*(pty\.?\s*ltd\.?|ltd\.?|p/l)\s*$", "", name, flags=re.I).strip()
    # "Mr. Gasman Mornington – Heating, Fireplaces & Hot Water" -> "Mr. Gasman Mornington"
    name = re.split(r"\s+[-–—|:]\s+|\s*\|\s*|,\s+", name)[0].strip() or name
    if name.isupper():  # "KSN AIR CONDITIONING" -> "KSN Air Conditioning"
        common = {"AIR", "AND", "THE", "FOR", "PRO", "OUR", "ALL", "TOP", "BIG", "NEW", "ONE", "SKY", "SUN", "BAY"}
        name = " ".join(w if len(w) <= 3 and w not in common else w.capitalize() for w in name.split())
    return name


def build_sms(business: str, owner: str, offer: dict) -> str:
    who = f"{owner} from {business}" if owner else business
    hook = offer["hook"][0].upper() + offer["hook"][1:]
    return (f"Hi {{first_name}}, it's {who}. {hook}. "
            f"For past customers we're doing {offer['deal']}. "
            f"Reply YES and we'll lock in a time. Reply STOP to opt out.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-no-email", action="store_true")
    ap.add_argument("--season", choices=["summer", "autumn", "winter", "spring"])
    args = ap.parse_args()

    season = args.season or next_campaign_season()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(IN.open()))
    used: set[str] = set()
    index = []

    for r in rows:
        if not r.get("email") and not args.include_no_email:
            continue
        site_file = SITES / f"{r['place_id']}.json"
        site = json.loads(site_file.read_text()) if site_file.exists() else {"text": "", "headings": [], "title": ""}
        if len(site.get("text", "")) < 300:
            continue  # not enough on the site to train a useful bot

        niche_key = r["niche"]
        niche = NICHES[niche_key]
        offer = niche["offers"][season]
        name = short_name(r["name"])

        slug = slugify(name)
        base, n = slug, 2
        while slug in used:
            slug, n = f"{base}-{n}", n + 1
        used.add(slug)

        text_low = site["text"].lower()
        services = [k for k in SERVICE_KEYWORDS[niche_key] if k in text_low]
        owner = (r.get("owner_first_name") or "").strip()

        cfg = {
            "slug": slug,
            "name": name,
            "niche": niche_key,
            "nicheLabel": niche["label"],
            "city": r["city"],
            "address": r.get("address", ""),
            "phone": r.get("phone", ""),
            "website": r.get("website", ""),
            "ownerFirstName": owner,
            "rating": float(r["rating"]) if r.get("rating") else None,
            "reviews": int(r["reviews"]) if r.get("reviews") else None,
            "season": season,
            "offer": offer,
            "sms": build_sms(name, owner, offer),
            "avgJobValue": niche["avg_job_value"],
            "services": services,
            "suggestedQuestions": SUGGESTED_QUESTIONS[niche_key],
            "knowledge": {
                "title": site.get("title", ""),
                "headings": site.get("headings", [])[:30],
                "text": site["text"][:9000],
            },
        }
        (OUT_DIR / f"{slug}.json").write_text(json.dumps(cfg, indent=2))
        index.append({**r, "slug": slug, "short_name": name, "season": season,
                      "demo_url": f"{DEMO_BASE_URL}/{slug}"})

    if index:
        with INDEX.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(index[0].keys()))
            w.writeheader()
            w.writerows(index)
    print(f"Built {len(index)} demos for the {season} campaign -> {OUT_DIR}")


if __name__ == "__main__":
    main()
