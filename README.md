# InteractUp Nexus: reimagined front door for InteractUp

A reimagined version of the InteractUp website for the **InteractUp Nexus National Hackathon** (Round 1: Website Reimagination Challenge).

- **Live site:** https://interactup-nexus-798745001295.asia-south1.run.app
- **Walkthrough video (about 2 minutes, with voice-over):** https://github.com/TUSHARARORATA/interactup-nexus-2026/releases/download/walkthrough-v3/walkthrough.mp4
- **Official InteractUp site (the one we are reimagining):** https://www.interactup.in

## What it does

- **Homepage** built around InteractUp's three pillars: a supportive peer network, fearless impromptu speaking, and wellness with real friendships.
- **30-second Speaker Booth** (`/challenge`):
  - a spontaneous topic (from Gemini, with built-in topics as a backup);
  - a 30-second timer;
  - live speech-to-text, a live waveform, and live pace and filler-word counts;
  - a confidence label and written coaching feedback from Gemini.
- **Streak ladder:** Newcomer, Rising, Speaker, Champion. A loss never resets your rank, and your next win picks up where you paused. Progress is saved only in your own browser.

The site has no login and no admin console.

## Tech stack

- Next.js 16 (React, TypeScript, App Router)
- Google Gemini API, called only from the server (`/api/topic` and `/api/feedback`)
- Vitest for tests
- Docker, deployed to Google Cloud Run. The Gemini key is kept in Google Secret Manager.

## Run it on your computer

You need Node.js 20 or newer.

```bash
cd web
npm install
npm run dev        # open http://localhost:3000
```

To use real Gemini topics and feedback, create `web/.env.local` with:

```
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit this file. Without a key, the site still works and uses built-in content.

## Run the tests

```bash
cd web
npm test           # runs all 41 tests
npm run lint
```

## Deploy

The site is in the `web/` folder, with a `Dockerfile`. On Google Cloud:

```bash
cd web
gcloud run deploy interactup-nexus --source . --region asia-south1 --allow-unauthenticated \
  --set-secrets GEMINI_API_KEY=gemini-api-key:latest
```

## Privacy and safety

- The Gemini key is only on the server. It is never sent to the browser.
- Speech recognition runs in your browser. Your browser's speech service may process audio, depending on the browser.
- Only the words you spoke are sent to the server, to get feedback. The server checks the size and shape of each request.
- The waveform uses your microphone only to draw the sound level. Nothing is recorded or stored.

## Known limits

- Speech recognition works in Chrome and Safari, not in Firefox. A typed fallback appears when speech recognition is unavailable.
- Gemini can be briefly overloaded. The site then uses its built-in content.
- There is no real sign-up yet. The Join button links to the official InteractUp website.

## Repository layout

- `web/`: the website (Next.js app, tests, Dockerfile)
- `demo/`: the scripts used to make the walkthrough video (`capture.py` records the live site, `tts.py` makes the voice-over, `build.py` renders the video)
- `submission/`: the script that builds the Round 1 Word document
- `notes/`: planning notes and the organiser question
