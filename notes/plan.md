# InteractUp Nexus National Hackathon (Round 1: Website Reimagination)

Status (2 Dec 2026): planning. Building starts 4 Dec.
Official Round 1 deadline (Unstop): 11 Dec 2026, 7:07 PM EST, which is about 12 Dec 2026, 5:37 AM IST.
Our target: submit by 10 Dec.

## Decisions (all recommended answers, confirmed 2 Dec)

| # | Question | Decision |
|---|---|---|
| 1 | Eligibility | Ask the organisers first (draft in `notes/organiser-question.md`). Stop if not eligible. |
| 2 | Team | Solo |
| 3 | Core idea | 30-second speaker challenge is the hero feature. Gemini makes the topic and gives written feedback. |
| 4 | Tech stack | Next.js (React) for the site, Gemini API for topic and feedback, Google Cloud Run for hosting |
| 5 | Brand | Keep InteractUp's dark, high-contrast look. Make it cleaner and mobile-friendly. |
| 6 | Repo | Fresh repo. No code copied from Kavach or other projects. |
| 7 | Schedule | Start 4 Dec. Speaker challenge first, then polish, then video and docs. Submit by 10 Dec. |

## Security rules (non-negotiable)

- The Gemini API key lives only on the server, in an environment variable. Never in browser code or in git.
- Do not rebuild the old admin console. It had passcodes and a database write path on the public page.
- The site must work for a visitor with no account.

## Schedule

| Date | Work | Owner |
|---|---|---|
| 2 Dec | Folder, plan, organiser question, submission template | Done by agent |
| 2 Dec | Ask the organisers on the Unstop page (question box) | You |
| 3 Dec | Build with Gemini idea submission (separate event, due 11:59 PM IST). DONE, confirmed by you on 2 Dec. | You |
| 4 Dec | Scaffold Next.js app. Speaker challenge slice 1: timer, mic recording, transcript. Pure functions for filler-word count and words per minute are written test-first. | Agent + you review |
| 5 Dec | Gemini endpoints: topic generation and feedback. Tests use a fake Gemini client. | Agent |
| 6 Dec | Innodata / Kiln submission due 11:55 PM IST (separate event). Do not let InteractUp work block it. | You |
| 7 Dec | Homepage redesign, dark brand, mobile layout, accessibility labels | Agent |
| 8 Dec | Deploy to Cloud Run. Make the GitHub repo public. | Agent + you |
| 9 Dec | Walkthrough video and project documentation. AI tools disclosure. | You + agent |
| 10 Dec | Fill the `.docx`, test every link in a private browser window, submit on Unstop | You |
| 11 Dec | Buffer day. Deadline 7:07 PM EST (about 5:37 AM IST on 12 Dec). | You |

## Test seams (agreed before any test is written)

1. `scoreSpeech(transcript, seconds)` returns words per minute and filler-word count. Pure function. Tested directly.
2. `/api/topic` returns one impromptu topic. Gemini is replaced by a fake in tests.
3. `/api/feedback` returns a short written score. Gemini is replaced by a fake in tests.
4. The browser recording flow is tested by hand on a real phone and laptop (no automated test for the microphone).

## Submission checklist (the Unstop `.docx`)

- [ ] Live website link (public, opens in a private window)
- [ ] Source code link (public GitHub repo)
- [ ] Google Drive folder link (set to "anyone with the link can view")
- [ ] Walkthrough video link (public)
- [ ] Project explanation (idea, design choices, features, how it was built)
- [ ] Development and AI tools disclosure (every tool, including Gemini and Cursor)

## Risks

- Eligibility is unconfirmed. If the answer is no, stop and tell me.
- Time: 9 days, overlapping with two other deadlines (3 Dec and 6 Dec). Cut features before cutting the submission checklist.
- Cloud Run and the Gemini quota may limit a live demo. Keep a recorded backup video.
