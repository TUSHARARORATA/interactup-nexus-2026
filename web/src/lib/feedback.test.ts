import { describe, expect, it } from "vitest";
import { getSpeechFeedback, type FeedbackInput } from "./feedback";
import type { TextModel } from "./topic";

// A fake Gemini: returns the given text, or throws if reply is an Error.
// It also records every prompt so tests can check what was sent.
function fakeModel(reply: string | Error) {
  const prompts: string[] = [];
  const model: TextModel = {
    async generate(prompt: string) {
      prompts.push(prompt);
      if (reply instanceof Error) throw reply;
      return reply;
    },
  };
  return { model, prompts };
}

const goodSpeech: FeedbackInput = {
  topic: "Describe your ideal weekend.",
  transcript: "My ideal weekend starts with a long walk by the sea and ends with a good book.",
  wordsPerMinute: 140,
  fillerCount: 0,
};

describe("getSpeechFeedback", () => {
  it("returns the feedback Gemini writes, from the gemini source", async () => {
    const { model } = fakeModel("Clear pace and a strong opening. Add one concrete example.");

    const result = await getSpeechFeedback(model, goodSpeech);

    expect(result).toEqual({
      feedback: "Clear pace and a strong opening. Add one concrete example.",
      source: "gemini",
    });
  });

  it("sends the topic, transcript, and score to Gemini", async () => {
    const { model, prompts } = fakeModel("Good job.");

    await getSpeechFeedback(model, { ...goodSpeech, wordsPerMinute: 95, fillerCount: 4 });

    expect(prompts).toHaveLength(1);
    expect(prompts[0]).toContain("Describe your ideal weekend.");
    expect(prompts[0]).toContain("My ideal weekend starts");
    expect(prompts[0]).toContain("95");
    expect(prompts[0]).toContain("4");
  });

  it("says nothing was heard and does not call Gemini when the transcript is empty", async () => {
    const { model, prompts } = fakeModel("should not be used");

    const result = await getSpeechFeedback(model, { ...goodSpeech, transcript: "   " });

    expect(result.source).toBe("fallback");
    expect(result.feedback).toMatch(/didn't hear/i);
    expect(prompts).toHaveLength(0);
  });

  it("falls back to simple tips from the score when Gemini throws", async () => {
    const { model } = fakeModel(new Error("quota exceeded"));

    const result = await getSpeechFeedback(model, { ...goodSpeech, wordsPerMinute: 80 });

    expect(result.source).toBe("fallback");
    expect(result.feedback).toMatch(/faster/i);
  });

  it("falls back when Gemini returns an empty answer", async () => {
    const { model } = fakeModel("   ");

    const result = await getSpeechFeedback(model, goodSpeech);

    expect(result.source).toBe("fallback");
    expect(result.feedback.length).toBeGreaterThan(0);
  });

  it("tells the speaker to slow down when they talk very fast and not on Gemini", async () => {
    const { model } = fakeModel(new Error("offline"));

    const result = await getSpeechFeedback(model, { ...goodSpeech, wordsPerMinute: 200 });

    expect(result.feedback).toMatch(/slow down/i);
  });

  it("asks the speaker to cut filler words when there are many and not on Gemini", async () => {
    const { model } = fakeModel(new Error("offline"));

    const result = await getSpeechFeedback(model, { ...goodSpeech, wordsPerMinute: 140, fillerCount: 6 });

    expect(result.feedback).toMatch(/filler/i);
  });

  it("gives a positive tip when the pace and fillers are fine and not on Gemini", async () => {
    const { model } = fakeModel(new Error("offline"));

    const result = await getSpeechFeedback(model, goodSpeech);

    expect(result.feedback).toMatch(/good/i);
  });
});
