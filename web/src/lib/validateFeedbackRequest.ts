import type { FeedbackInput } from "./feedback";

/**
 * Checks the body sent to /api/feedback before we use it.
 * Returns the cleaned input, or null if anything is missing or out of range.
 * A 30-second speech is at most about 150 words, so we cap the transcript size.
 */

const MAX_TRANSCRIPT_CHARS = 2000;
const MAX_TOPIC_CHARS = 300;

export function validateFeedbackRequest(body: unknown): FeedbackInput | null {
  if (typeof body !== "object" || body === null) return null;
  const b = body as Record<string, unknown>;

  const { topic, transcript, wordsPerMinute, fillerCount } = b;

  if (typeof topic !== "string" || topic.length === 0 || topic.length > MAX_TOPIC_CHARS) return null;
  if (typeof transcript !== "string" || transcript.length > MAX_TRANSCRIPT_CHARS) return null;
  if (typeof wordsPerMinute !== "number" || !Number.isFinite(wordsPerMinute) || wordsPerMinute < 0) return null;
  if (typeof fillerCount !== "number" || !Number.isInteger(fillerCount) || fillerCount < 0) return null;

  return {
    topic,
    transcript,
    wordsPerMinute: Math.round(wordsPerMinute),
    fillerCount,
  };
}
