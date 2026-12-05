import { generateText } from "ai";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** GET /api/health -> tells you whether the chatbot's AI is live or on the backup mode. */
export async function GET() {
  try {
    const { text } = await generateText({
      model: process.env.CHAT_MODEL || "openai/gpt-4o-mini",
      prompt: "Reply with the single word: ok",
      maxOutputTokens: 5,
    });
    return Response.json({ ai: "on", reply: text.trim() });
  } catch (err) {
    return Response.json({ ai: "error", reason: String((err as Error)?.message ?? err).slice(0, 300) });
  }
}
