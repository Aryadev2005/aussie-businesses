import { google } from "@ai-sdk/google";

/**
 * Which AI the chatbot uses:
 * - GOOGLE_GENERATIVE_AI_API_KEY set -> Google Gemini (free key from aistudio.google.com, no card needed)
 * - otherwise -> Vercel AI Gateway (needs a card on the Vercel account to unlock its free credit)
 */
export function chatModel() {
  if (process.env.GOOGLE_GENERATIVE_AI_API_KEY) {
    return google(process.env.GEMINI_MODEL || "gemini-3.5-flash-lite");
  }
  return process.env.CHAT_MODEL || "openai/gpt-4o-mini";
}

export function chatProvider() {
  return process.env.GOOGLE_GENERATIVE_AI_API_KEY ? "gemini" : "vercel-ai-gateway";
}
