import { describe, expect, it } from "vitest";
import { getImpromptuTopic, type TextModel } from "./topic";

// A fake Gemini: returns the given text, or throws if text is an Error.
function fakeModel(reply: string | Error): TextModel {
  return {
    async generate() {
      if (reply instanceof Error) throw reply;
      return reply;
    },
  };
}

describe("getImpromptuTopic", () => {
  it("returns the topic Gemini gives, from the model source", async () => {
    const result = await getImpromptuTopic(fakeModel("Why do people fear public speaking?"));

    expect(result).toEqual({
      topic: "Why do people fear public speaking?",
      source: "gemini",
    });
  });

  it("removes surrounding quotes and extra spaces", async () => {
    const result = await getImpromptuTopic(fakeModel('  "Describe your ideal weekend."  '));

    expect(result.topic).toBe("Describe your ideal weekend.");
  });

  it("falls back to a built-in topic when Gemini throws", async () => {
    const result = await getImpromptuTopic(fakeModel(new Error("quota exceeded")));

    expect(result.source).toBe("fallback");
    expect(result.topic.length).toBeGreaterThan(0);
  });

  it("falls back when Gemini returns an empty answer", async () => {
    const result = await getImpromptuTopic(fakeModel("   "));

    expect(result.source).toBe("fallback");
  });

  it("falls back when Gemini returns a topic that is too long for 30 seconds", async () => {
    const tooLong = "word ".repeat(80).trim();

    const result = await getImpromptuTopic(fakeModel(tooLong));

    expect(result.source).toBe("fallback");
  });
});
