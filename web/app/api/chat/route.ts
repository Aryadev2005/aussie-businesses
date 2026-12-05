import { generateText } from "ai";
import { getBusiness, keywordAnswer, type Business } from "@/lib/businesses";

export const runtime = "nodejs";

type Msg = { role: "user" | "assistant"; content: string };

function systemPrompt(b: Business) {
  return `You are the website assistant for ${b.name}, a ${b.nicheLabel} business in ${b.city}, Australia.
Answer customer questions using ONLY the business information below. Write like a friendly Aussie tradie's front desk: short, plain, helpful (2-4 sentences).
Rules:
- Never invent prices, licences, warranties, suburbs or services that are not in the information. If you don't know, say the team will confirm and offer to take their details.
- When someone wants a quote or booking, ask for their name, suburb and best phone number.
- ${b.phone ? `The business phone number is ${b.phone}.` : "Don't make up a phone number."}
- Current seasonal offer for past customers: ${b.offer.name}: ${b.offer.deal}. Mention it only if relevant.

BUSINESS INFORMATION (scraped from ${b.website}):
Title: ${b.knowledge.title}
Headings: ${b.knowledge.headings.join(" | ")}
${b.knowledge.text}`;
}

export async function POST(req: Request) {
  let body: { slug?: string; messages?: Msg[] };
  try {
    body = await req.json();
  } catch {
    return Response.json({ error: "Bad request" }, { status: 400 });
  }
  const b = body.slug ? getBusiness(body.slug) : null;
  if (!b) return Response.json({ error: "Unknown business" }, { status: 404 });

  // Keep demos cheap and abuse-resistant: last 10 turns, 500 chars each.
  const messages = (body.messages ?? [])
    .filter((m) => (m.role === "user" || m.role === "assistant") && typeof m.content === "string")
    .slice(-10)
    .map((m) => ({ role: m.role, content: m.content.slice(0, 500) }));
  const lastUser = [...messages].reverse().find((m) => m.role === "user");
  if (!lastUser) return Response.json({ error: "No question" }, { status: 400 });

  const hasGateway = !!process.env.AI_GATEWAY_API_KEY || !!process.env.VERCEL_OIDC_TOKEN;
  if (!hasGateway) {
    return Response.json({ reply: keywordAnswer(b, lastUser.content), mode: "keyword" });
  }

  try {
    const { text } = await generateText({
      model: process.env.CHAT_MODEL || "openai/gpt-4o-mini",
      system: systemPrompt(b),
      messages,
      maxOutputTokens: 300,
    });
    return Response.json({ reply: text, mode: "ai" });
  } catch (err) {
    console.error("chat error", err);
    return Response.json({ reply: keywordAnswer(b, lastUser.content), mode: "keyword" });
  }
}
