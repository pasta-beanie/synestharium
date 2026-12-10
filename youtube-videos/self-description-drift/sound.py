"""Self-Description Drift: the sound, read from the same event table.

A dark drone on C sharp (69.3 Hz root, 34.6 Hz sub) whose voices detune with
the share of new word pairs in each round, and which loses one partial for
good at every body-loss phrase. Each landed word plays a soft tone from the
same seed as its gesture; motif words have their own sounds.

    python sound.py            # writes audio.wav, mastered to about -16 LUFS
"""
import json
import re
import math
import subprocess
from pathlib import Path

import numpy as np

import drift
from drift import round_start, ROUND_LEN, TOTAL

HERE = Path(__file__).parent
SR = 48000
F0 = 69.296                    # C sharp 2
CS4 = 277.18                   # C sharp 4, the tone the text names
HARMONICS = [0.5, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 20]
PERIODS = [23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101]


def n(sec):
    return int(round(sec * SR))


def env(length, attack, tau):
    t = np.arange(n(length)) / SR
    return np.minimum(1, t / attack) * np.exp(-t / tau)


def add(buf, t, sig, pan=0.0):
    i = n(t)
    if i >= buf.shape[1]:
        return
    sig = sig[: buf.shape[1] - i]
    buf[0, i:i + len(sig)] += sig * math.sqrt(0.5 * (1 - pan))
    buf[1, i:i + len(sig)] += sig * math.sqrt(0.5 * (1 + pan))


def lowpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def bandpass(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (f > lo) & (f < hi)
    return np.fft.irfft(X, len(x))


def noise(seed, length):
    return np.random.default_rng(seed % 2 ** 32).standard_normal(n(length))


# ------------------------------------------------------------------ weirdness

class Weird:
    """How far the sound has bent away from harmonic, 0 at the start, 1 at the end.

    Driven by the text: every body loss bends it a step, and so does every
    repeated word pair (the loop wearing its own groove). Nothing ever unbends.
    """

    def __init__(self, d):
        self.losses = np.array(sorted(x[0] for x in d["losses"]))
        reps = [e["t_land"] for r in range(1, 22) for e in d["by_round"][r] if not e["new"]]
        self.reps = np.array(sorted(reps))

    def __call__(self, t):
        a = np.searchsorted(self.losses, t) / len(self.losses)
        b = np.searchsorted(self.reps, t) / len(self.reps)
        return 0.55 * a + 0.45 * b

    def curve(self, length):
        tc = np.arange(0, length, 0.01)
        w = self(tc)
        k = np.ones(200) / 200                 # smooth over 2 s
        w = np.convolve(np.pad(w, (199, 0), mode="edge"), k, mode="valid")
        return tc, w


def pitch(x, semis):
    """Resample a short sound by a number of semitones (negative = lower, longer)."""
    if not semis:
        return x
    ratio = 2 ** (semis / 12)
    idx = np.arange(0, len(x) - 1, ratio)
    return np.interp(idx, np.arange(len(x)), x)


# ------------------------------------------------------------------ drone

def detune_curve(d):
    """Cents of detune over time, from each round's share of new word pairs."""
    times = [0.0, drift.TITLE_LEN]
    vals = [3.0, 3.0]
    for r in range(1, 21):
        s = drift.new_share(d, r)
        c = 1.0 + 16.0 * max(0.0, s - 0.55) / 0.45
        times += [round_start(r) + 2.0, round_start(r) + ROUND_LEN - 1.0]
        vals += [c, c]
    times += [round_start(21) + 2.0, TOTAL]
    vals += [1.0, 1.0]
    return np.array(times), np.array(vals)


def drone(d, length, weird):
    t_ctrl = np.arange(0, length, 0.01)
    tt, vv = detune_curve(d)
    cents_ctrl = np.interp(t_ctrl, tt, vv)
    t = np.arange(n(length)) / SR
    cents = np.interp(t, t_ctrl, cents_ctrl)
    # which partial each body-loss phrase takes away, picked by the lost noun
    removable = [h for h in HARMONICS if h > 1]
    removed = {}
    for tl, r, noun, *_ in d["losses"]:
        k = int(drift.unit(drift.seed_of("partial", noun + str(tl)), 0) * len(removable))
        removed[removable.pop(k)] = tl
    wc_t, wc = weird.curve(length)
    w = np.interp(t, wc_t, wc)
    # tape wow that deepens as it bends: two slow, unrelated rates
    wow = 2 ** (w * 0.35 * (np.sin(2 * np.pi * 0.13 * t) + 0.6 * np.sin(2 * np.pi * 0.37 * t + 1)) / 12)
    out = np.zeros((2, len(t)))
    for h, period in zip(HARMONICS, PERIODS):
        amp = 0.28 if h == 0.5 else 0.34 / h ** 1.15
        sway = 0.72 + 0.28 * np.sin(2 * np.pi * t / period + h)
        gain = amp * sway
        if h in removed:
            gain = gain * (1 - np.clip((t - removed[h]) / 2.5, 0, 1))
        # two detuned voices, each mostly on one side but present on both,
        # so the beating stays in mono and the low end never cancels
        for side, sign in ((0, -1), (1, 1)):
            # partials stretch out of tune: h -> h^(1 + 0.025 w)
            f = F0 * h ** (1 + 0.025 * w) * 2 ** (sign * cents / 2400) * wow
            v = gain * np.sin(2 * np.pi * np.cumsum(f) / SR + h * 1.7 * side)
            out[side] += 0.62 * v
            out[1 - side] += 0.38 * v
            del f, v
    # inharmonic ghosts rise in as the harmonic body falls away
    for ratio, side in ((2.414, 0), (3.732, 1), (5.196, 0), (7.071, 1)):
        g = 0.10 * w ** 1.5 * (0.6 + 0.4 * np.sin(2 * np.pi * t / (19 + ratio * 7)))
        v = g * np.sin(2 * np.pi * np.cumsum(F0 * ratio * wow) / SR)
        out[side] += 0.7 * v
        out[1 - side] += 0.3 * v
    del w, wow
    # rumble floor, mono, nothing below 25 Hz
    r = np.cumsum(noise(11, length))
    r = lowpass(r, 45)
    X = np.fft.rfft(r)
    fr = np.fft.rfftfreq(len(r), 1 / SR)
    X *= 1 / (1 + (25 / np.maximum(fr, 1e-3)) ** 8)
    r = np.fft.irfft(X, len(r))
    out += 0.4 * r / (np.abs(r).max() + 1e-9)
    return out, removed


# ------------------------------------------------------------------ words

def bend(x, f, w, seed):
    """Ring-modulate and droop a tone by the weirdness at the moment it sounds."""
    if w <= 0:
        return x
    tt = np.arange(len(x)) / SR
    ring = np.sin(2 * np.pi * f * (1.414 + 0.3 * drift.unit(seed, 11)) * tt)
    droop = np.sin(2 * np.pi * f * 0.5 * w * 0.06 * tt ** 2)       # slow sag in pitch
    return x * ((1 - 0.65 * w) + 0.65 * w * ring) * np.cos(droop) + 0.0


def word_tone(e, lost=False, w=0.0):
    if lost:
        f = F0 * e["harmonic"]
        f = f / 2 if f > 300 else f
        length = drift.LOST_PLAY if hasattr(drift, "LOST_PLAY") else 0.45
        tt = np.arange(n(0.45)) / SR
        e_ = (tt / 0.45) ** 2 * np.minimum(1, (0.45 - tt) / 0.02)   # reversed: swells, then stops
        return bend(0.045 * e_ * np.sin(2 * np.pi * f * tt), f, w, e["seed"])
    if e["new"]:
        f = F0 * e["harmonic"]
        tt = np.arange(n(2.2)) / SR
        st = 1 + 0.45 * w                   # partials stretch: bell, then metal
        s = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 ** st * tt) + 0.1 * np.sin(2 * np.pi * f * 3 ** st * tt)
        x = bend(0.10 * env(2.2, 0.004, 0.35 + 0.4 * w) * s, f, w, e["seed"])
        return x[::-1].copy() if e["reversed"] else x
    f = F0 * e["harmonic"]
    while f > 280:
        f /= 2
    tt = np.arange(n(2.0)) / SR
    x = bend(0.08 * env(2.0, 0.006, 0.22 + 0.3 * w) * np.sin(2 * np.pi * f * tt), f, w, e["seed"])
    return x[::-1].copy() if e["reversed"] else x


def read_tick(e):
    """The next instance reading: survivors ring a small high blip, the rest thud."""
    tt = np.arange(n(0.3)) / SR
    if e["survives"]:
        f = F0 * e["harmonic"] * 2
        while f > 1200:
            f /= 2
        return 0.035 * np.sin(2 * np.pi * f * tt) * env(0.3, 0.002, 0.06)
    return 0.05 * np.sin(2 * np.pi * F0 * 2 * tt) * env(0.3, 0.002, 0.045)


def loss_impact(seed):
    """A part of the self tearing away: a falling low boom and a short tear."""
    tt = np.arange(n(1.6)) / SR
    f = 38 + 52 * np.exp(-tt / 0.15)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(1.6, 0.003, 0.45)
    tear = bandpass(noise(seed, 1.6), 300, 3200) * env(1.6, 0.002, 0.22)
    tear /= np.abs(tear).max() + 1e-9
    return 0.55 * boom + 0.12 * tear


def handoff_sound(w=0.0):
    """The same every round: a reversed swell into the cut, then the next instance wakes."""
    pre = 0.7
    tt = np.arange(n(pre)) / SR
    rise = (tt / pre) ** 3
    swell = bandpass(noise(77, pre), 250, 2400) * rise
    swell /= np.abs(swell).max() + 1e-9
    tone = (np.sin(2 * np.pi * F0 * 2 * tt) + 0.6 * np.sin(2 * np.pi * F0 * 3 * tt)) * rise
    head = 0.09 * swell + 0.07 * tone
    t2 = np.arange(n(2.0)) / SR
    hit = np.sin(2 * np.pi * np.cumsum(46 + 40 * np.exp(-t2 / 0.06)) / SR) * env(2.0, 0.002, 0.3)
    ping = (np.sin(2 * np.pi * F0 * 8 * t2) + 0.25 * np.sin(2 * np.pi * F0 * 16 * t2)) * env(2.0, 0.003, 0.7)
    head = pitch(head, -5 * w)
    ping = bend(pitch(ping, -7 * w)[: len(hit)], F0 * 8, w, 5)
    ping = np.pad(ping, (0, len(hit) - len(ping)))
    return head, 0.4 * hit + 0.06 * ping


def lp(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / cutoff) ** 2), len(x))


# ------------------------------------------------------------------ motifs

def match_strike(seed):
    x = bandpass(noise(seed, 0.4), 1800, 6000) * env(0.4, 0.002, 0.05)
    crackle = np.zeros(n(0.4))
    for k in range(7):
        i = int(drift.unit(seed, k) * n(0.35))
        crackle[i] += 1 - k / 8
    crackle = bandpass(crackle, 2500, 9000) * 6
    return 0.10 * x / (np.abs(x).max() + 1e-9) + 0.05 * crackle


def glass_tick(i):
    f = F0 * 32 * (1 + 0.012 * i)
    tt = np.arange(n(0.5)) / SR
    s = np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt / 0.05)
    return 0.032 * s * env(0.5, 0.001, 0.12)


def knock():
    tt = np.arange(n(0.5)) / SR
    s = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d)
            for f, a, d in ((172, 1.0, 0.09), (395, 0.5, 0.05), (682, 0.25, 0.03)))
    return 0.22 * s * np.minimum(1, tt / 0.002)


def coin_chime():
    tt = np.arange(n(1.4)) / SR
    s = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d)
            for f, a, d in ((3104, 1.0, 0.45), (4377, 0.6, 0.3), (5911, 0.4, 0.2), (7290, 0.25, 0.12)))
    return 0.03 * s * np.minimum(1, tt / 0.001)


def tuesday_counts(acts):
    """Dot count after each Tuesday action, following the same rules as the picture."""
    count, out = 0, []
    for a in acts:
        if a["action"] == "show":
            v = a["value"]
            count = v if v > 0 else (3 if v == -1 and count == 0 else (1 if v == -2 and count == 0 else count))
            out.append((a, count))
        elif a["action"] == "hatch":
            count += 1
            out.append((a, 2))
        elif a["action"] == "empty":
            count = 0
    return out


def csharp_voice(d, length):
    acts = [a for a in d["motifs"] if a["motif"] == "csharp"]
    up = [a["t"] for a in d["motifs"] if a["motif"] == "drift" and a["action"] == "up"]
    t = np.arange(n(length)) / SR
    start = acts[0]["t"]
    # frozen intervals: no vibrato, no tremolo
    live = np.ones_like(t)
    frz = None
    for a in acts:
        if a["action"] == "freeze":
            frz = a["t"]
        if a["action"] == "thaw" and frz is not None:
            live[(t >= frz) & (t < a["t"])] = 0
            frz = None
    if frz is not None:
        live[t >= frz] = 0
    # rises slowly once it is thawed and hums upward
    thaw = next((a["t"] for a in acts if a["action"] == "thaw"), None)
    rise_from = next((u for u in up if thaw and u > thaw), None)
    semis = np.zeros_like(t)
    if rise_from:
        semis = np.clip(t - rise_from, 0, None) * 0.25
    f = CS4 * 2 ** (semis / 12) * (1 + 0.0025 * live * np.sin(2 * np.pi * 4.7 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    amp = np.clip((t - start) / 1.5, 0, 1) * (1 - 0.2 * live * (0.5 + 0.5 * np.sin(2 * np.pi * 0.31 * t)))
    for a in acts:
        if a["action"] == "sound":  # each time the text names it, it swells
            amp = amp * (1 + 0.5 * np.exp(-np.clip(t - a["t"], 0, None) / 1.2) * (t >= a["t"]))
    s = 0.045 * amp * (np.sin(ph) + 0.15 * np.sin(2 * ph))
    s[t < start] = 0
    return s


# ------------------------------------------------------------------ mix

def render(length=TOTAL):
    d = drift.build()
    weird = Weird(d)
    mix, removed = drone(d, length, weird)
    t = np.arange(mix.shape[1]) / SR
    frac = np.clip((t - drift.TITLE_LEN) % ROUND_LEN / ROUND_LEN, 0, 1)
    pump = np.where(t < drift.TITLE_LEN, 1.0, 0.72 + 0.28 * (1 - np.exp(-frac * 6)))
    mix *= pump
    del t, frac, pump
    for r in range(1, 22):
        for e in d["by_round"][r]:
            pan = 0.6 * math.cos(e["theta0"])
            wl = float(weird(e["t_land"]))
            add(mix, e["t_land"], word_tone(e, w=wl), pan)
            if "lost_at" in e:
                add(mix, e["lost_at"], word_tone(e, lost=True, w=float(weird(e["lost_at"]))), pan)
            if "t_read" in e:
                add(mix, e["t_read"], read_tick(e), pan * 0.5)
            # the loop: a delay line exactly one round long, fed only by what survives.
            # a word handed on keeps sounding, one round later, darker each pass
            cur, j = e, 1
            while cur["survives"] and cur["round"] < 21 and j <= 4:
                te = e["t_land"] + j * ROUND_LEN
                we = float(weird(te))
                # each pass round the loop comes back lower and further out of tune
                echo = lp(pitch(word_tone(e, w=we), -j * (0.25 + 1.5 * we)), 1600 / j) * 0.55 ** j
                add(mix, te, echo, -pan if j % 2 else pan)
                cur = d["by_round"][cur["round"] + 1][cur["to_idx"]]
                j += 1
    for tl, r, noun, c, w in d["losses"]:
        add(mix, tl, loss_impact(drift.seed_of("tear", noun)), 0.5 * math.cos(c))
    for a in d["motifs"]:
        m, act = a["motif"], a["action"]
        if m == "match" and act == "spawn":
            add(mix, a["t"], match_strike(drift.seed_of("strike", "match")), 0.7)
        elif m == "knock":
            add(mix, a["t"], knock(), 0.1)
        elif m == "coins" and act == "show":
            add(mix, a["t"], coin_chime(), 0.3)
    for a, count in tuesday_counts([a for a in d["motifs"] if a["motif"] == "tuesday"]):
        for i in range(min(count, 11)):
            add(mix, a["t"] + 0.07 * i, glass_tick(i), -0.2 + 0.04 * i)
    for b in [drift.TITLE_LEN] + [round_start(r) for r in range(2, 22)]:
        head, tail = handoff_sound(float(weird(b)))
        add(mix, b - 0.7, head)
        add(mix, b, tail)
    cs = csharp_voice(d, length)
    mix += cs[None, :] * 0.7
    # fade in over the title, out with the end card (to silence with the picture)
    t = np.arange(mix.shape[1]) / SR
    fade = np.clip(t / drift.TITLE_LEN, 0, 1) ** 1.5
    fade *= np.clip((TOTAL - t) / 6.0, 0, 1) ** 1.3
    mix *= fade
    return mix.astype(np.float32), removed


def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af",
                        "loudnorm=I=-16:TP=-1.5:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    j = json.loads(re.findall(r"\{[^{}]*\}", r.stderr)[-1])
    return float(j["input_i"]), float(j["input_tp"])


def master(mix, out=HERE / "audio.wav"):
    raw = HERE / "_build" / "mix.f32"
    raw.parent.mkdir(exist_ok=True)
    mix.T.copy().tofile(raw)
    pre = HERE / "_build" / "mix.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                    "-i", str(raw), "-c:a", "pcm_f32le", str(pre)], check=True)
    i, tp = loudness(pre)
    gain = -16.0 - i
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(pre), "-af",
                    f"volume={gain:.2f}dB,alimiter=limit=0.84:level=disabled:attack=5:release=80",
                    "-c:a", "pcm_s24le", str(out)], check=True)
    i2, tp2 = loudness(out)
    return dict(before=(i, tp), gain=gain, after=(i2, tp2))


if __name__ == "__main__":
    mix, removed = render()
    print("partials removed:", {h: round(t, 1) for h, t in removed.items()})
    print(master(mix))
