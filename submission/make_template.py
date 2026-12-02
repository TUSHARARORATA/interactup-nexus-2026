"""Builds the Round 1 submission .docx template for InteractUp Nexus.

Run:  ./.venv/bin/python submission/make_template.py
Output: submission/InteractUp-Round1-Submission.docx

Every [square-bracket] placeholder must be replaced with a real value
before you upload. Nothing here is a claim about the finished project.
"""
from pathlib import Path

from docx import Document
from docx.shared import Pt

OUT = Path(__file__).with_name("InteractUp-Round1-Submission.docx")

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
     ["[Paste the public URL of the deployed website, for example https://your-site.run.app]"]),
    ("2. Source code repository link",
     ["[Paste the public GitHub repository URL]"]),
    ("3. Google Drive folder link",
     ["[Paste the Drive folder URL. Set sharing to: Anyone with the link can view.]",
      "The folder holds the walkthrough video and supporting files."]),
    ("4. Walkthrough video link",
     ["[Paste the public video URL, for example YouTube unlisted or Drive]"]),
    ("5. Project explanation",
     ["Concept: [one paragraph: what the website does and for whom]",
      "Design decisions: [brand, layout, why the speaker challenge is the hero]",
      "Features: [bullet list of the features that work in the live site]",
      "Development approach: [how the site was built, in short steps]"]),
    ("6. Development and AI tools disclosure",
     ["Development tools: [for example Cursor IDE, Node.js, Git, GitHub]",
      "Hosting and services: [for example Google Cloud Run]",
      "AI tools used in the product: [Gemini API: impromptu topics and speech feedback]",
      "AI tools used in development: [for example Claude, Cursor AI assistant. List every one you used.]"]),
]

for heading, lines in sections:
    doc.add_heading(heading, level=2)
    for line in lines:
        doc.add_paragraph(line)

doc.save(OUT)
print("saved", OUT)
