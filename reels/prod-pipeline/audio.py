"""
Audio-reactive envelopes for code-built visuals (numpy only; ffmpeg decodes).

A sim sees them as AUDIO, injected before its module runs (reels: render_visual.load_sim;
YouTube chapters: youtube.Video.sim). Three per-frame arrays on the visual clock, all 0..1:

    voice_env    how loud the narration is right now (fast attack, ~150 ms release):
                 breathe a glow or a radius with the voice
    low_energy   low-frequency weight of the music bed (30-150 Hz, ~250 ms release), or
                 of the voice's chest register when there is no music: slow swell
    transient    onsets (spectral flux of voice + music, adaptive threshold), each a sharp
                 spike that halves in ~80 ms: kicks, plosives, the start of a stressed word

    AUDIO.voice(t), AUDIO.low(t), AUDIO.hit(t)    linearly sampled at time t (s)
    AUDIO("voice_env", t)                         the same by name
    AUDIO.voice_env[i] ...                        the raw arrays, AUDIO.fps per second
    AUDIO.silent                                  True when there was nothing to analyse

In a YouTube chapter t is the chapter's own clock (AUDIO is shifted by T0). Use the envelopes
as small modulations (a few percent of a radius, +-20% of a glow) on geometry that already
moves well without them: the visual must still read with the sound off.

The arrays are cached in <episode>/_build/audio_<fps>.npz, keyed by the input files.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tomllib
from pathlib import Path

import numpy as np

SR = 24000                       # analysis rate: divisible by 24, 25, 30, 48, 50, 60 fps
NAMES = ("voice_env", "low_energy", "transient")
VERSION = 1


class Audio:
    def __init__(self, arrays=None, fps=60, t0=0.0, n=0):
        self.fps, self.t0 = float(fps), float(t0)
        arrays = arrays or {}
        self.silent = not arrays
        for k in NAMES:
            setattr(self, k, np.asarray(arrays.get(k, np.zeros(max(1, n), "f4")), "f4"))

    def shifted(self, t0):
        a = Audio({k: getattr(self, k) for k in NAMES}, self.fps, self.t0 + t0)
        a.silent = self.silent
        return a

    def __call__(self, name, t):
        arr = getattr(self, name)
        x = (np.asarray(t, "f8") + self.t0) * self.fps
        out = np.interp(x, np.arange(len(arr)), arr, left=arr[0], right=arr[-1])
        return float(out) if np.ndim(out) == 0 else out

    def voice(self, t):
        return self("voice_env", t)

    def low(self, t):
        return self("low_energy", t)

    def hit(self, t):
        return self("transient", t)

    def __repr__(self):
        return f"Audio({len(self.voice_env)} frames @ {self.fps:g} fps, t0={self.t0:g}{', silent' if self.silent else ''})"


# ----------------------------------------------------------------------------- analysis

def _stream(path, start_s=0.0, block=SR * 8):
    """Mono float32 blocks of a media file at SR, without holding it all in memory."""
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{start_s:.3f}"] if start_s else []) + \
          ["-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while True:
            b = p.stdout.read(block * 4)
            if not b:
                break
            yield np.frombuffer(b[: len(b) // 4 * 4], "f4")
    finally:
        p.stdout.close()
        p.wait()


def _bands(blocks_fn, hop, n_frames, offset_frames=0, loop=False, edges=((80, 4000), (30, 150))):
    """Per-frame band energies and log spectrum flux. Frames are hop samples apart, each a
    Hann window of 2*hop centred on its time; frame 0 of the source lands at offset_frames."""
    win = 2 * hop
    w = np.hanning(win).astype("f4")
    freqs = np.fft.rfftfreq(win, 1 / SR)
    masks = [(freqs >= lo) & (freqs < hi) for lo, hi in edges]
    E = np.zeros((len(edges), n_frames), "f4")
    F = np.zeros(n_frames, "f4")
    buf = np.zeros(hop, "f4")                     # half a window of silence before t = 0
    prev = None
    f = offset_frames
    while f < n_frames:
        got = False
        for x in blocks_fn():                     # a loop replays the (short) bed
            got = True
            buf = np.concatenate([buf, x])
            m = (len(buf) - win) // hop + 1
            if m <= 0:
                continue
            m = min(m, n_frames - f)
            idx = np.arange(win)[None, :] + hop * np.arange(m)[:, None]
            S = np.abs(np.fft.rfft(buf[idx] * w, axis=1)).astype("f4")
            P = S * S
            for j, mk in enumerate(masks):
                E[j, f:f + m] = P[:, mk].sum(1)
            L = np.log1p(S[:, freqs < 6000] * 10)
            d = np.diff(np.vstack([L[:1] if prev is None else prev, L]), axis=0)
            F[f:f + m] = np.maximum(d, 0).mean(1)
            prev = L[-1:]
            buf = buf[m * hop:]
            f += m
            if f >= n_frames:
                break
        if not loop or not got:
            break
    return E, F


def _smooth(x, fps, attack_s, release_s):
    a = 1 - np.exp(-1 / max(1e-6, attack_s * fps))
    r = 1 - np.exp(-1 / max(1e-6, release_s * fps))
    y = np.empty_like(x)
    s = 0.0
    for i, v in enumerate(x):
        s += (a if v > s else r) * (v - s)
        y[i] = s
    return y


def _norm_db(E, floor_db=-45.0, pct=97):
    """Energy -> 0..1 on a dB scale: 1 at the loud end of the signal, 0 at floor_db below it."""
    db = 10 * np.log10(E + 1e-12)
    live = db[db > db.max() - 80] if E.any() else db
    top = np.percentile(live, pct) if live.size else 0.0
    return np.clip((db - (top + floor_db)) / -floor_db, 0, 1)


def _onsets(F, fps, halflife_s=0.08):
    if not F.any():
        return np.zeros_like(F)
    k = max(1, int(round(0.25 * fps)))
    pad = np.pad(F, k, mode="edge")
    med = np.array([np.median(pad[i:i + 2 * k + 1]) for i in range(len(F))], "f4")
    o = np.maximum(F - 1.5 * med, 0)
    o /= max(1e-9, np.percentile(o[o > 0], 98)) if (o > 0).any() else 1
    o = np.clip(o, 0, 1)
    peak = (o >= np.roll(o, 1)) & (o >= np.roll(o, -1)) & (o > 0.15)
    o = np.where(peak, o, 0)
    d = 0.5 ** (1 / max(1e-6, halflife_s * fps))
    y = np.empty_like(o)
    s = 0.0
    for i, v in enumerate(o):
        s = max(v, s * d)
        y[i] = s
    return y


def _fp(p):
    if p is None or not Path(p).exists():
        return None
    st = Path(p).stat()
    return f"{Path(p).name}:{st.st_size}:{int(st.st_mtime)}"


def analyse(narration, musics, offset_s, total_s, fps, music_start_s=0.0, cache=None):
    """Audio with the three envelopes for a visual of total_s at fps whose narration starts at
    offset_s and whose music bed (list of files, played one after another, looped when short)
    starts at music_start_s inside the first file. Silent if there is no narration."""
    n = max(1, int(round(total_s * fps)))
    narration = Path(narration) if narration else None
    musics = [Path(m) for m in (musics or []) if m and Path(m).exists()]
    if narration is None or not narration.exists():
        return Audio(fps=fps, n=n)
    key = hashlib.sha1(json.dumps([VERSION, _fp(narration), [_fp(m) for m in musics], offset_s,
                                   total_s, fps, music_start_s]).encode()).hexdigest()
    if cache is not None and Path(cache).exists():
        z = np.load(cache)
        if str(z["key"]) == key:
            return Audio({k: z[k] for k in NAMES}, fps)
    hop = SR / fps
    if abs(hop - round(hop)) > 1e-6:
        raise ValueError(f"fps {fps} must divide {SR}")
    hop = int(round(hop))
    (Ev, Elv), Fv = _bands(lambda: _stream(narration), hop, n, int(round(offset_s * fps)))
    if musics:
        def bed():
            for k, m in enumerate(musics):
                yield from _stream(m, music_start_s if k == 0 else 0.0)
        loop = len(musics) == 1
        (_, Elm), Fm = _bands(bed, hop, n, 0, loop=loop)
    else:
        Elm, Fm = Elv, np.zeros_like(Fv)
    voice = _smooth(_norm_db(Ev, -40), fps, 0.01, 0.15)
    low = _smooth(_norm_db(Elm, -30), fps, 0.03, 0.25)
    sv = Fv / max(1e-9, np.percentile(Fv[Fv > 0], 95)) if (Fv > 0).any() else Fv
    sm = Fm / max(1e-9, np.percentile(Fm[Fm > 0], 95)) if (Fm > 0).any() else Fm
    hit = _onsets(np.maximum(sv, sm), fps)
    arrays = {"voice_env": voice.astype("f4"), "low_energy": low.astype("f4"), "transient": hit.astype("f4")}
    if cache is not None:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, key=key, **arrays)
    return Audio(arrays, fps)


# ----------------------------------------------------------------------------- reels

def _cfg(reel):
    here = Path(__file__).resolve().parent
    with open(here / "defaults.toml", "rb") as f:
        cfg = tomllib.load(f)
    edit = reel / "edit.toml"
    if edit.exists():
        with open(edit, "rb") as f:
            for k, v in tomllib.load(f).items():
                cfg[k] = {**cfg.get(k, {}), **v} if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
    return cfg, here


def resolve(path_str, cfg, here):
    assets = (here / cfg["paths"]["assets"]).resolve()
    p = Path(str(path_str).replace("{assets}", str(assets))).expanduser()
    return p if p.is_absolute() else (here / p).resolve()


def for_reel(reel):
    """Audio for reels/<N>, from its narration.wav, _build/timing.json and [music]."""
    reel = Path(reel)
    tj = reel / "_build" / "timing.json"
    if not tj.exists():
        return Audio()
    T = json.loads(tj.read_text())
    cfg, here = _cfg(reel)
    mc = cfg.get("music", {})
    music = resolve(mc["file"], cfg, here) if str(mc.get("file", "")).strip() else None
    fps = int(T["fps"])
    return analyse(reel / "narration.wav", [music] if music else [], float(T["narration_offset_s"]),
                   float(T.get("visual_s", T["total_s"])), fps, float(mc.get("start_s", 0.0)),
                   cache=reel / "_build" / f"audio_{fps}.npz")
