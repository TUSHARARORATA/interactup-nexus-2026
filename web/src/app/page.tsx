import Link from "next/link";

export default function Home() {
  return (
    <main className="page">
      <h1>InteractUp Nexus</h1>
      <p className="lead">
        Practise speaking in public. Get a topic, speak for 30 seconds, and get
        friendly tips on your pace and filler words.
      </p>

      <section className="panel" aria-labelledby="how-heading">
        <h2 id="how-heading">How it works</h2>
        <ul>
          <li>We give you one impromptu topic.</li>
          <li>You speak for 30 seconds. Your browser&apos;s speech tool turns your voice into text.</li>
          <li>You see your words per minute, filler words, and a short coach tip.</li>
        </ul>
        <Link className="button" href="/challenge">
          Start the 30-second challenge
        </Link>
      </section>
    </main>
  );
}
