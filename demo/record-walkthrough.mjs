// Records a walkthrough of the InteractUp site with Playwright (a test browser).
// Usage: node record-walkthrough.mjs <site-url> <output-folder>
import { chromium } from "playwright";
import { mkdirSync, renameSync, existsSync } from "node:fs";
import { join } from "node:path";

const siteUrl = process.argv[2] ?? "http://localhost:3200";
const outDir = process.argv[3] ?? "./out";
mkdirSync(outDir, { recursive: true });

const SPEECH =
  "My ideal weekend starts early with a walk by the sea, then coffee with friends. " +
  "In the afternoon I like to read a good book in the garden. In the evening we cook " +
  "together and talk about the week. It is a simple routine, but it helps me rest and " +
  "come back to work feeling fresh and ready for the week ahead.";

const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: { width: 1280, height: 720 },
  recordVideo: { dir: outDir, size: { width: 1280, height: 720 } },
});

// The headless test browser has no real microphone. For this recording only,
// replace the browser's speech recognition with a fake one that "hears" SPEECH
// in small chunks. The video is therefore simulated speech, not a real voice.
await context.addInitScript((speech) => {
  const words = speech.split(" ");
  class FakeRecognition {
    constructor() {
      this.continuous = false;
      this.interimResults = false;
      this.lang = "en-US";
      this.onresult = null;
      this.onerror = null;
      this.results = [];
      this.timers = [];
    }
    start() {
      let i = 0;
      const chunk = 5;
      const tick = () => {
        if (i >= words.length) return;
        const text = words.slice(i, i + chunk).join(" ") + " ";
        i += chunk;
        const index = this.results.length;
        this.results.push({ isFinal: true, 0: { transcript: text } });
        this.onresult && this.onresult({ resultIndex: index, results: this.results });
        this.timers.push(setTimeout(tick, 1400));
      };
      this.timers.push(setTimeout(tick, 1200));
    }
    stop() {
      this.timers.forEach(clearTimeout);
    }
  }
  window.webkitSpeechRecognition = FakeRecognition;
  window.SpeechRecognition = FakeRecognition;
}, SPEECH);

const page = await context.newPage();

// 1. Home page
await page.goto(siteUrl, { waitUntil: "networkidle" });
await page.waitForTimeout(3500);

// 2. Start the challenge
await page.getByRole("link", { name: /try the 30-second speaker booth/i }).click();
await page.waitForURL("**/challenge");
await page.getByRole("button", { name: /start challenge/i }).click();

// 3. Topic + timer, then the words appear as they are "spoken"
await page.getByRole("heading", { name: /your topic/i }).waitFor({ timeout: 20000 });
await page.getByRole("heading", { name: /time left/i }).waitFor({ timeout: 10000 });
await page.waitForTimeout(12000);

// 4. Let the 30 seconds run out, then show the result
await page.getByRole("heading", { name: /your result/i }).waitFor({ timeout: 45000 });
await page.waitForTimeout(1500);
await page.getByRole("heading", { name: /coach feedback/i }).waitFor({ timeout: 30000 });
await page.waitForTimeout(5000);

const video = page.video();
await context.close();
await browser.close();
const saved = await video.path();
const target = join(outDir, "walkthrough.webm");
if (existsSync(saved)) renameSync(saved, target);
console.log("saved", target);
