import Link from "next/link";
import { LEVELS } from "@/lib/streak";

// Facts below are taken from the public InteractUp website (www.interactup.in).
const PILLARS = [
  {
    title: "Supportive peer network",
    text: "Students, MBAs, CAs and creatives connect as genuine peers, with no card-swapping ego.",
  },
  {
    title: "Fearless impromptu speaking",
    text: "Weekly fluency batches help you beat stage fear one short speech at a time.",
  },
  {
    title: "Wellness and real friendships",
    text: "Small wellness circles that give support and lasting friendships.",
  },
];

export default function Home() {
  return (
    <main className="page">
      <header>
        <p className="eyebrow">InteractUp Nexus</p>
        <h1>You don&apos;t have to be great to start. You have to start to be great.</h1>
        <p className="lead">
          InteractUp is a free, supportive community for students who want to conquer stage fear and
          master public speaking. This is our reimagined front door: practise, track your progress, and
          find your circle.
        </p>
        <p>
          <Link className="button" href="/challenge">
            Try the 30-second Speaker Booth
          </Link>
          <a className="button secondary" href="https://www.interactup.in" rel="noopener noreferrer">
            Join the community
          </a>
        </p>
      </header>

      <section className="panel" aria-labelledby="pillars-heading">
        <h2 id="pillars-heading">Three pillars</h2>
        <ul className="pillars">
          {PILLARS.map((pillar) => (
            <li key={pillar.title}>
              <h3>{pillar.title}</h3>
              <p>{pillar.text}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel" aria-labelledby="booth-heading">
        <h2 id="booth-heading">The 30-second Speaker Booth</h2>
        <p>
          Get a spontaneous topic, speak for 30 seconds, and get an instant scorecard for your pace and
          filler words, with coaching tips written by Gemini.
        </p>
        <Link className="button" href="/challenge">
          Start the challenge
        </Link>
      </section>

      <section className="panel" aria-labelledby="ladder-heading">
        <h2 id="ladder-heading">Streak ladder</h2>
        <p>
          Every good speech is a win. Losing never resets your rank: your wins stay saved, and your next
          win picks up where you paused.
        </p>
        <ol className="ladder">
          {LEVELS.map((level) => (
            <li key={level.name}>
              <strong>{level.name}</strong>
              <span>{level.minWins === 0 ? "Start here" : `${level.minWins}+ wins`}</span>
            </li>
          ))}
        </ol>
      </section>

      <footer className="footer">
        <p>
          Community facts from interactup.in: over 5,000 members online, and 300+ students helped to beat
          stage anxiety.
        </p>
        <p>
          Built for InteractUp Nexus Round 1. Source code:{" "}
          <a href="https://github.com/TUSHARARORATA/interactup-nexus-2026" rel="noopener noreferrer">
            GitHub
          </a>
          .
        </p>
      </footer>
    </main>
  );
}
