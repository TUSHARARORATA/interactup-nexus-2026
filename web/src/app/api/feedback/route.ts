import { NextResponse } from "next/server";
import { createGeminiModel } from "@/lib/gemini";
import { getSpeechFeedback } from "@/lib/feedback";
import { validateFeedbackRequest } from "@/lib/validateFeedbackRequest";

// Runs on the server, so the Gemini key never reaches the browser.
export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Body must be JSON" }, { status: 400 });
  }

  const input = validateFeedbackRequest(body);
  if (!input) {
    return NextResponse.json({ error: "Invalid speech details" }, { status: 400 });
  }

  const model = createGeminiModel(process.env.GEMINI_API_KEY);
  const result = await getSpeechFeedback(model, input);
  return NextResponse.json(result);
}
