import { generateText } from "ai";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** GET /api/health -> tells you whether the chatbot's AI is live or on the backup mode. */
export async function GET() {
  const hasGateway = !!process.env.AI_GATEWAY_API_KEY || !!process.env.VERCEL_OIDC_TOKEN;
  if (!hasGateway) return Response.json({ ai: "off", reason: "no AI Gateway credentials in this deployment" });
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
