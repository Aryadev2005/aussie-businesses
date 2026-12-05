import fs from "node:fs";
import path from "node:path";

export type Offer = { name: string; deal: string; hook: string };

export type Business = {
  slug: string;
  name: string;
  niche: "landscaper" | "roofer" | "aircon";
  nicheLabel: string;
  city: string;
  address: string;
  phone: string;
  website: string;
  ownerFirstName: string;
  rating: number | null;
  reviews: number | null;
  season: "summer" | "autumn" | "winter" | "spring";
  offer: Offer;
  sms: string;
  avgJobValue: number;
  services: string[];
  suggestedQuestions: string[];
  knowledge: { title: string; headings: string[]; text: string };
};

const DIR = path.join(process.cwd(), "data", "businesses");

export function getBusiness(slug: string): Business | null {
  if (!/^[a-z0-9-]+$/.test(slug)) return null;
  const file = path.join(DIR, `${slug}.json`);
  if (!fs.existsSync(file)) return null;
  return JSON.parse(fs.readFileSync(file, "utf8")) as Business;
}

export function listSlugs(): string[] {
  if (!fs.existsSync(DIR)) return [];
  return fs
    .readdirSync(DIR)
    .filter((f) => f.endsWith(".json"))
    .map((f) => f.replace(/\.json$/, ""));
}

/** Public view of a business: everything except the raw site text. */
export function publicView(b: Business) {
  const { knowledge, ...rest } = b;
  return rest;
}
export type PublicBusiness = ReturnType<typeof publicView>;

/** A site sentence that reads like a sentence, not menu/nav text. */
function cleanSentence(s: string): boolean {
  const words = s.trim().split(/\s+/);
  if (words.length < 6 || words.length > 35) return false;
  if (!/[.!]$/.test(s.trim())) return false; // skip the site's own FAQ questions
  // nav text is mostly Capitalised Words in a row
  const caps = words.filter((w) => /^[A-Z]/.test(w)).length;
  if (caps / words.length > 0.5) return false;
  return /\b(we|our|we're|we've|you|your)\b/i.test(s);
}

/**
 * No-LLM fallback. Answers the common questions from structured facts and only
 * quotes the website when it finds a clean, relevant sentence.
 */
export function keywordAnswer(b: Business, question: string): string {
  const q = question.toLowerCase();
  const who = b.ownerFirstName ? `${b.ownerFirstName} or the team` : "the team";
  const call = b.phone ? ` You can also call ${b.phone}.` : "";
  const details = `Pop your name, suburb and best number here and ${who} will get back to you today.${call}`;
  const text = b.knowledge.text;

  if (/\b(price|cost|how much|charge|rates?|quote|expensive|cheap)\b/.test(q)) {
    return `Every job's a bit different, so ${b.name} gives you a proper quote rather than guessing. ${details}`;
  }
  if (/\b(licen[cs]ed|licen[cs]e|insured|insurance|qualified|accredited)\b/.test(q)) {
    const lic = /licen[cs]ed/i.test(text), ins = /insured/i.test(text);
    if (lic || ins) return `Yes, we're ${[lic && "fully licensed", ins && "insured"].filter(Boolean).join(" and ")}. ${details}`;
    return `${b.name} can send through licence details with your quote. ${details}`;
  }
  const placeAsk = /\b(service|cover|come to|work in|go to|in|to|near)\s+[A-Z][a-z]+/.test(question);
  if (placeAsk || /\b(suburb|area|areas|come to|cover|service my|near|travel|located|where)\b/.test(q)) {
    const suburb = question.match(/\b(?:in|to|at|service|cover|near)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)/)?.[1];
    if (suburb && text.toLowerCase().includes(suburb.toLowerCase())) {
      return `Yes, we cover ${suburb}. ${details}`;
    }
    return `We work right across ${b.city} and surrounding suburbs. Let me know your suburb and we'll confirm. ${details}`;
  }
  if (/\b(book|available|availability|this week|today|tomorrow|urgent|asap|when can)\b/.test(q)) {
    return `We'll do our best to fit you in quickly. ${details}`;
  }

  // "Do you do X?" -> check our detected services and the site text
  const stop = new Set(
    "the a an and or of to in on for do you your is are can i my me we it how what much does with at be this that do".split(" "),
  );
  const words = q.replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter((w) => w.length > 3 && !stop.has(w));
  const service = b.services.find((s) => words.some((w) => s.includes(w) || w.includes(s.split(" ")[0])));
  if (service) {
    return `Yes, we do ${service} work. ${details}`;
  }
  const sentences = text.split(/(?<=[.!?])\s+/).filter(cleanSentence);
  const best = sentences
    .map((s) => ({ s, score: words.filter((w) => s.toLowerCase().includes(w)).length }))
    .filter((x) => x.score > 0)
    .sort((a, c) => c.score - a.score)[0];
  if (best) return `${best.s}\n\n${details}`;
  return `Good question. ${b.name} can give you the exact answer. ${details}`;
}
