"""Step 4: write a mail-merge CSV with a personalised email + 2 follow-ups per lead.

Usage:
    python step4_export_emails.py
    python step4_export_emails.py --split 3     # split evenly across 3 sending inboxes

Output: data/emails.csv  (or data/emails_inbox1.csv ... when --split is used)
Import into Gmail mail merge, Hunter Sequences, Instantly, etc.
Send day 0 / day 3 / day 7; stop the sequence as soon as someone replies.
"""

import argparse
import csv
import datetime as dt
from pathlib import Path

from config import NICHES, SENDER_NAME, SENDER_COMPANY, SENDER_SITE, SENDER_EMAIL

ROOT = Path(__file__).resolve().parent.parent / "data"
IN = ROOT / "demos_index.csv"

SIGNATURE = (
    f"Cheers,\n{SENDER_NAME}\n{SENDER_COMPANY} · {SENDER_SITE} · {SENDER_EMAIL}\n\n"
    "P.S. Not for you? Reply \"no thanks\" and I won't email again."
)


def money(n: int) -> str:
    return f"${n:,.0f}"


def render(r: dict) -> dict:
    niche = NICHES[r["niche"]]
    offer = niche["offers"][r["season"]]
    first = (r.get("owner_first_name") or "").strip()
    hi = f"Hi {first}," if first else "Hi there,"
    biz = r["short_name"]
    url = r["demo_url"]

    subject = f"built this for {biz}"
    body = (
        f"{hi}\n\n"
        f"I built a chatbot for {biz}, trained on your website. Have a play with it here:\n{url}\n\n"
        f"The bot's just the warm-up though. The real idea is further down that page: most "
        f"{niche['label']} businesses have hundreds of past customers sitting in their phone or in "
        f"Tradify/ServiceM8 who haven't heard from them since the job.\n\n"
        f"I'd text them in early {r['season']} with a {offer['name']} offer: {offer['deal']}. "
        f"If 20 of them book, that's 20 paid jobs in the calendar from customers you already have, "
        f"no ad spend, and every visit is a chance to quote the bigger work you spot while you're there.\n\n"
        f"Worth a 15-min Google Meet this week? I'll show you exactly how it goes out from your number.\n\n"
        f"{SIGNATURE}"
    )
    fu1 = (
        f"{hi}\n\n"
        f"Quick one: did you get a chance to try the bot? {url}\n\n"
        f"Happy to set up the {offer['name']} text for your past customers for early {r['season']}. "
        f"You approve every message before it goes out, and anyone can reply STOP.\n\n"
        f"{SIGNATURE}"
    )
    fu2 = (
        f"{hi}\n\n"
        f"Last one from me. {r['season'].capitalize()} work gets booked early, so the businesses that "
        f"text their past customers first usually fill the calendar first.\n\n"
        f"If you'd like the {offer['name']} sent out for {biz}, reply \"yes\" and I'll send a time "
        f"for a quick Google Meet. If not, no worries, I'll leave it here.\n\n"
        f"{SIGNATURE}"
    )
    return {
        "email": r["email"],
        "first_name": first,
        "business": biz,
        "niche": r["niche"],
        "city": r["city"],
        "demo_url": url,
        "subject": subject,
        "body_day0": body,
        "subject_followup": f"Re: {subject}",
        "body_day3": fu1,
        "body_day7": fu2,
        "phone": r.get("phone", ""),
        "website": r.get("website", ""),
    }


def weekdays(start: dt.date, stop: dt.date):
    d = start
    while d <= stop:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def next_weekday(d: dt.date) -> dt.date:
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def priority(r: dict) -> tuple:
    """Named owners first, then small owner-run businesses (10-150 reviews)."""
    try:
        rev = int(r.get("reviews") or 0)
    except ValueError:
        rev = 0
    return (0 if r.get("owner_first_name") else 1, 0 if 10 <= rev <= 150 else 1, -rev)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", type=int, default=1, help="number of sending inboxes")
    ap.add_argument("--start", help="first send day (Australian date), e.g. 2026-12-07")
    ap.add_argument("--stop", help="last send day for new emails; the rest are marked HOLD")
    ap.add_argument("--per-inbox-per-day", type=int, default=30)
    args = ap.parse_args()

    src = sorted(csv.DictReader(IN.open()), key=priority)
    rows = [render(r) for r in src if r.get("email")]
    # dedupe on email (some businesses share a generic address)
    seen, uniq = set(), []
    for r in rows:
        if r["email"] not in seen:
            seen.add(r["email"])
            uniq.append(r)

    buckets = [uniq[i::args.split] for i in range(args.split)]
    if args.start:
        start = dt.date.fromisoformat(args.start)
        stop = dt.date.fromisoformat(args.stop) if args.stop else start + dt.timedelta(days=365)
        days = list(weekdays(start, stop))
        for bucket in buckets:
            for j, r in enumerate(bucket):
                day_i = j // args.per_inbox_per_day
                if day_i < len(days):
                    d0 = days[day_i]
                    r["send_day0"] = d0.isoformat()
                    r["send_day3"] = next_weekday(d0 + dt.timedelta(days=3)).isoformat()
                    r["send_day7"] = next_weekday(d0 + dt.timedelta(days=7)).isoformat()
                else:
                    r["send_day0"] = r["send_day3"] = r["send_day7"] = "HOLD until mid-Jan"
    for i, bucket in enumerate(buckets, 1):
        name = "emails.csv" if args.split == 1 else f"emails_inbox{i}.csv"
        with (ROOT / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(uniq[0].keys()) if uniq else ["email"])
            w.writeheader()
            w.writerows(bucket)
        print(f"{name}: {len(bucket)} emails")


if __name__ == "__main__":
    main()
