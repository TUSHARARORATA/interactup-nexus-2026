/**
 * Streak ladder for the Speaker Booth.
 *
 * Rules (from the InteractUp design we are reimagining):
 * - A win adds one to the win count. Enough wins move you up a level.
 * - A loss does NOT reset anything. Your wins and level stay saved, and the
 *   next win continues from where the streak paused.
 * - A "win" is a speech with a comfortable pace and few filler words.
 */

export const LEVELS = [
  { name: "Newcomer", minWins: 0 },
  { name: "Rising", minWins: 3 },
  { name: "Speaker", minWins: 6 },
  { name: "Champion", minWins: 10 },
] as const;

export type LevelName = (typeof LEVELS)[number]["name"];

export type StreakState = { wins: number; level: LevelName };
export type Result = "win" | "loss";

const PACE_MIN = 120;
const PACE_MAX = 170;
const MAX_FILLERS_FOR_WIN = 3;

export function startStreak(): StreakState {
  return { wins: 0, level: "Newcomer" };
}

function levelFor(wins: number): LevelName {
  let current: LevelName = LEVELS[0].name;
  for (const level of LEVELS) {
    if (wins >= level.minWins) current = level.name;
  }
  return current;
}

export function recordResult(state: StreakState, result: Result): StreakState {
  if (result === "loss") return state;
  const wins = state.wins + 1;
  return { wins, level: levelFor(wins) };
}

export function isWinningSpeech(input: { wordsPerMinute: number; fillerCount: number }): boolean {
  const paceOk = input.wordsPerMinute >= PACE_MIN && input.wordsPerMinute <= PACE_MAX;
  return paceOk && input.fillerCount <= MAX_FILLERS_FOR_WIN;
}
