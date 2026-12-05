# Tradie Reactivation, Australia

Cold outreach to owner-led **landscapers, roofers and air-con businesses** in **Sydney, Melbourne and Brisbane**.
Every business gets its own private demo page with:

1. a chatbot trained on their website,
2. a preview of the seasonal text their past customers would get (plus the "YES, Thursday arvo works" reply being booked by the bot),
3. a calculator of what one text could bring in (they can adjust it to their own numbers),
4. a button to book a 15-min Google Meet or message you on WhatsApp.

The cold email links to that page. The call sells the setup fee, and the seasonal re-run is the monthly retainer.

```
pipeline/   Python: scrape Maps -> enrich websites -> build demo configs -> export emails
web/        Next.js app deployed to Vercel, renders /demo/<slug>
data/       generated lead files (git-ignored, contains contact details)
```

---

## One-time setup

```bash
cd pipeline && pip install -r requirements.txt
cd ../web && npm install
```

- **Google Places API key**: Google Cloud Console > enable *Places API (New)* > create an API key.
- **Hunter API key** (optional): finds emails for sites that don't show one.
- **Vercel**: import the `web/` folder as a new project (e.g. `tradie-demos`). Set these env vars **before** the first deploy
  (the booking link is baked in at build time):
  - `NEXT_PUBLIC_BOOKING_URL` your Cal.com / Calendly 15-min Google Meet link
  - `NEXT_PUBLIC_WHATSAPP` digits only, default `447576232092`
  - `CHAT_MODEL` optional, default `openai/gpt-4o-mini`
  - Turn on **AI Gateway** for the project. On Vercel it authenticates automatically; locally set `AI_GATEWAY_API_KEY`.
  - Without AI Gateway the bot still works in a basic mode that answers from the most relevant sentences on their site.
- Put your real Vercel domain in `pipeline/config.py` > `DEMO_BASE_URL`.

## Each run

```bash
cd pipeline
export GOOGLE_PLACES_API_KEY=...
export HUNTER_API_KEY=...            # optional

# test small first
python step1_scrape_maps.py --city Sydney --niche roofer --limit-suburbs 2
python step2_enrich_sites.py --limit 20

# full run
python step1_scrape_maps.py          # -> data/leads_raw.csv (resumable)
python step2_enrich_sites.py         # -> data/leads_enriched.csv + data/sites/*.json
python step3_build_demos.py          # -> web/data/businesses/*.json + data/demos_index.csv
python step4_export_emails.py --split 3   # -> data/emails_inbox1..3.csv

cd ../web && git add data/businesses && git commit -m "new demo batch" && git push   # Vercel redeploys
```

**Before sending anything, open 5 to 10 demo pages and try the bot.** Delete the JSON for any business whose site was
too thin or whose bot answers badly, then re-run step 4.

### What step 1 keeps
- Has a website, is operating, has between 5 and 400 Google reviews (owner-run size).
- Drops franchises and big brands (Jim's, Fantastic, manufacturer listings, etc). Edit `FRANCHISE_KEYWORDS`.
- Add suburbs in `config.py` to widen coverage. Each search returns max 60 results, so more suburbs = more leads.

### Seasons
`step3` picks the season that starts next (Dec-Feb -> autumn campaign, Mar-May -> winter, Jun-Aug -> spring,
Sep-Nov -> summer). Override with `--season`. Offers and prices for each niche and season live in `config.py`;
they're suggested starting points the tradie would change on the call.

---

## Sending playbook

- **Timing:** many Aussie tradies shut down from just before Christmas until mid-January. Send the first batch from mid-Jan,
  pitching the autumn campaign ("get it out before autumn").
- **Volume:** 800 emails over about 2 weeks. Split across 3 warmed inboxes (`--split 3`), around 25 to 30 new emails per
  inbox per day. Don't send them all from one inbox in a day.
- **Sequence:** day 0, day 3, day 7 (columns `body_day0`, `body_day3`, `body_day7`). Stop as soon as anyone replies.
- **Send window:** 7 to 9am Australian time, before they're on the tools (that's about 1:30 to 3:30am IST for Sydney/Melbourne
  in summer, so schedule it).
- **Replies:** you can't call AU numbers, so every next step is a Google Meet or WhatsApp. The demo page already offers both.

## Australian rules (Spam Act 2003), not legal advice
- **Your cold email:** a business email that's openly published on their website can be emailed about something relevant
  to their business (inferred consent). Every email must say who you are and give a working way to opt out; honour
  opt-outs within 5 working days. The template already includes both.
- **The texts to their past customers:** customers they've done work for can usually be messaged about similar services
  (inferred consent from the existing relationship). Every text must identify the business and include an opt-out
  (the template ends with "Reply STOP to opt out"). Don't text people who opted out or who were never customers.
- Check ACMA's current guidance before the first live campaign.
