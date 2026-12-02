import { NextResponse } from "next/server";
import { createGeminiModel } from "@/lib/gemini";
import { getImpromptuTopic } from "@/lib/topic";

// With Cache Components on (the default in this Next.js version), route handlers
// run fresh on every request unless they opt in to caching, so each visitor gets
// a new topic.
export async function GET() {
  const model = createGeminiModel(process.env.GEMINI_API_KEY);
  const result = await getImpromptuTopic(model);
  return NextResponse.json(result);
}
