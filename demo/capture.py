"""Record the real InteractUp Nexus site for the walkthrough video (no mock-ups).

    demo/.venv/bin/python demo/capture.py [base_url]      # default: the live Cloud Run URL

Frames come from Chrome's screencast (sharp JPEGs with timestamps) and are saved to demo/work/cap/<clip>/.
Each clip also stores "markers" (e.g. the moment the result appeared) so build.py can line the voice-over up.

Honest note for the video: a headless browser has no real voice, so for the Speaker Booth clip the browser's
speech recognition is replaced by a fake one that "hears" a sample speech. The topic is a fixed sample, and the
streak starts at two wins. Everything else (timer, waveform, scoring, Gemini feedback) is the real site.
"""
import base64
import json
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://interactup-nexus-798745001295.asia-south1.run.app"
OUT = Path(__file__).parent / "work" / "cap"
ONLY = set(filter(None, os.getenv("ONLY", "").split(",")))

TOPIC = "Describe your ideal weekend."
SPEECH = (
    "My ideal weekend starts early with a walk by the sea, then coffee with friends. "
    "In the afternoon I like to read a good book in the garden. Um, in the evening we cook "
    "together and talk about the week. It is a simple routine, but it helps me rest and "
    "come back to work feeling fresh and ready for the week ahead. Then I sleep early."
)

FAKE_RECOGNITION = """
(speech) => {
  const words = speech.split(" ");
  class FakeRecognition {
    constructor() { this.continuous = false; this.interimResults = false; this.lang = "en-US";
      this.onresult = null; this.onerror = null; this.results = []; this.timers = []; }
    start() {
      let i = 0; const chunk = 4;
      const tick = () => {
        if (i >= words.length) return;
        const text = words.slice(i, i + chunk).join(" ") + " ";
        i += chunk;
        const index = this.results.length;
        this.results.push({ isFinal: true, 0: { transcript: text } });
        this.onresult && this.onresult({ resultIndex: index, results: this.results });
        this.timers.push(setTimeout(tick, 1100));
      };
      this.timers.push(setTimeout(tick, 900));
    }
    stop() { this.timers.forEach(clearTimeout); }
  }
  window.webkitSpeechRecognition = FakeRecognition;
  window.SpeechRecognition = FakeRecognition;
}
"""


def want(clip: str) -> bool:
    return not ONLY or clip in ONLY


class Recorder:
    def __init__(self, page: Page, max_w: int, max_h: int):
        self.page, self.max_w, self.max_h = page, max_w, max_h
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", self._frame)
        self.clip: Path | None = None

    def _frame(self, ev: dict) -> None:
        self.cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        if not self.clip:
            return
        name = f"{len(self.index):05d}.jpg"
        (self.clip / name).write_bytes(base64.b64decode(ev["data"]))
        self.index.append([time.time(), name])

    def start(self, clip: str) -> None:
        self.clip = OUT / clip
        self.clip.mkdir(parents=True, exist_ok=True)
        for f in self.clip.glob("*.jpg"):
            f.unlink()
        self.index, self.markers, self.t0 = [], {}, time.time()
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 88, "maxWidth": self.max_w, "maxHeight": self.max_h, "everyNthFrame": 1})
        self.page.wait_for_timeout(300)
        self.mark("start")

    def mark(self, name: str) -> None:
        self.markers[name] = time.time()

    def stop(self) -> None:
        self.page.wait_for_timeout(200)
        self.mark("end")
        self.cdp.send("Page.stopScreencast")
        (self.clip / "index.json").write_text(json.dumps({"frames": self.index, "markers": self.markers}, indent=0))
        print(f"  saved {self.clip.name}: {len(self.index)} frames, {self.markers['end'] - self.markers['start']:.1f}s")
        self.clip = None


def smooth_scroll(page: Page, dy: int, steps: int = 30, pause: int = 25) -> None:
    for _ in range(steps):
        page.mouse.wheel(0, dy / steps)
        page.wait_for_timeout(pause)


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        laptop_ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, permissions=["microphone"])
        iphone = {k: v for k, v in p.devices["iPhone 14 Pro"].items() if k != "default_browser_type"}
        phone_ctx = browser.new_context(**iphone)
        laptop, phone = laptop_ctx.new_page(), phone_ctx.new_page()
        lap, ph = Recorder(laptop, 1920, 1200), Recorder(phone, 780, 1688)

        # --- home page (laptop)
        laptop.goto(BASE, wait_until="networkidle")
        laptop.wait_for_timeout(1200)
        if want("home"):
            print("home")
            lap.start("home")
            laptop.wait_for_timeout(2500)
            smooth_scroll(laptop, 560, 45)
            lap.mark("pillars")
            laptop.wait_for_timeout(2200)
            smooth_scroll(laptop, 600, 45)
            lap.mark("ladder")
            laptop.wait_for_timeout(2200)
            smooth_scroll(laptop, -1160, 45)
            laptop.wait_for_timeout(1000)
            lap.stop()

        # --- speaker booth (laptop): sample topic, sample speech, streak pre-seeded at 2 wins
        if want("booth"):
            print("booth")
            laptop.add_init_script(f"({FAKE_RECOGNITION})({json.dumps(SPEECH)})")
            laptop.route("**/api/topic", lambda r: r.fulfill(json={"topic": TOPIC, "source": "gemini"}))
            laptop.goto(f"{BASE}/challenge", wait_until="networkidle")
            laptop.evaluate("localStorage.setItem('interactup-streak', JSON.stringify({wins: 2, level: 'Newcomer'}))")
            laptop.reload(wait_until="networkidle")
            laptop.get_by_role("button", name="Start challenge").wait_for()
            lap.start("booth")
            laptop.wait_for_timeout(2500)
            laptop.get_by_role("button", name="Start challenge").click()
            lap.mark("clicked")
            laptop.get_by_role("heading", name=re.compile("time left", re.I)).wait_for(timeout=20000)
            lap.mark("speaking")
            laptop.wait_for_timeout(9000)
            lap.mark("midspeech")
            laptop.get_by_role("heading", name=re.compile("your result", re.I)).wait_for(timeout=60000)
            lap.mark("result")
            laptop.wait_for_timeout(1500)
            try:
                laptop.get_by_role("heading", name=re.compile("coach feedback", re.I)).wait_for(timeout=30000)
            except Exception:
                print("  WARNING: no coach feedback section")
            lap.mark("feedback")
            laptop.wait_for_timeout(2500)
            smooth_scroll(laptop, 420, 35)
            laptop.wait_for_timeout(1200)
            laptop.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            lap.mark("streak")
            laptop.wait_for_timeout(3200)
            lap.stop()
            print("  streak now:", laptop.evaluate("localStorage.getItem('interactup-streak')"))

        # --- phone
        if want("mobile"):
            print("mobile")
            phone.goto(BASE, wait_until="networkidle")
            phone.wait_for_timeout(1000)
            ph.start("mobile")
            phone.wait_for_timeout(2000)
            smooth_scroll(phone, 700, 45)
            phone.wait_for_timeout(1200)
            smooth_scroll(phone, 800, 45)
            phone.wait_for_timeout(1500)
            smooth_scroll(phone, -1500, 50)
            phone.wait_for_timeout(1200)
            ph.stop()

        browser.close()
        print("done ->", OUT)


if __name__ == "__main__":
    main()
