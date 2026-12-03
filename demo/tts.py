"""Voice-over for the walkthrough video, generated offline with Kokoro (open-weights text-to-speech).

    demo/.venv/bin/python demo/tts.py
"""
import json
from pathlib import Path

import espeakng_loader
import numpy as np
import soundfile as sf
from kokoro import KPipeline
from phonemizer.backend.espeak.wrapper import EspeakWrapper

HERE = Path(__file__).parent
WORK = HERE / "work"

# The pip build of espeak-ng (used only to guess how unusual words sound) looks for its data one level
# too high. work/espeak is a copy of its data folder with a link pointing back to itself, which makes it
# happy. Set it after importing kokoro, because kokoro sets its own (broken) path while importing.
EspeakWrapper.set_library(espeakng_loader.get_library_path())
EspeakWrapper.set_data_path(str(WORK / "espeak"))
VOICE = "af_heart"
SPEED = 1.08
SR = 24000


def main() -> None:
    lines = json.loads((HERE / "script.json").read_text())
    (WORK / "voice").mkdir(parents=True, exist_ok=True)
    (WORK / "lines.json").write_text(json.dumps(lines, indent=1, ensure_ascii=False))
    pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    durations = {}
    for key, text in lines.items():
        audio = np.concatenate([chunk[2].numpy() for chunk in pipe(text, voice=VOICE, speed=SPEED)])
        idx = np.where(np.abs(audio) > 0.01)[0]
        audio = audio[max(idx[0] - 240, 0) : idx[-1] + 2400]
        sf.write(WORK / "voice" / f"{key}.wav", audio, SR)
        durations[key] = round(len(audio) / SR, 3)
        print(key, durations[key])
    (WORK / "durations.json").write_text(json.dumps(durations, indent=1))
    words = sum(len(t.split()) for t in lines.values())
    total = sum(durations.values())
    print("TOTAL speech", round(total, 1), "s,", words, "words,", round(words / total * 60), "wpm")


if __name__ == "__main__":
    main()
