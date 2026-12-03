"""Builds the Round 1 submission .docx for InteractUp Nexus.

Run:  ./.venv/bin/python submission/make_template.py
Output: submission/InteractUp-Round1-Submission.docx

The only line still in [square brackets] is the Google Drive folder link,
which must be created and shared before upload.
"""
from pathlib import Path

from docx import Document
from docx.shared import Pt

OUT = Path(__file__).with_name("InteractUp-Round1-Submission.docx")

LIVE_URL = "https://interactup-nexus-798745001295.asia-south1.run.app"
REPO_URL = "https://github.com/TUSHARARORATA/interactup-nexus-2026"
VIDEO_URL = "https://github.com/TUSHARARORATA/interactup-nexus-2026/releases/download/walkthrough-v3/walkthrough.mp4"

doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)

doc.add_heading("InteractUp Nexus National Hackathon: Round 1 Submission", level=1)
doc.add_paragraph("Team: Tushar Arora (solo)")
doc.add_paragraph(
    "All links below must open for anyone, without logging in. Test each one in a private browser window."
)

sections = [
    ("1. Live website link",
     [LIVE_URL,
      "Hosted on Google Cloud Run (Mumbai region). Speech practice uses the browser's microphone and speech recognition, so Chrome or Safari is best. Firefox does not support speech recognition, so a typed fallback appears there."]),
    ("2. Source code repository link",
     [REPO_URL,
      "Public GitHub repository. The website is in the web/ folder. See README.md in the repository for how to run and test it."]),
    ("3. Google Drive folder link",
     ["[Paste the Drive folder URL. Set sharing to: Anyone with the link can view.]",
      "The folder holds the walkthrough video and supporting files."]),
    ("4. Walkthrough video link",
     [VIDEO_URL,
      "About 2 minutes, with a voice-over and background music: about the InteractUp community, the idea, the reimagined homepage on laptop and phone, the 30-second Speaker Booth (topic, live timer and waveform, scorecard, Gemini coach feedback, streak ladder), and how it is built. It is recorded from the live site. The video says clearly that the topic and the speech are samples played in, and that the streak started at two wins, because the recording browser has no microphone. The voice is generated with the open Kokoro text-to-speech model and the music is synthesised by code."]),
    ("5. Project explanation",
     [
      "Concept: InteractUp Nexus is a reimagined front door for InteractUp, a free student community for public speaking and confidence. The brief asks for a reimagined version of interactup.in, so the homepage follows InteractUp's real pillars: a supportive peer network, fearless impromptu speaking, and wellness with real friendships. Its centrepiece is the 30-second Speaker Booth, where a visitor gets a spontaneous topic, speaks for 30 seconds, and gets a scorecard.",
      "Design decisions: The Speaker Booth is the hero feature because it is one clear action a visitor can finish in under a minute, and it gives immediate value. The look keeps InteractUp's dark, high-contrast style, with large buttons, visible focus outlines and plain labels for easy reading on phones. A streak ladder shows progress without punishment: a loss never resets your rank, and the next win picks up where you paused. Progress is saved only in the visitor's own browser. The site has no login and no admin console, so visitors cannot change other people's records. The Gemini API key is kept only on the server, never sent to the browser.",
      "Features that work in the live site: "
      "(1) an impromptu topic from Gemini, with built-in topics as a backup; "
      "(2) a 30-second timer; "
      "(3) live speech-to-text with a live transcript, using the browser's speech recognition, with a typed backup if the microphone is not available; "
      "(4) a live waveform of the voice level, drawn from the microphone; "
      "(5) live words per minute and filler-word counts (um, uh, like, you know); "
      "(6) a confidence label (High, Building, or Keep practising); "
      "(7) written coaching feedback from Gemini, with simple tips when Gemini is busy or unavailable; "
      "(8) a streak ladder (Newcomer, Rising, Speaker, Champion) saved in the browser; "
      "(9) input checks on the server, so bad requests get a clear error.",
      "Development approach: The site is built with Next.js (React and TypeScript). Scoring, topic, feedback, streak and booth logic were written test-first with Vitest, with 41 automated tests that all pass. The server has two routes, /api/topic and /api/feedback. The site runs in a container on Google Cloud Run, built from the same repository.",
      "Known limits: Gemini can be briefly overloaded, and then the site uses its built-in content. The waveform and speech recognition need microphone permission. There is no real sign-up flow yet: the Join button links to the official InteractUp website.",
      ]),
    ("6. Development and AI tools disclosure",
     [
      "Development tools: Cursor IDE, Node.js, npm, Git, GitHub, TypeScript, Vitest, ESLint, Docker (container file), Google Cloud CLI (gcloud), Playwright (for the recording), Pillow and ffmpeg (to render the video), Kokoro text-to-speech (the voice-over), and Python with python-docx (for this document only).",
      "Hosting and services: Google Cloud Run (website hosting), Google Cloud Build (builds the container), Google Secret Manager (stores the Gemini API key), GitHub (source code and video release), and Google Drive (video and files).",
      "AI tools used in the product: Google Gemini API. It writes the impromptu topic and the written speech feedback. The site falls back to built-in content when Gemini is unavailable.",
      "AI tools used in development: Cursor AI coding assistant, used to plan, write and test the code. The developer reviewed and ran every change.",
      ]),
]

for heading, lines in sections:
    doc.add_heading(heading, level=2)
    for line in lines:
        doc.add_paragraph(line)

doc.save(OUT)
print("saved", OUT)
