import { describe, expect, it } from "vitest";
import { validateFeedbackRequest } from "./validateFeedbackRequest";

const valid = {
  topic: "Describe your ideal weekend.",
  transcript: "My weekend starts with a walk.",
  wordsPerMinute: 132.4,
  fillerCount: 1,
};

describe("validateFeedbackRequest", () => {
  it("accepts a well-formed body and rounds words per minute", () => {
    expect(validateFeedbackRequest(valid)).toEqual({ ...valid, wordsPerMinute: 132 });
  });

  it("rejects a non-object body", () => {
    expect(validateFeedbackRequest(null)).toBeNull();
    expect(validateFeedbackRequest("hello")).toBeNull();
  });

  it("rejects a missing or empty topic", () => {
    expect(validateFeedbackRequest({ ...valid, topic: "" })).toBeNull();
    expect(validateFeedbackRequest({ ...valid, topic: undefined })).toBeNull();
  });

  it("rejects a transcript longer than 2000 characters", () => {
    expect(validateFeedbackRequest({ ...valid, transcript: "a".repeat(2001) })).toBeNull();
  });

  it("rejects a negative or non-numeric pace", () => {
    expect(validateFeedbackRequest({ ...valid, wordsPerMinute: -1 })).toBeNull();
    expect(validateFeedbackRequest({ ...valid, wordsPerMinute: "fast" })).toBeNull();
    expect(validateFeedbackRequest({ ...valid, wordsPerMinute: Infinity })).toBeNull();
  });

  it("rejects a filler count that is not a whole number", () => {
    expect(validateFeedbackRequest({ ...valid, fillerCount: 1.5 })).toBeNull();
    expect(validateFeedbackRequest({ ...valid, fillerCount: -2 })).toBeNull();
  });
});
