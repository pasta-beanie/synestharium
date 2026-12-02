#!/usr/bin/env python3
"""
Reel 23 soundtrack: an ambient pad and deep drone, with an endlessly rising Shepard tone
woven quietly underneath, as one deterministic, sample-exact loop of the reel's length
(177.0 s), ducked under the narration.

    python3 reels/23/sound/soundtrack.py          -> reels/23/sound/bed.wav (48 kHz stereo float)

v2 (Ben, 2026-11-30: "make the shepard tone quieter and put an ambient drone over it"):
the Shepard tone sits ~10 dB under an ambient pad and is sent mostly through a long
reverb, so it reads as a slow rising shimmer rather than a set of pure tones.

Shepard tone
  K sinusoidal "lives", one octave apart, each gliding up exactly one octave every
  C = T/6 = 29.5 s, with a loudness bell over log-frequency (Gaussian x Hann) that is
  exactly zero where a life enters (20 Hz) and leaves (10 kHz): nothing is ever reset.
  Closed-form phase (integral of frequency): phase-continuous. Lives start every C s, so
  the signal has period C, hence period T.
Ambient pad
  An open chord of stacked just fifths (A2 E3 B3 F#4, with A3 and E4 doublings), each note
  five slightly detuned voices spread across the stereo field, soft harmonics whose
  brightness drifts, and each note swelling on its own slow cycle, so the chord's colour
  keeps changing. Every frequency is a multiple of 1/T Hz: exactly periodic.
Deep drone
  A1 E2 A2 E3 with soft harmonics, under the pad.
Air
  Band-limited noise made periodic by construction (random-phase spectrum of exactly N
  samples), breathing slowly.
Space
  One long reverb (RT60 ~6 s) applied as a *circular* convolution over the whole loop, so
  the tails that run past the end wrap into the start: the reverb is seamless too.
Ducking
  From the narration's envelope (attack 120 ms, release 700 ms), computed circularly.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
SR = 48000
T = TIMING["visual_s"]                       # 177.0
N = int(round(T * SR))
OFF = TIMING["narration_offset_s"]
CYCLES = 6
C = T / CYCLES                               # 29.5 s per octave
TAU = 2 * np.pi

# Shepard
F_LO = 20.0
K = 9                                        # octaves in one life: 20 Hz -> 10240 Hz
XC = np.log2(240.0 / F_LO)                   # bell centre, octaves above F_LO
SIGMA = 1.05                                 # bell width, octaves
DETUNE = 0.0011                              # +-1.9 cents for the side voices
SIDE = 0.30                                  # detuned side voices relative to the centre (mono-safe)
SHEP_SPEC_DUCK = 0.35                        # bell centre moves down this many octaves under speech
# Ambient pad: just fifths on A
PAD_NOTES = [110.0, 165.0, 247.5, 371.25, 220.0, 330.0]      # A2 E3 B3 F#4 A3 E4
PAD_GAIN = [1.0, 0.85, 0.55, 0.30, 0.50, 0.28]
PAD_SWELL = [1, 2, 3, 1, 2, 3]               # swell cycles per loop, per note
PAD_DETUNE_K = [-43, -17, 0, 19, 41]         # voice detune, in units of 1/T Hz (~ +-0.24 Hz)
PAD_PAN = [-1.0, -0.5, 0.0, 0.5, 1.0]
# Deep drone
DRONE_NOTES = [55.0, 82.5, 110.0, 165.0]     # A1 E2 A2 E3
DRONE_GAIN = [0.72, 0.55, 0.42, 0.16]
# Mix (RMS relative to the pad)
LV_SHEP = 0.30                               # ~ -10.5 dB under the pad
LV_DRONE = 0.55
LV_AIR = 0.08
SHEP_DRY = 0.35                              # most of the Shepard tone is heard through the reverb
REV_WET = 0.55
RT60 = 6.0
DUCK_DB = 3.0                                # whole bed under the voice
SHEP_DUCK_DB = 3.0                           # extra for the Shepard tone
TARGET_LUFS = -24.5                          # bed alone, no ducking (matches the usual beds)


def narration_activity():
    """0..1 'voice present' envelope on the reel clock, circular, smoothed attack/release."""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(REEL / "narration.wav"), "-f", "f32le",
                          "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(pcm, dtype=np.float32).astype(np.float64)
    x = np.zeros(N)
    o = int(round(OFF * SR))
    x[o:o + len(v)] = v[:N - o]
    hop = 240                                                  # 5 ms
    frames = np.sqrt(np.convolve(x ** 2, np.ones(hop * 6) / (hop * 6), mode="same")[::hop])
    db = 20 * np.log10(frames + 1e-9)
    act = (db > db.max() - 38).astype(float)
    a_up, a_dn = np.exp(-hop / (0.12 * SR)), np.exp(-hop / (0.70 * SR))
    y, out = 0.0, np.zeros_like(act)
    for _ in range(2):                                          # circular: second pass is settled
        for i, a in enumerate(act):
            k = a_up if a > y else a_dn
            y = k * y + (1 - k) * a
            out[i] = y
    return np.interp(np.arange(N) / hop, np.arange(len(out)), out)


def shepard(t, act):
    out = np.zeros((len(t), 2))
    tm = np.mod(t, C)
    xc = XC + 0.30 * np.sin(TAU * t / T + 0.7) - SHEP_SPEC_DUCK * act
    for k in range(K):
        x = (tm + k * C) / C                                  # this life's position, octaves above F_LO
        env = np.exp(-0.5 * ((x - xc) / SIGMA) ** 2) * np.sin(np.pi * x / K) ** 2
        base = TAU * F_LO * C / np.log(2) * (np.exp2(x) - 1.0)   # integral of 2*pi*f
        centre = np.sin(base)
        for ch, d in enumerate((DETUNE, -DETUNE)):
            out[:, ch] += env * (centre + SIDE * np.sin(base * (1 + d) + 0.4 + ch))
    return out


def q(f):
    """Round a frequency to a whole number of cycles per loop."""
    return np.round(f * T) / T


def pad(t):
    global SWELL_PH
    SWELL_PH = iter([0.75, np.pi - 0.75, 0.75, np.pi - 0.9, 0.9, np.pi - 0.75])
    rng = np.random.default_rng(2301)
    out = np.zeros((len(t), 2))
    bright = 0.50 + 0.22 * np.sin(TAU * 2 * t / T + 0.3)        # timbre drift, 2 cycles per loop
    for f0, g, sw in zip(PAD_NOTES, PAD_GAIN, PAD_SWELL):
        swell = 0.55 + 0.45 * np.sin(TAU * sw * t / T + next(SWELL_PH))   # chord well present at the seam
        for dk, pan in zip(PAD_DETUNE_K, PAD_PAN):
            gl, gr = 0.5 + 0.32 * pan, 0.5 - 0.32 * pan
            for h in range(1, 6):
                f = q(h * (f0 + dk / T))
                a = g * swell * (1.0 / h) ** 2 * bright ** (h - 1)
                s = a * np.sin(TAU * f * t + rng.uniform(0, TAU))
                out[:, 0] += gl * s
                out[:, 1] += gr * s
    return out


def drone(t):
    rng = np.random.default_rng(230)
    out = np.zeros((len(t), 2))
    for f0, g in zip(DRONE_NOTES, DRONE_GAIN):
        for h in range(1, 7):
            a = g / h ** 1.7
            qq = rng.integers(1, 6)
            lfo = 0.62 + 0.38 * np.sin(TAU * qq * t / T + rng.uniform(0, TAU))
            centre = np.sin(TAU * q(f0 * h) * t + rng.uniform(0, TAU))
            for ch, side in enumerate((-1, 1)):
                f = (np.round(f0 * h * T) + side * 7) / T
                out[:, ch] += a * lfo * (centre + 0.30 * np.sin(TAU * f * t + rng.uniform(0, TAU)))
    return out


def air():
    """Periodic band-limited noise (exactly N samples per cycle), breathing slowly."""
    rng = np.random.default_rng(2302)
    f = np.fft.rfftfreq(N, 1 / SR)
    shape = 1 / np.sqrt(np.maximum(f, 20)) * (f / 250) ** 2 / (1 + (f / 250) ** 2) / (1 + (f / 1400) ** 4)
    out = np.zeros((N, 2))
    for ch in range(2):
        X = shape * np.exp(1j * rng.uniform(0, TAU, len(f)))
        out[:, ch] = np.fft.irfft(X, N)
    t = np.arange(N) / SR
    breath = 0.5 + 0.5 * np.sin(TAU * 5 * t / T + 1.9) * np.sin(TAU * 2 * t / T + 0.4)
    return out * breath[:, None]


def circular_reverb(x):
    """Long, dark, decorrelated stereo reverb as a circular convolution over the loop."""
    rng = np.random.default_rng(2303)
    n_ir = int(SR * RT60 * 1.4)
    t = np.arange(n_ir) / SR
    env = 10 ** (-3 * t / RT60) * np.minimum(1, t / 0.08)       # soft onset, -60 dB at RT60
    pre = int(0.035 * SR)
    f = np.fft.rfftfreq(N, 1 / SR)
    band = (1j * f / 140 / (1 + 1j * f / 140)) / (1 + 1j * f / 3800)
    out = np.zeros_like(x)
    for ch in range(2):
        ir = np.zeros(N)
        ir[pre:pre + n_ir] = rng.standard_normal(n_ir) * env
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch]) * np.fft.rfft(ir) * band, N)
    return out


def lufs(x):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                        "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True)
    for line in p.stderr.decode().splitlines()[::-1]:
        if line.strip().startswith("I:"):
            return float(line.split()[1])
    raise RuntimeError("no loudness")


def rms(x):
    return np.sqrt(np.mean(x ** 2))


def main():
    act = narration_activity()
    shep, pd, dr = (np.zeros((N, 2)) for _ in range(3))
    step = SR * 10
    for s0 in range(0, N, step):
        t = np.arange(s0, min(N, s0 + step)) / SR
        sl = slice(s0, s0 + len(t))
        shep[sl] = shepard(t, act[sl])
        pd[sl] = pad(t)
        dr[sl] = drone(t)
    ai = air()
    pd /= rms(pd)
    shep *= LV_SHEP / rms(shep)
    dr *= LV_DRONE / rms(dr)
    ai *= LV_AIR / rms(ai)
    shep *= 10 ** (-SHEP_DUCK_DB * act / 20)[:, None]
    dry = pd + dr + ai + SHEP_DRY * shep
    send = pd + 0.5 * dr + ai + shep
    wet = circular_reverb(send)
    wet *= rms(dry) / rms(wet)
    bed_undocked = 0.75 * dry + REV_WET * wet
    bed = bed_undocked * 10 ** (-DUCK_DB * act / 20)[:, None]
    gain = 10 ** ((TARGET_LUFS - lufs(bed_undocked)) / 20)
    bed *= gain
    out = HERE / "bed.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_f32le", str(out)], input=bed.astype(np.float32).tobytes(), check=True)
    # stems for checking balance (Shepard alone, dry and through the reverb, at the final gain)
    sh_only = (0.75 * SHEP_DRY * shep + REV_WET * circular_reverb(shep) * rms(dry) / rms(wet)) * gain
    shepard_share = 20 * np.log10(rms(sh_only) / rms(bed_undocked * gain))
    print(f"wrote {out}  {N} samples = {N / SR:.3f} s  peak {np.abs(bed).max():.3f}  "
          f"LUFS(undocked) {TARGET_LUFS}  Shepard tone {shepard_share:.1f} dB relative to the whole bed")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_f32le", str(HERE / "check" / "stem_shepard.wav")],
                   input=sh_only.astype(np.float32).tobytes(), check=True)


if __name__ == "__main__":
    sys.exit(main())
