"""Step 2: visit each business website, find an email, the owner's first name if
it's stated, and grab the site text the chatbot will be trained on.

Usage:
    python step2_enrich_sites.py                  # all leads in data/leads_raw.csv
    python step2_enrich_sites.py --limit 20       # quick test
    export HUNTER_API_KEY=...                     # optional: fallback when no email on site

Output:
    data/leads_enriched.csv
    data/sites/<place_id>.json   (cleaned page text per business)
"""

import argparse
import csv
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent / "data"
IN = ROOT / "leads_raw.csv"
OUT = ROOT / "leads_enriched.csv"
SITES = ROOT / "sites"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; CodzoDemoBuilder/1.0)"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
BAD_EMAIL_BITS = (
    "example.", "sentry", "wixpress", "domain.com", "email.com", "yourname", "@2x",
    ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", "godaddy", "squarespace",
)
PREFERRED_PREFIXES = ("info@", "admin@", "office@", "hello@", "enquiries@", "contact@", "sales@")
SUBPAGES = ["contact", "contact-us", "about", "about-us", "services", "our-services"]
OWNER_PATTERNS = [
    r"\b(?i:my name is) ([A-Z][a-z]{2,15})\b",
    r"\bI'?m ([A-Z][a-z]{2,15}),? (?i:(?:the )?(?:owner|founder|director))",
    r"\b([A-Z][a-z]{2,15}),? (?i:(?:the )?(?:owner|founder|director|managing director))\b",
    r"\b(?i:owner|founder|director)[,:]? ([A-Z][a-z]{2,15})\b",
    r"\b(?i:founded by) ([A-Z][a-z]{2,15})\b",
]
NOT_NAMES = {"The", "Our", "Your", "We", "This", "Business", "Company", "Family", "Local", "Owner", "Director"}


def fetch(url: str) -> str | None:
    try:
        r = requests.get(url, headers=HEADERS, timeout=12, allow_redirects=True)
        if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
            return r.text
    except requests.RequestException:
        pass
    return None


def clean_text(html: str) -> tuple[str, str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string or "").strip() if soup.title else ""
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "form"]):
        tag.decompose()
    headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"])]
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return title, text, headings


def find_emails(html: str) -> list[str]:
    found = set(m.lower() for m in EMAIL_RE.findall(html))
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.select('a[href^="mailto:"]'):
        found.add(a["href"][7:].split("?")[0].strip().lower())
    return [e for e in found if not any(b in e for b in BAD_EMAIL_BITS)]


def pick_email(emails: list[str], domain: str, owner: str = "") -> str:
    if not emails:
        return ""
    same = [e for e in emails if domain and e.endswith(domain)]
    pool = same or emails
    if owner:  # the owner's own inbox beats info@
        for e in pool:
            if e.startswith(owner.lower() + "@") or e.startswith(owner.lower() + "."):
                return e
    for p in PREFERRED_PREFIXES:
        for e in pool:
            if e.startswith(p):
                return e
    return sorted(pool, key=len)[0]


def find_owner(text: str) -> str:
    for pat in OWNER_PATTERNS:
        m = re.search(pat, text)
        if m and m.group(1) not in NOT_NAMES:
            return m.group(1)
    return ""


def hunter_lookup(domain: str) -> tuple[str, str]:
    key = os.environ.get("HUNTER_API_KEY")
    if not key or not domain:
        return "", ""
    try:
        r = requests.get(
            "https://api.hunter.io/v2/domain-search",
            params={"domain": domain, "api_key": key, "limit": 5},
            timeout=15,
        )
        emails = r.json().get("data", {}).get("emails", [])
        if emails:
            best = sorted(emails, key=lambda e: -(e.get("confidence") or 0))[0]
            return best.get("value", ""), best.get("first_name") or ""
    except Exception:
        pass
    return "", ""


def enrich(row: dict) -> dict:
    url = row["website"]
    if not url.startswith("http"):
        url = "https://" + url
    domain = urlparse(url).netloc.lower().removeprefix("www.")

    pages, all_emails = [], []
    home = fetch(url)
    if home:
        pages.append(home)
        all_emails += find_emails(home)
        # follow likely subpages that actually exist as links on the homepage
        soup = BeautifulSoup(home, "html.parser")
        links = {urljoin(url, a["href"]) for a in soup.find_all("a", href=True)}
        wanted = [l for l in links if urlparse(l).netloc.endswith(domain)
                  and any(s in urlparse(l).path.lower() for s in SUBPAGES)]
        for sub in sorted(wanted)[:4]:
            html = fetch(sub)
            if html:
                pages.append(html)
                all_emails += find_emails(html)

    title, text, headings = "", "", []
    for i, html in enumerate(pages):
        t, body, h = clean_text(html)
        if i == 0:
            title = t
        text += " " + body
        headings += h
    text = text.strip()[:12000]

    owner = find_owner(text)
    email = pick_email(all_emails, domain, owner)
    source = "website" if email else ""
    if not email:
        email, hunter_name = hunter_lookup(domain)
        owner = owner or hunter_name
        source = "hunter" if email else ""

    SITES.mkdir(parents=True, exist_ok=True)
    (SITES / f"{row['place_id']}.json").write_text(json.dumps({
        "url": url, "title": title, "headings": headings[:40], "text": text,
    }))

    return {**row, "domain": domain, "email": email, "email_source": source,
            "owner_first_name": owner, "site_ok": bool(pages)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    if not IN.exists():
        sys.exit(f"Run step1 first ({IN} not found).")

    rows = list(csv.DictReader(IN.open()))
    if args.limit:
        rows = rows[: args.limit]

    out = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(enrich, r): r for r in rows}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                res = f.result()
            except Exception as e:  # one broken site shouldn't stop the run
                r = futs[f]
                res = {**r, "domain": "", "email": "", "email_source": "", "owner_first_name": "", "site_ok": False}
                print(f"  ! {r['name']}: {e}", file=sys.stderr)
            out.append(res)
            flag = res["email"] or "-- no email"
            print(f"[{i}/{len(rows)}] {res['name'][:40]:<40} {flag}")

    cols = list(out[0].keys()) if out else []
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    with_email = sum(1 for r in out if r["email"])
    print(f"\nDone. {with_email}/{len(out)} have an email -> {OUT}")


if __name__ == "__main__":
    main()
