import type { TextModel } from "./topic";

/**
 * Writes short, friendly feedback on one 30-second speech.
 *
 * Gemini writes the feedback when it can. If it can't (error, empty answer),
 * we use simple tips built from the speech score, so the visitor always gets
 * something useful. The model is passed in so tests can use a fake one.
 */

export type FeedbackInput = {
  topic: string;
  transcript: string;
  wordsPerMinute: number;
  fillerCount: number;
};

export type FeedbackResult = {
  feedback: string;
  source: "gemini" | "fallback";
};

const NOTHING_HEARD =
  "We didn't hear any words. Check your microphone, then try again and speak clearly.";

// Speaking pace guides: about 120 to 160 words per minute is a comfortable pace.
const SLOW_PACE = 120;
const FAST_PACE = 170;
const MANY_FILLERS = 4;

function buildPrompt(input: FeedbackInput): string {
  return (
    "You are a friendly speaking coach for a student. The student spoke for 30 seconds " +
    `on this topic: "${input.topic}".\n` +
    `Their words per minute: ${input.wordsPerMinute}. Filler words (um, uh, like, you know): ${input.fillerCount}.\n` +
    `What they said: "${input.transcript}"\n\n` +
    "Give feedback in 2 or 3 short sentences. Say one thing they did well and one thing to improve. " +
    "Plain text only, no lists, no headings."
  );
}

// Simple tips based only on the score. Used when Gemini is not available.
function fallbackFeedback(input: FeedbackInput): string {
  const tips: string[] = [];

  if (input.wordsPerMinute < SLOW_PACE) {
    tips.push("Try speaking a little faster so the audience stays with you.");
  } else if (input.wordsPerMinute > FAST_PACE) {
    tips.push("Slow down a little so each point can land.");
  }

  if (input.fillerCount >= MANY_FILLERS) {
    tips.push("Pause quietly instead of saying filler words like um or you know.");
  }

  if (tips.length === 0) {
    tips.push("Good pace and clear speaking. Next, try adding one real example.");
  }

  return tips.join(" ");
}

export async function getSpeechFeedback(
  model: TextModel,
  input: FeedbackInput,
): Promise<FeedbackResult> {
  if (input.transcript.trim().length === 0) {
    return { feedback: NOTHING_HEARD, source: "fallback" };
  }

  try {
    const text = (await model.generate(buildPrompt(input))).trim();
    if (text.length > 0) {
      return { feedback: text, source: "gemini" };
    }
  } catch {
    // Fall through to the simple tips below.
  }

  return { feedback: fallbackFeedback(input), source: "fallback" };
}
