import { isWinningSpeech } from "./streak";

/**
 * Helpers for the Speaker Booth screen. All pure, so they are tested directly.
 */

export type ConfidenceLabel = "High" | "Building" | "Keep practising";

// Simple, friendly label shown next to the score. Not a clinical measure.
export function confidenceLabel(score: { wordsPerMinute: number; fillerCount: number; words: number }): ConfidenceLabel {
  if (score.words < 5) return "Keep practising";
  return isWinningSpeech(score) ? "High" : "Building";
}

// Loudness from 0 (silence) to 1 (very loud), from the browser's audio sample.
// Browser audio samples use 128 for silence and 0 or 255 at the extremes.
export function soundLevel(samples: Uint8Array): number {
  if (samples.length === 0) return 0;
  let sumSquares = 0;
  for (const sample of samples) {
    const centred = (sample - 128) / 128;
    sumSquares += centred * centred;
  }
  const rms = Math.sqrt(sumSquares / samples.length);
  return Math.min(1, rms);
}
