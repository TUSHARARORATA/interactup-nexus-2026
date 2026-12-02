"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { scoreSpeech, type SpeechScore } from "@/lib/scoreSpeech";

const SPEECH_SECONDS = 30;
const FALLBACK_TOPIC = "Describe a small thing that made you smile this week.";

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

  const recognitionRef = useRef<Recognition | null>(null);
  const finalTextRef = useRef("");
  const timerRef = useRef<number | null>(null);
  // Refs (not state) so the timer callback always reads the latest values.
  const topicRef = useRef("");
  const typedRef = useRef("");

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    recognitionRef.current = null;
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  // Stop the microphone and timer if the visitor leaves the page.
  useEffect(() => stopListening, [stopListening]);

  const finishSpeech = useCallback(async (spokenText: string) => {
    setPhase("scoring");
    const spokenScore = scoreSpeech(spokenText, SPEECH_SECONDS);
    setScore(spokenScore);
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
  }, []);

  const startSpeech = useCallback(async () => {
    setMessage("");
    setScore(null);
    setFeedback(null);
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
        void finishSpeech(spoken);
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
  }, [finishSpeech, stopListening]);

  const finishTyped = useCallback(() => {
    stopListening();
    setSecondsLeft(0);
    void finishSpeech(typedRef.current);
  }, [finishSpeech, stopListening]);

  return (
    <main>
      <p>
        <Link href="/">Back to home</Link>
      </p>
      <h1>30-second speaker challenge</h1>
      <p className="lead">
        You get a topic and 30 seconds to speak. We count your pace and filler words,
        then give you tips.
      </p>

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

          {supportsSpeech && transcript && (
            <p aria-label="What we heard">{transcript}</p>
          )}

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
          <ul>
            <li>Words per minute: {score.wordsPerMinute}</li>
            <li>Filler words (um, uh, like, you know): {score.fillerCount}</li>
            <li>Words spoken: {score.words}</li>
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
