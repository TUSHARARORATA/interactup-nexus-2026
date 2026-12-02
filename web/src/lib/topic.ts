/**
 * Gets a short impromptu speaking topic.
 *
 * The AI model is passed in (not created here), so tests can use a fake one.
 * If the model fails, returns nothing useful, or gives something too long to
 * speak about in 30 seconds, we fall back to a built-in topic.
 * The visitor never sees an error.
 */

export interface TextModel {
  generate(prompt: string): Promise<string>;
}

export type TopicResult = {
  topic: string;
  source: "gemini" | "fallback";
};

const MAX_TOPIC_WORDS = 25;

export const FALLBACK_TOPICS = [
  "Describe a small thing that made you smile this week.",
  "What is one skill you wish you had learned earlier, and why?",
  "Should students be paid for doing internships? Argue one side.",
  "Explain your favourite food to someone who has never tried it.",
  "What would you change about your city if you were in charge for a day?",
  "Why is it hard to say 'I don't know' in front of others?",
];

const PROMPT =
  "Give me ONE fun, friendly impromptu speaking topic for a student to talk about for 30 seconds. " +
  "Reply with the topic only: one sentence, under 20 words, no quotes, no numbering.";

function cleanTopic(raw: string): string {
  // Trim spaces, then strip straight or curly quotes around the topic.
  return raw.trim().replace(/^["'\u201c\u2018]+|["'\u201d\u2019]+$/g, "").trim();
}

function pickFallback(random: () => number): TopicResult {
  const index = Math.floor(random() * FALLBACK_TOPICS.length) % FALLBACK_TOPICS.length;
  return { topic: FALLBACK_TOPICS[index], source: "fallback" };
}

export async function getImpromptuTopic(
  model: TextModel,
  random: () => number = Math.random,
): Promise<TopicResult> {
  try {
    const topic = cleanTopic(await model.generate(PROMPT));
    const wordCount = topic.split(/\s+/).filter(Boolean).length;

    if (topic.length === 0 || wordCount > MAX_TOPIC_WORDS) {
      return pickFallback(random);
    }
    return { topic, source: "gemini" };
  } catch {
    return pickFallback(random);
  }
}
