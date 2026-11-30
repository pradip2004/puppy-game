"""Synthesises all game sound effects (no samples, no licences needed).

  python tools/make_sfx.py      -> assets/sfx/*.wav (44.1 kHz, 16-bit mono)
"""
import math
import os
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(3)


def t_(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, a, d, sustain=0.0, r=None):
    """attack/decay envelope over n samples (times in seconds)."""
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-4))
    e *= np.where(t > a, sustain + (1 - sustain) * np.exp(-(t - a) / max(d, 1e-4)), 1.0)
    if r:
        e *= np.clip((t[-1] - t) / r, 0, 1)
    return e


def lowpass(x, cutoff):
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def bandnoise(n, lo, hi):
    x = rng.normal(0, 1, n)
    return lowpass(x, hi) - lowpass(x, lo)


def saw(freq, t, vib=0.0, vib_rate=5.5):
    ph = np.cumsum(freq * (1 + vib * np.sin(2 * math.pi * vib_rate * t)) / SR) if np.ndim(freq) else \
        np.cumsum(np.full_like(t, freq) * (1 + vib * np.sin(2 * math.pi * vib_rate * t)) / SR)
    return 2 * (ph % 1.0) - 1


def brass(freq, dur, vib=0.006, bright=2600):
    t = t_(dur)
    x = saw(freq, t, vib) * 0.6 + np.sin(2 * math.pi * np.cumsum(np.full_like(t, freq)) / SR) * 0.4
    swell = np.minimum(1, t / 0.04) * (0.8 + 0.2 * np.minimum(1, t / 0.2))
    x = lowpass(x * swell, bright)
    return x * env(len(t), 0.02, 9, 0.9, r=0.08)


def save(name, x, gain=0.9):
    x = np.asarray(x, dtype=np.float64)
    x = x / (np.max(np.abs(x)) + 1e-9) * gain
    pcm = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("WROTE", name, "%.2fs" % (len(x) / SR))


def seq(parts):
    """parts: list of (start_sec, array) -> mixed array."""
    end = max(s + len(a) / SR for s, a in parts)
    out = np.zeros(int(end * SR) + 1)
    for s, a in parts:
        i = int(s * SR)
        out[i:i + len(a)] += a
    return out


# ------------------------------------------------------------------ sounds
def key_press():
    """soft wooden key 'tock' for touching the board."""
    t = t_(0.09)
    x = np.sin(2 * math.pi * 520 * t) * env(len(t), 0.001, 0.025) + 0.5 * np.sin(2 * math.pi * 1040 * t) * env(len(t), 0.001, 0.012)
    x += bandnoise(len(t), 1500, 5000) * env(len(t), 0.0005, 0.006) * 0.4
    save("key.wav", x, 0.55)


def brush():
    """quick brush swish for painting an X."""
    n = int(SR * 0.16)
    t = np.arange(n) / SR
    sweep_env = np.sin(np.clip(t / 0.16, 0, 1) * math.pi) ** 1.5
    x = bandnoise(n, 1800, 7000) * sweep_env
    x += bandnoise(n, 600, 2200) * sweep_env * 0.4
    save("brush.wav", x, 0.5)


def erase():
    n = int(SR * 0.12)
    t = np.arange(n) / SR
    e = np.sin(np.clip(t / 0.12, 0, 1) * math.pi) ** 2
    save("erase.wav", bandnoise(n, 900, 3500) * e, 0.35)


def pup():
    """happy 'boop' + little yip for placing a pup."""
    t = t_(0.2)
    f = 520 + 520 * np.minimum(1, t / 0.07)
    x = np.sin(2 * math.pi * np.cumsum(f) / SR) * env(len(t), 0.003, 0.07)
    x += 0.35 * np.sin(2 * math.pi * np.cumsum(f * 2) / SR) * env(len(t), 0.003, 0.04)
    t2 = t_(0.12)
    f2 = 1300 - 300 * (t2 / 0.12)
    yip = np.sin(2 * math.pi * np.cumsum(f2) / SR) * env(len(t2), 0.004, 0.05) * 0.5
    save("pup.wav", seq([(0, x), (0.07, yip)]), 0.7)


def wrong():
    """soft low 'bonk' + buzz for a mistake."""
    t = t_(0.38)
    f = 190 - 70 * (t / 0.38)
    sq = np.sign(np.sin(2 * math.pi * np.cumsum(f) / SR))
    x = lowpass(sq, 1400) * env(len(t), 0.004, 0.18) * (0.75 + 0.25 * np.sin(2 * math.pi * 28 * t))
    thud = np.sin(2 * math.pi * 90 * t) * env(len(t), 0.002, 0.06)
    save("wrong.wav", x * 0.7 + thud, 0.7)


def region():
    """sparkly ding when a colour region gets its pup."""
    parts = []
    for i, f in enumerate((1318.5, 1760.0, 2637.0)):
        t = t_(0.5)
        bell = sum(np.sin(2 * math.pi * f * h * t) / h ** 1.6 for h in (1, 2.76, 5.4)) * env(len(t), 0.002, 0.22)
        parts.append((i * 0.06, bell))
    save("region.wav", seq(parts), 0.45)


def hint():
    parts = []
    for i, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):
        t = t_(0.45)
        parts.append((i * 0.07, np.sin(2 * math.pi * f * t) * env(len(t), 0.002, 0.18)))
    save("hint.wav", seq(parts), 0.5)


def click():
    t = t_(0.06)
    x = np.sin(2 * math.pi * 1500 * t) * env(len(t), 0.0005, 0.012) + bandnoise(len(t), 2000, 8000) * env(len(t), 0.0003, 0.004) * 0.4
    save("click.wav", x, 0.45)


def win():
    """trumpet fanfare: da-da-da DAAA (C major)."""
    C5, E5, G5, C6 = 523.25, 659.25, 783.99, 1046.5
    parts = [(0.0, brass(G5 / 2 * 2, 0.13)), (0.15, brass(G5, 0.13)), (0.3, brass(G5, 0.13)),
             (0.45, brass(C6, 0.75, vib=0.012)), (0.45, 0.6 * brass(E5, 0.75)), (0.45, 0.5 * brass(C5, 0.75))]
    x = seq(parts)
    # little sparkle on top
    t = t_(0.8)
    sp = sum(np.sin(2 * math.pi * f * t) for f in (2093, 2637, 3136)) * env(len(t), 0.002, 0.25) * 0.15
    save("win.wav", seq([(0, x), (0.45, sp)]), 0.85)


def lose():
    """sad trombone: wah wah wah waaah."""
    notes = [(0.0, 392.0, 0.32), (0.36, 370.0, 0.32), (0.72, 349.2, 0.32)]
    parts = [(s, brass(f / 2, d, vib=0.004, bright=1400)) for s, f, d in notes]
    t = t_(1.2)
    f = 329.6 / 2 * (1 + 0.025 * np.sin(2 * math.pi * 6 * t) * np.minimum(1, t / 0.3))
    x = saw(f, t) * 0.6
    x = lowpass(x, 1300) * env(len(t), 0.03, 9, 0.9, r=0.35)
    parts.append((1.08, x))
    save("lose.wav", seq(parts), 0.8)


def toot():
    """short trumpet note loop accent used while the win pup plays."""
    save("toot.wav", brass(783.99, 0.22, vib=0.01), 0.5)


if __name__ == "__main__":
    for f in (key_press, brush, erase, pup, wrong, region, hint, click, win, lose, toot):
        f()
