import { GoogleGenAI } from "@google/genai";
import type { TextModel } from "./topic";

/**
 * Wraps the Gemini API in the small TextModel interface used by the app.
 * Server-side only: the API key must never be sent to the browser.
 *
 * If no key is set, generate() throws, and callers fall back to built-in text.
 * Set GEMINI_MODEL to change the model without changing code.
 */
export function createGeminiModel(
  apiKey: string | undefined,
  modelName: string = process.env.GEMINI_MODEL ?? "gemini-3.5-flash-lite",
): TextModel {
  if (!apiKey) {
    return {
      async generate() {
        throw new Error("GEMINI_API_KEY is not set");
      },
    };
  }

  const ai = new GoogleGenAI({ apiKey });
  return {
    async generate(prompt: string) {
      const response = await ai.models.generateContent({
        model: modelName,
        contents: prompt,
      });
      return response.text ?? "";
    },
  };
}
