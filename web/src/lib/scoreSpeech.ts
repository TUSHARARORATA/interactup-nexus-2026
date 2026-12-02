/**
 * Scores a spoken answer from its transcript and how long it took.
 *
 * Pure function: no browser, no network, no Gemini. Easy to test.
 */

export type SpeechScore = {
  words: number;
  wordsPerMinute: number;
  fillerCount: number;
};

// Single-word fillers. "like" is left out on purpose, because it is
// often a normal word ("I like this").
const FILLER_WORDS = new Set(["um", "uh", "erm", "hmm", "basically", "actually"]);

export function scoreSpeech(transcript: string, seconds: number): SpeechScore {
  if (!Number.isFinite(seconds) || seconds <= 0) {
    throw new RangeError("seconds must be a number greater than 0");
  }

  // Lowercase, and turn punctuation into spaces. Keep apostrophes so "it's" stays one word.
  const tokens = transcript
    .toLowerCase()
    .replace(/[^a-z0-9'\s]/g, " ")
    .split(/\s+/)
    .filter((t) => t.length > 0);

  let fillerCount = 0;
  for (let i = 0; i < tokens.length; i++) {
    if (tokens[i] === "you" && tokens[i + 1] === "know") {
      fillerCount++;
      i++; // skip "know" so the phrase counts once
    } else if (FILLER_WORDS.has(tokens[i])) {
      fillerCount++;
    }
  }

  const words = tokens.length;
  const wordsPerMinute = Math.round((words / seconds) * 60);

  return { words, wordsPerMinute, fillerCount };
}
