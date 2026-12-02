import { describe, expect, it } from "vitest";
import { confidenceLabel, soundLevel } from "./booth";

describe("confidenceLabel", () => {
  it("is High for a clean, well-paced speech", () => {
    expect(confidenceLabel({ wordsPerMinute: 140, fillerCount: 1, words: 70 })).toBe("High");
  });

  it("is Building when pace or fillers need work", () => {
    expect(confidenceLabel({ wordsPerMinute: 95, fillerCount: 2, words: 48 })).toBe("Building");
  });

  it("is Keep practising when almost nothing was said", () => {
    expect(confidenceLabel({ wordsPerMinute: 0, fillerCount: 0, words: 0 })).toBe("Keep practising");
  });
});

describe("soundLevel", () => {
  it("is 0 for silence (every sample at the middle value 128)", () => {
    expect(soundLevel(new Uint8Array([128, 128, 128, 128]))).toBe(0);
  });

  it("is close to 1 for a very loud signal", () => {
    const loud = new Uint8Array([255, 0, 255, 0]);
    expect(soundLevel(loud)).toBeGreaterThan(0.9);
  });

  it("is between 0 and 1 for a normal voice", () => {
    const voice = new Uint8Array([140, 116, 150, 110]);
    const level = soundLevel(voice);
    expect(level).toBeGreaterThan(0);
    expect(level).toBeLessThan(1);
  });

  it("returns 0 for an empty buffer", () => {
    expect(soundLevel(new Uint8Array([]))).toBe(0);
  });
});
