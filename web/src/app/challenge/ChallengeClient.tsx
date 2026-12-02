"use client";

import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { scoreSpeech, type SpeechScore } from "@/lib/scoreSpeech";
import { confidenceLabel, soundLevel } from "@/lib/booth";
import { isWinningSpeech, recordResult, startStreak, type StreakState } from "@/lib/streak";

const SPEECH_SECONDS = 30;
const FALLBACK_TOPIC = "Describe a small thing that made you smile this week.";
const STREAK_KEY = "interactup-streak";

// Minimal types for the browser's speech recognition (not in every TypeScript lib).
type RecognitionEvent = {
  resultIndex: number;
  results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }>;
};
type Recognition = {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: RecognitionEvent) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  start(): void;
  stop(): void;
};
type RecognitionConstructor = new () => Recognition;

type Phase = "idle" | "loading-topic" | "speaking" | "scoring" | "done";

type Feedback = { feedback: string; source: "gemini" | "fallback" };

function getRecognitionConstructor(): RecognitionConstructor | null {
  const w = window as unknown as {
    SpeechRecognition?: RecognitionConstructor;
    webkitSpeechRecognition?: RecognitionConstructor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

// Turns the saved text into a streak. Anything unexpected falls back to a fresh start.
function parseStreak(raw: string | null): StreakState {
  if (!raw) return startStreak();
  try {
    const parsed = JSON.parse(raw) as Partial<StreakState>;
    if (typeof parsed.wins === "number" && Number.isInteger(parsed.wins) && parsed.wins >= 0 && typeof parsed.level === "string") {
      return { wins: parsed.wins, level: parsed.level as StreakState["level"] };
    }
  } catch {
    // Corrupt value: start fresh.
  }
  return startStreak();
}

function readRawStreak(): string | null {
  try {
    return window.localStorage.getItem(STREAK_KEY);
  } catch {
    return null; // Storage blocked: the streak only lasts for this visit.
  }
}

// Lets React re-read the saved streak whenever it changes in this browser.
const STREAK_EVENT = "interactup-streak-change";
function subscribeToStreak(onChange: () => void): () => void {
  window.addEventListener(STREAK_EVENT, onChange);
  return () => window.removeEventListener(STREAK_EVENT, onChange);
}

export default function ChallengeClient() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [topic, setTopic] = useState("");
  const [secondsLeft, setSecondsLeft] = useState(SPEECH_SECONDS);
  const [transcript, setTranscript] = useState("");
  const [typedSpeech, setTypedSpeech] = useState("");
  const [supportsSpeech, setSupportsSpeech] = useState(true);
  const [score, setScore] = useState<SpeechScore | null>(null);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [message, setMessage] = useState("");
  const rawStreak = useSyncExternalStore(subscribeToStreak, readRawStreak, () => null);
  const streak = useMemo(() => parseStreak(rawStreak), [rawStreak]);
  const [lastResult, setLastResult] = useState<"win" | "loss" | null>(null);

  const recognitionRef = useRef<Recognition | null>(null);
  const finalTextRef = useRef("");
  const timerRef = useRef<number | null>(null);
  // Refs (not state) so the timer callback always reads the latest values.
  const topicRef = useRef("");
  const typedRef = useRef("");

  // Waveform (visual only): microphone stream, audio analyser, canvas drawing loop.
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const frameRef = useRef<number | null>(null);

  const stopWaveform = useCallback(() => {
    if (frameRef.current !== null) cancelAnimationFrame(frameRef.current);
    frameRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    void audioCtxRef.current?.close();
    audioCtxRef.current = null;
    analyserRef.current = null;
  }, []);

  const startWaveform = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ctx = new AudioContext();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      ctx.createMediaStreamSource(stream).connect(analyser);
      streamRef.current = stream;
      audioCtxRef.current = ctx;
      analyserRef.current = analyser;

      const samples = new Uint8Array(analyser.fftSize);
      const draw = () => {
        const canvas = canvasRef.current;
        const context = canvas?.getContext("2d");
        if (canvas && context && analyserRef.current) {
          analyserRef.current.getByteTimeDomainData(samples);
          const level = soundLevel(samples);
          context.clearRect(0, 0, canvas.width, canvas.height);
          const bars = 32;
          const barWidth = canvas.width / bars;
          for (let i = 0; i < bars; i++) {
            const wobble = 0.5 + 0.5 * Math.sin(i * 0.9 + Date.now() / 150);
            const height = Math.max(4, level * wobble * canvas.height);
            context.fillStyle = "#ffd166";
            context.fillRect(i * barWidth + 2, (canvas.height - height) / 2, barWidth - 4, height);
          }
        }
        frameRef.current = requestAnimationFrame(draw);
      };
      frameRef.current = requestAnimationFrame(draw);
    } catch {
      // No microphone permission: the booth still works, just without the waveform.
    }
  }, []);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    recognitionRef.current = null;
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    stopWaveform();
  }, [stopWaveform]);

  // Stop the microphone, waveform and timer if the visitor leaves the page.
  useEffect(() => stopListening, [stopListening]);

  const finishSpeech = useCallback((spokenText: string) => {
    setPhase("scoring");
    const spokenScore = scoreSpeech(spokenText, SPEECH_SECONDS);
    setScore(spokenScore);

    const result = isWinningSpeech(spokenScore) ? "win" : "loss";
    setLastResult(result);
    const next = recordResult(parseStreak(readRawStreak()), result);
    try {
      window.localStorage.setItem(STREAK_KEY, JSON.stringify(next));
      window.dispatchEvent(new Event(STREAK_EVENT));
    } catch {
      // Storage blocked: the streak only lasts for this visit.
    }

    void (async () => {
      try {
        const response = await fetch("/api/feedback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            topic: topicRef.current,
            transcript: spokenText,
            wordsPerMinute: spokenScore.wordsPerMinute,
            fillerCount: spokenScore.fillerCount,
          }),
        });
        if (!response.ok) throw new Error(`Feedback request failed: ${response.status}`);
        setFeedback((await response.json()) as Feedback);
      } catch {
        setFeedback({
          feedback: "We could not get feedback right now. Your score is still shown above.",
          source: "fallback",
        });
      }
      setPhase("done");
    })();
  }, []);

  const startSpeech = useCallback(async () => {
    setMessage("");
    setScore(null);
    setFeedback(null);
    setLastResult(null);
    setTranscript("");
    setTypedSpeech("");
    typedRef.current = "";
    finalTextRef.current = "";
    setSecondsLeft(SPEECH_SECONDS);
    setPhase("loading-topic");

    try {
      const response = await fetch("/api/topic");
      const data = (await response.json()) as { topic: string };
      topicRef.current = data.topic;
    } catch {
      topicRef.current = FALLBACK_TOPIC;
    }
    setTopic(topicRef.current);

    const Recognition = getRecognitionConstructor();
    setSupportsSpeech(Recognition !== null);
    setPhase("speaking");
    void startWaveform();

    const startedAt = Date.now();
    timerRef.current = window.setInterval(() => {
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      const left = Math.max(0, SPEECH_SECONDS - elapsed);
      setSecondsLeft(left);
      if (left === 0) {
        // Use the microphone words if we got any; otherwise use what was typed.
        const spoken = finalTextRef.current.trim() || typedRef.current;
        stopListening();
        setTranscript(spoken);
        finishSpeech(spoken);
      }
    }, 250);

    if (Recognition) {
      const recognition = new Recognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = "en-US";
      recognition.onresult = (event) => {
        let finalText = finalTextRef.current;
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const result = event.results[i];
          if (result.isFinal) finalText += `${result[0].transcript} `;
          else interim += result[0].transcript;
        }
        finalTextRef.current = finalText;
        setTranscript((finalText + interim).trim());
      };
      recognition.onerror = (event) => {
        setMessage(`Microphone problem (${event.error}). You can type your speech instead.`);
        setSupportsSpeech(false);
      };
      recognitionRef.current = recognition;
      recognition.start();
    }
  }, [finishSpeech, startWaveform, stopListening]);

  const finishTyped = useCallback(() => {
    stopListening();
    setSecondsLeft(0);
    finishSpeech(typedRef.current);
  }, [finishSpeech, stopListening]);

  // Live pace and filler counts while speaking. Elapsed time is never below 1 second.
  const elapsedSeconds = Math.max(1, SPEECH_SECONDS - secondsLeft);
  const liveScore = transcript ? scoreSpeech(transcript, elapsedSeconds) : null;

  return (
    <main>
      <p>
        <Link href="/">Back to home</Link>
      </p>
      <h1>30-second Speaker Booth</h1>
      <p className="lead">
        You get a topic and 30 seconds to speak. We count your pace and filler words, then give you tips.
      </p>

      <section className="panel" aria-labelledby="streak-heading">
        <h2 id="streak-heading">Your streak</h2>
        <p>
          Level: <strong>{streak.level}</strong> · Wins: <strong>{streak.wins}</strong>
        </p>
        <p className="lead">Losing never resets your rank. Your next win picks up where you paused.</p>
      </section>

      {phase === "idle" && (
        <button type="button" className="button" onClick={startSpeech}>
          Start challenge
        </button>
      )}

      {phase === "loading-topic" && <p role="status">Getting your topic...</p>}

      {(phase === "speaking" || phase === "scoring" || phase === "done") && topic && (
        <section className="panel" aria-labelledby="topic-heading">
          <h2 id="topic-heading">Your topic</h2>
          <p className="topic">{topic}</p>
        </section>
      )}

      {phase === "speaking" && (
        <section className="panel" aria-labelledby="timer-heading">
          <h2 id="timer-heading">Time left</h2>
          <p className="timer" aria-live="polite" data-testid="seconds-left">
            {secondsLeft}
          </p>

          <canvas
            ref={canvasRef}
            width={640}
            height={80}
            aria-hidden="true"
            style={{ width: "100%", height: 80, marginBottom: 12 }}
          />

          <h3>Live diagnostics</h3>
          <ul>
            <li>Pace: {liveScore ? `${liveScore.wordsPerMinute} words per minute` : "waiting for words"}</li>
            <li>Filler words: {liveScore ? liveScore.fillerCount : 0}</li>
          </ul>

          {supportsSpeech ? (
            <p>Speak now. Your words appear below as you talk.</p>
          ) : (
            <label>
              Type what you said (your browser cannot listen):
              <textarea
                value={typedSpeech}
                onChange={(e) => {
                  typedRef.current = e.target.value;
                  setTypedSpeech(e.target.value);
                }}
                rows={5}
              />
            </label>
          )}

          {supportsSpeech && transcript && <p aria-label="What we heard">{transcript}</p>}

          {!supportsSpeech && (
            <button type="button" className="button secondary" onClick={finishTyped}>
              Done
            </button>
          )}
        </section>
      )}

      {phase === "scoring" && <p role="status">Checking your speech...</p>}

      {phase === "done" && score && (
        <section className="panel" aria-labelledby="result-heading">
          <h2 id="result-heading">Your result</h2>
          <p>
            {lastResult === "win"
              ? "Win! That counts towards your streak."
              : "Not a win this time. Your streak is safe, so try again."}
          </p>
          <ul>
            <li>Words per minute: {score.wordsPerMinute}</li>
            <li>Filler words (um, uh, like, you know): {score.fillerCount}</li>
            <li>Words spoken: {score.words}</li>
            <li>Confidence: {confidenceLabel(score)}</li>
          </ul>
          {feedback && (
            <>
              <h3>Coach feedback</h3>
              <p>{feedback.feedback}</p>
            </>
          )}
          <button type="button" className="button" onClick={startSpeech}>
            Try another topic
          </button>
        </section>
      )}

      {message && (
        <p role="alert" className="alert">
          {message}
        </p>
      )}
    </main>
  );
}
