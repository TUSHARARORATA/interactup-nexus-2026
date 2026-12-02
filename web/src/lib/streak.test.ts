import { describe, expect, it } from "vitest";
import { isWinningSpeech, recordResult, startStreak, LEVELS } from "./streak";

describe("recordResult (streak ladder)", () => {
  it("starts at Newcomer with no wins", () => {
    expect(startStreak()).toEqual({ wins: 0, level: "Newcomer" });
  });

  it("counts a win", () => {
    const next = recordResult(startStreak(), "win");

    expect(next.wins).toBe(1);
    expect(next.level).toBe("Newcomer");
  });

  it("a loss keeps the wins and the level (losing does not reset your rank)", () => {
    const after2 = recordResult(recordResult(startStreak(), "win"), "win");

    const afterLoss = recordResult(after2, "loss");

    expect(afterLoss.wins).toBe(2);
    expect(afterLoss.level).toBe("Newcomer");
  });

  it("the next win after a loss continues from where the streak paused", () => {
    const paused = recordResult(recordResult(startStreak(), "win"), "win");

    const resumed = recordResult(recordResult(paused, "loss"), "win");

    expect(resumed.wins).toBe(3);
  });

  it("moves up to Rising at 3 wins and Speaker at 6 wins", () => {
    let state = startStreak();
    for (let i = 0; i < 3; i++) state = recordResult(state, "win");
    expect(state.level).toBe("Rising");

    for (let i = 0; i < 3; i++) state = recordResult(state, "win");
    expect(state.level).toBe("Speaker");
  });

  it("exposes the level thresholds in order", () => {
    expect(LEVELS.map((l) => l.name)).toEqual(["Newcomer", "Rising", "Speaker", "Champion"]);
    expect(LEVELS.map((l) => l.minWins)).toEqual([0, 3, 6, 10]);
  });
});

describe("isWinningSpeech", () => {
  it("counts a speech in the comfortable pace range with few fillers as a win", () => {
    expect(isWinningSpeech({ wordsPerMinute: 140, fillerCount: 1 })).toBe(true);
  });

  it("is not a win when the pace is too slow", () => {
    expect(isWinningSpeech({ wordsPerMinute: 90, fillerCount: 0 })).toBe(false);
  });

  it("is not a win when there are too many filler words", () => {
    expect(isWinningSpeech({ wordsPerMinute: 140, fillerCount: 6 })).toBe(false);
  });
});
