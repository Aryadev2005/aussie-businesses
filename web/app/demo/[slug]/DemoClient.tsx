"use client";

import { useEffect, useRef, useState } from "react";
import type { PublicBusiness } from "@/lib/businesses";

type Msg = { role: "user" | "assistant"; content: string };

const ACCENT: Record<string, string> = {
  landscaper: "#2f7d4a",
  roofer: "#c2410c",
  aircon: "#1d6fd8",
};

const SEASON_LABEL: Record<string, string> = {
  summer: "summer",
  autumn: "autumn",
  winter: "winter",
  spring: "spring",
};

function aud(n: number) {
  return "$" + Math.round(n).toLocaleString("en-AU");
}

export default function DemoClient({
  b,
  bookingUrl,
  whatsapp,
}: {
  b: PublicBusiness;
  bookingUrl: string;
  whatsapp: string;
}) {
  const accent = ACCENT[b.niche] ?? "#1d6fd8";
  const season = SEASON_LABEL[b.season];
  const greeting = `G'day! I'm the ${b.name} assistant. Ask me anything about our ${b.nicheLabel} work${
    b.city ? ` around ${b.city}` : ""
  }, or get a quote.`;

  return (
    <div className="page" style={{ ["--accent" as string]: accent }}>
      <header className="topbar">
        <span className="brand">Codzo</span>
        <span className="private">Private demo for {b.name}</span>
      </header>

      <section className="hero">
        <p className="eyebrow">
          Built for {b.name} · {b.city}
          {b.rating ? ` · ${b.rating}★ from ${b.reviews} Google reviews` : ""}
        </p>
        <h1>Your past customers are your easiest {season} jobs.</h1>
        <p className="lede">
          I trained a chatbot on your website, then used it to plan a text to everyone you&apos;ve done a job for.
          Try the bot, see the text, and run your own numbers below.
        </p>
      </section>

      <section className="grid">
        <Chat slug={b.slug} greeting={greeting} suggestions={b.suggestedQuestions} />
        <Phone b={b} />
      </section>

      <Calculator b={b} />

      <section className="card how">
        <h2>How it would work for {b.name}</h2>
        <ol>
          <li>
            <strong>We pull in your past customers</strong> from Tradify, ServiceM8, Fergus, a spreadsheet or your phone
            contacts. You don&apos;t have to tidy anything up.
          </li>
          <li>
            <strong>The {b.offer.name} text goes out under your business name.</strong> You approve the wording first.
            Replies go to your bot, which answers questions and books them into a time.
          </li>
          <li>
            <strong>You just turn up and do the job.</strong> Then we run it again next season with a new offer.
          </li>
        </ol>
        <p className="fine">
          Only people who&apos;ve been your customers get a message, every text says who it&apos;s from and includes a
          STOP opt-out, in line with Australia&apos;s Spam Act 2003.
        </p>
      </section>

      <section className="cta card">
        <h2>Want this sent out before {season}?</h2>
        <p>15 minutes on Google Meet. I&apos;ll show you how it goes out from your number and what it&apos;d cost.</p>
        <div className="cta-row">
          {bookingUrl && (
            <a className="btn" href={bookingUrl} target="_blank" rel="noreferrer">
              Book a 15-min Google Meet
            </a>
          )}
          <a
            className="btn ghost"
            href={`https://wa.me/${whatsapp}?text=${encodeURIComponent(
              `Hi Aryadev, I tried the ${b.name} demo. Keen to chat about the ${b.offer.name}.`,
            )}`}
            target="_blank"
            rel="noreferrer"
          >
            Message me on WhatsApp
          </a>
        </div>
      </section>

      <footer className="foot">Built by Codzo · codzo.in · This page is private to {b.name}.</footer>
    </div>
  );
}

function Chat({ slug, greeting, suggestions }: { slug: string; greeting: string; suggestions: string[] }) {
  const [messages, setMessages] = useState<Msg[]>([{ role: "assistant", content: greeting }]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logRef.current?.scrollTo({ top: logRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  async function send(text: string) {
    const q = text.trim();
    if (!q || busy) return;
    const next: Msg[] = [...messages, { role: "user", content: q }];
    setMessages(next);
    setInput("");
    setBusy(true);
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ slug, messages: next.slice(1) }),
      });
      const data = await res.json();
      setMessages([...next, { role: "assistant", content: data.reply ?? "Sorry, something went wrong. Try again?" }]);
    } catch {
      setMessages([...next, { role: "assistant", content: "Sorry, I couldn't connect. Try again in a sec." }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card chat">
      <div className="card-head">
        <span className="dot" /> Your website assistant
        <span className="tag">Trained on your site</span>
      </div>
      <div className="log" ref={logRef}>
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            {m.content}
          </div>
        ))}
        {busy && <div className="bubble assistant typing">…</div>}
      </div>
      <div className="chips">
        {suggestions.map((s) => (
          <button key={s} onClick={() => send(s)} disabled={busy}>
            {s}
          </button>
        ))}
      </div>
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask like a customer would…"
          maxLength={500}
        />
        <button className="btn" disabled={busy || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}

function Phone({ b }: { b: PublicBusiness }) {
  const sms = b.sms.replace("{first_name}", "Sarah");
  return (
    <div className="card phone-card">
      <div className="card-head">
        <span className="dot" /> The text your past customers get
        <span className="tag">{b.offer.name}</span>
      </div>
      <div className="phone">
        <div className="phone-top">{b.name}</div>
        <div className="sms in">{sms}</div>
        <div className="sms out">YES 👍 Thursday arvo works</div>
        <div className="sms in">
          Legend, Sarah! You&apos;re booked for Thursday between 1 and 3pm. We&apos;ll text you when we&apos;re on the
          way.
        </div>
      </div>
      <p className="fine">
        Replies are handled by your bot, so you&apos;re not stuck on your phone answering 50 texts between jobs.
      </p>
    </div>
  );
}

function Calculator({ b }: { b: PublicBusiness }) {
  const [customers, setCustomers] = useState(800);
  const [rate, setRate] = useState(3);
  const [value, setValue] = useState(b.avgJobValue);
  const jobs = Math.round((customers * rate) / 100);
  const revenue = jobs * value;

  return (
    <section className="card calc">
      <h2>What one text could bring in</h2>
      <p className="fine">Your numbers. Drag the sliders to match your business.</p>
      <div className="calc-grid">
        <label>
          <span>Past customers you could text</span>
          <strong>{customers.toLocaleString("en-AU")}</strong>
          <input type="range" min={100} max={3000} step={50} value={customers} onChange={(e) => setCustomers(+e.target.value)} />
        </label>
        <label>
          <span>% who book</span>
          <strong>{rate}%</strong>
          <input type="range" min={1} max={15} step={1} value={rate} onChange={(e) => setRate(+e.target.value)} />
        </label>
        <label>
          <span>Avg value per booking (incl. extra work found)</span>
          <strong>{aud(value)}</strong>
          <input type="range" min={100} max={3000} step={25} value={value} onChange={(e) => setValue(+e.target.value)} />
        </label>
      </div>
      <div className="result">
        <div>
          <span>Booked jobs</span>
          <strong>{jobs}</strong>
        </div>
        <div>
          <span>Work from one {b.season} text</span>
          <strong>{aud(revenue)}</strong>
        </div>
        <div>
          <span>Spent on ads to get them</span>
          <strong>$0</strong>
        </div>
      </div>
      <p className="fine">Estimates only, not a promise. No ad spend: these are people who already know your work.</p>
    </section>
  );
}
