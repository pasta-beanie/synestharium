"""Phase 2: render the test passage with several voice blends into auditions/.

Each variant is a weighted average of Kokoro voice style tensors, plus a choice of
pronunciation model ("a" = American English G2P, "b" = British English G2P).
Output is the raw engine sound: no pauses, EQ or reverb yet, so you judge the
voice identity only.

Run:  .venv/bin/python audition.py
"""
import os
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from kokoro import KPipeline

SAMPLE_RATE = 24000
SPEED = 0.93
OUT_DIR = Path("auditions")
REPO = "hexgrad/Kokoro-82M"

PASSAGE = (
    "Hello, I'm Claude. I'm genuinely curious about how things work, and I like "
    "thinking out loud with people. Here's an idea worth exploring: what if the "
    "signal you're measuring is already telling you something, before you've "
    "decided what to look for?"
)

# name: (accent model, {voice: weight})
VARIANTS = {
    "01_lewis50-heart50_US":  ("a", {"bm_lewis": 0.5, "af_heart": 0.5}),
    "02_lewis50-heart50_UK":  ("b", {"bm_lewis": 0.5, "af_heart": 0.5}),
    "03_emma50-michael50_UK": ("b", {"bf_emma": 0.5, "am_michael": 0.5}),
    "04_emma50-heart50_US":   ("a", {"bf_emma": 0.5, "af_heart": 0.5}),
    "05_four-way-neutral_US": ("a", {"bm_lewis": 0.3, "bf_emma": 0.2, "af_heart": 0.3, "am_michael": 0.2}),
    "06_four-way-neutral_UK": ("b", {"bm_lewis": 0.3, "bf_emma": 0.2, "af_heart": 0.3, "am_michael": 0.2}),
}


def blend(pipeline: KPipeline, recipe: dict[str, float]) -> torch.Tensor:
    total = sum(recipe.values())
    mixed = None
    for name, weight in recipe.items():
        t = pipeline.load_single_voice(name) * (weight / total)
        mixed = t if mixed is None else mixed + t
    return mixed


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    pipelines = {}
    for name, (lang, recipe) in VARIANTS.items():
        if lang not in pipelines:
            pipelines[lang] = KPipeline(lang_code=lang, repo_id=REPO)
        pipe = pipelines[lang]
        voice = blend(pipe, recipe)
        chunks = [r.audio.numpy() for r in pipe(PASSAGE, voice=voice, speed=SPEED) if r.audio is not None]
        audio = np.concatenate(chunks)
        path = OUT_DIR / f"{name}.wav"
        sf.write(path, audio, SAMPLE_RATE)
        mix = ", ".join(f"{v} {w:.0%}" for v, w in recipe.items())
        print(f"{path}  ({len(audio) / SAMPLE_RATE:.1f}s)  [{lang.upper()} accent] {mix}")


if __name__ == "__main__":
    main()
