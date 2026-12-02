"""Phase 1 smoke test: render one sentence with a stock Kokoro voice to test.wav."""
import os
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

import numpy as np
import soundfile as sf
from kokoro import KPipeline

SAMPLE_RATE = 24000
TEXT = "Hello. This is a quick test of the Kokoro voice engine, running entirely on this machine."
VOICE = "af_heart"

pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
chunks = [r.audio.numpy() for r in pipeline(TEXT, voice=VOICE, speed=1.0) if r.audio is not None]
audio = np.concatenate(chunks)
sf.write("test.wav", audio, SAMPLE_RATE)
print(f"Wrote test.wav ({len(audio) / SAMPLE_RATE:.1f}s) with voice {VOICE}")
