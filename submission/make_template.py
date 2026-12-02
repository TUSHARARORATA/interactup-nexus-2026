"""Builds the Round 1 submission .docx for InteractUp Nexus.

Run:  ./.venv/bin/python submission/make_template.py
Output: submission/InteractUp-Round1-Submission.docx

Lines in [square brackets] are still open and must be replaced before upload.
"""
from pathlib import Path

from docx import Document
from docx.shared import Pt

OUT = Path(__file__).with_name("InteractUp-Round1-Submission.docx")

LIVE_URL = "https://interactup-nexus-798745001295.asia-south1.run.app"
REPO_URL = "https://github.com/TUSHARARORATA/interactup-nexus-2026"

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
      "Hosted on Google Cloud Run (Mumbai region). Speech practice uses the browser's microphone and speech recognition, so Chrome or Safari is best."]),
    ("2. Source code repository link",
     [REPO_URL,
      "Public GitHub repository. The web app is in the web/ folder. Run it with npm install, then npm run dev."]),
    ("3. Google Drive folder link",
     ["[Paste the Drive folder URL. Set sharing to: Anyone with the link can view.]",
      "The folder holds the walkthrough video and supporting files."]),
    ("4. Walkthrough video link",
     ["https://github.com/TUSHARARORATA/interactup-nexus-2026/releases/download/walkthrough-v1/walkthrough.mp4",
      "A 44-second screen recording of the live flow: home page, topic, 30-second timer, score and Gemini feedback. The speech in the recording is simulated, because the recording browser has no microphone."]),
    ("5. Project explanation",
     [
      "Concept: InteractUp Nexus helps people get better at speaking in public. A visitor is given one impromptu topic and has 30 seconds to speak about it. The site listens through the browser, measures the speaking pace in words per minute and counts filler words such as um, uh, like and you know, then gives short, friendly coaching feedback. It is for students and anyone who wants to practise speaking.",
      "Design decisions: The 30-second speaker challenge is the hero feature because it is one clear action a visitor can finish in under a minute. The brand keeps InteractUp's dark, high-contrast look, with large buttons and labels so the page is easy to use on a phone. The site works without an account. Scores are calculated on the page itself, so the speaking test does not depend on a server. The Gemini API key is kept only on the server, never sent to the browser.",
      "Features: "
      "(1) Random impromptu topic from Gemini, with built-in topics as a backup; "
      "(2) 30-second timer; "
      "(3) live speech-to-text using the browser's speech recognition, with a typed backup when the microphone is not available; "
      "(4) words per minute and filler-word count; "
      "(5) written coaching feedback from Gemini, with simple tips when Gemini is not available; "
      "(6) input checks on the server, so bad requests get a clear error.",
      "Development approach: The app is built with Next.js (React and TypeScript). The scoring, topic and feedback logic were written test-first with Vitest (25 automated tests). The server has two routes: /api/topic and /api/feedback. The site runs in a container on Google Cloud Run, deployed from the same repository.",
      ]),
    ("6. Development and AI tools disclosure",
     [
      "Development tools: Cursor IDE, Node.js, npm, Git, GitHub, Netlify CLI, Vitest, ESLint, TypeScript. Python with python-docx was used only to build this Word document.",
      "Hosting and services: Google Cloud Run (website hosting), Google Secret Manager (keeps the Gemini API key), Google Cloud Build (builds the container), GitHub (source code), Google Drive (video and files).",
      "AI tools used in the product: Google Gemini API. It creates the impromptu topic and written speech feedback. The app falls back to built-in content if the API is unavailable.",
      "AI tools used in development: Cursor AI coding assistant, used to plan, write and test the code. The developer reviewed and ran every change.",
      ]),
]

for heading, lines in sections:
    doc.add_heading(heading, level=2)
    for line in lines:
        doc.add_paragraph(line)

doc.save(OUT)
print("saved", OUT)
