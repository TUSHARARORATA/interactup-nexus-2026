import { describe, expect, it } from "vitest";
import { scoreSpeech } from "./scoreSpeech";

describe("scoreSpeech", () => {
  it("counts words and works out words per minute", () => {
    const sixtyWords = Array(60).fill("word").join(" ");

    const result = scoreSpeech(sixtyWords, 30);

    expect(result.words).toBe(60);
    expect(result.wordsPerMinute).toBe(120);
  });

  it("counts filler words case-insensitively and ignores punctuation", () => {
    const result = scoreSpeech("Um, I think, uh, basically it's fine.", 10);

    expect(result.fillerCount).toBe(3);
  });

  it("counts 'you know' as one filler, not two", () => {
    const result = scoreSpeech("you know it is, you know", 10);

    expect(result.fillerCount).toBe(2);
  });

  it("does not count 'like' as a filler, because it is often a normal word", () => {
    const result = scoreSpeech("I like this", 5);

    expect(result.fillerCount).toBe(0);
  });

  it("returns zeros for an empty transcript", () => {
    const result = scoreSpeech("   ", 30);

    expect(result).toEqual({ words: 0, wordsPerMinute: 0, fillerCount: 0 });
  });

  it("rejects a duration of zero or less, because words per minute would be undefined", () => {
    expect(() => scoreSpeech("hello there", 0)).toThrow(RangeError);
    expect(() => scoreSpeech("hello there", -5)).toThrow(RangeError);
  });
});
