"""Shared settings for the Australian tradie reactivation pipeline."""

import datetime as dt

# ---- Where the demos will live (your Vercel domain) ----
DEMO_BASE_URL = "https://tradie-demos.vercel.app/demo"

# ---- Sender details (Spam Act 2003 requires accurate sender identification) ----
SENDER_NAME = "Aryadev"
SENDER_COMPANY = "Codzo"
SENDER_EMAIL = "aryadev.chatterjee@codzo.in"
SENDER_SITE = "codzo.in"

# ---- Cities and the suburbs we tile searches across ----
# Places Text Search caps at 60 results per query, so we search suburb by suburb
# and dedupe. Add suburbs to widen coverage.
CITIES = {
    "Sydney": [
        "Parramatta", "Penrith", "Blacktown", "Castle Hill", "Hornsby", "Chatswood",
        "Sutherland", "Liverpool", "Campbelltown", "Bankstown", "Dee Why", "Ryde",
        "Hurstville", "Bondi", "Cronulla", "Richmond", "Camden", "Baulkham Hills",
    ],
    "Melbourne": [
        "Frankston", "Dandenong", "Ringwood", "Box Hill", "Werribee", "Sunbury",
        "Craigieburn", "Epping", "Cranbourne", "Pakenham", "Mornington", "Geelong",
        "Brighton", "Doncaster", "Footscray", "Bundoora", "Berwick", "Lilydale",
    ],
    "Brisbane": [
        "Ipswich", "Logan", "Redcliffe", "Chermside", "Carindale", "Indooroopilly",
        "Springwood", "Capalaba", "North Lakes", "Strathpine", "Wynnum", "Cleveland",
        "Browns Plains", "Kenmore", "Aspley", "Mount Gravatt", "Caboolture", "Beenleigh",
    ],
}

# ---- Niches: search terms, typical job value, and seasonal offers ----
# "season" = the campaign the tradie would run NEXT (Southern Hemisphere seasons).
NICHES = {
    "landscaper": {
        "queries": ["landscaper", "landscaping company", "garden maintenance"],
        "label": "landscaping",
        "avg_job_value": 450,
        "offers": {
            "autumn": {
                "name": "Autumn Garden Reset",
                "deal": "an autumn garden tidy, hedge trim and mulch top-up for $299 (normally $420)",
                "hook": "get the garden sorted before winter slows everything down",
            },
            "winter": {
                "name": "Winter Pruning Round",
                "deal": "a winter pruning and yard clean-up for $249 (normally $350)",
                "hook": "winter is the best time to prune before spring growth kicks in",
            },
            "spring": {
                "name": "Spring Lawn Revival",
                "deal": "a spring lawn renovation (aerate, top-dress, fertilise) for $349 (normally $480)",
                "hook": "get the lawn thick and green before the summer BBQs",
            },
            "summer": {
                "name": "Summer Garden Check",
                "deal": "a summer garden check and irrigation tune-up for $199 (normally $290)",
                "hook": "keep the garden alive through the heat without wasting water",
            },
        },
    },
    "roofer": {
        "queries": ["roofer", "roofing company", "roof restoration"],
        "label": "roofing",
        "avg_job_value": 600,
        "offers": {
            "autumn": {
                "name": "Pre-Winter Roof & Gutter Check",
                "deal": "a full roof inspection plus gutter clean for $199 (normally $320)",
                "hook": "catch cracked tiles and blocked gutters before the winter rain",
            },
            "winter": {
                "name": "Winter Leak Check",
                "deal": "a leak inspection with a photo report for $149 (normally $250)",
                "hook": "find small leaks before they turn into ceiling damage",
            },
            "spring": {
                "name": "Storm-Season Roof Prep",
                "deal": "a storm-season roof check, re-bed and re-point quote, and gutter clean for $199 (normally $320)",
                "hook": "get the roof ready before storm season hits",
            },
            "summer": {
                "name": "Post-Storm Roof Inspection",
                "deal": "a post-storm roof inspection with photo report for $149 (normally $250)",
                "hook": "check for hail or wind damage before it leaks",
            },
        },
    },
    "aircon": {
        "queries": ["air conditioning installer", "air conditioning service", "split system installation"],
        "label": "air conditioning",
        "avg_job_value": 350,
        "offers": {
            "autumn": {
                "name": "Pre-Winter Heating Service",
                "deal": "a reverse-cycle service and filter clean for $129 (normally $190)",
                "hook": "get the reverse-cycle ready for heating before the cold nights",
            },
            "winter": {
                "name": "Winter Heating Tune-Up",
                "deal": "a heating tune-up and filter clean for $129 (normally $190)",
                "hook": "cut the power bill and stop the musty smell when the heat comes on",
            },
            "spring": {
                "name": "Pre-Summer Aircon Service",
                "deal": "a full split-system service and clean for $129 (normally $190)",
                "hook": "beat the summer rush before every tech in town is booked out",
            },
            "summer": {
                "name": "Heatwave Tune-Up",
                "deal": "a priority aircon tune-up for $149 (normally $210)",
                "hook": "make sure it doesn't die on the hottest day of the year",
            },
        },
    },
}

# ---- Owner-led filter ----
# Skip big franchises and businesses with huge review counts (probably not owner-run).
FRANCHISE_KEYWORDS = [
    "jim's", "jims ", "fantastic", "hire a hubby", "service.com.au", "oneflare",
    "hipages", "airtasker", "bunnings", "temperzone", "daikin", "fujitsu", "mitsubishi",
    "metroll", "lysaght", "stratco", "monier", "boral", "jetts",
]
MIN_REVIEWS = 5
MAX_REVIEWS = 400


def next_campaign_season(today: dt.date | None = None) -> str:
    """The season a tradie should be texting past clients about next.

    Southern Hemisphere: summer Dec-Feb, autumn Mar-May, winter Jun-Aug, spring Sep-Nov.
    We pitch the season that starts next, because the campaign has to go out
    before demand peaks.
    """
    m = (today or dt.date.today()).month
    if m in (12, 1, 2):
        return "autumn"
    if m in (3, 4, 5):
        return "winter"
    if m in (6, 7, 8):
        return "spring"
    return "summer"
