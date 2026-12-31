"""Voices of the Berce-Colline, all computed here: its steps on earth and in water, its song, the creaking of its
roots, its breath, the water that leaves its back and the bell of the halt.
python colosse_sons.py <output folder>      (numpy, scipy, ffmpeg)"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal

SR = 44100
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def t_(s):
    return np.arange(int(s * SR)) / SR


def band(x, lo, hi, order=2):
    if lo <= 0:
        return signal.sosfilt(signal.butter(order, hi, "low", fs=SR, output="sos"), x)
    return signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def env(t, attack, decay, power=1.0):
    return np.clip(t / attack, 0, 1) ** 1.5 * np.exp(-np.maximum(t - attack, 0) / decay) ** power


def room(x, seconds, wet, dark=2600, seed=0):
    """A valley: a long soft tail with a few far echoes."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.normal(size=(2, n)) * np.exp(-t * 6.9 / seconds)
    ir *= np.clip(t / 0.05, 0, 1)
    ir = np.stack([band(c, 40, dark) for c in ir])
    for d, g in ((0.19, 0.6), (0.37, 0.4), (0.61, 0.28)):
        for c in range(2):
            ir[c, int((d + 0.013 * c) * SR)] += g * 9
    ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    x = np.pad(x, (0, n))
    out = np.stack([x + wet * signal.fftconvolve(x, c)[:len(x)] for c in ir])
    return out


def save(name, x, peak=0.89, fade=0.05, loop=False):
    x = np.atleast_2d(x)
    if not loop:
        n = int(fade * SR)
        x[:, -n * 6:] *= np.linspace(1, 0, n * 6) ** 2
        x[:, :64] *= np.linspace(0, 1, 64)
    x = x / np.abs(x).max() * peak
    pcm = (x.T * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", str(len(x)), "-i", "-", "-c:a", "libvorbis", "-q:a", "4", str(OUT / f"{name}.ogg")], input=pcm, check=True)
    print(name, round(x.shape[1] / SR, 1), "s")


def crumbs(rng, seconds, n, lo, hi, decay):
    """Earth and pebbles that settle."""
    x = np.zeros(int(seconds * SR))
    for _ in range(n):
        at = rng.exponential(decay)
        l = rng.uniform(0.004, 0.03)
        k = int(at * SR)
        m = int(l * 6 * SR)
        if k + m >= len(x):
            continue
        tt = np.arange(m) / SR
        f = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        x[k:k + m] += rng.uniform(0.2, 1) * np.exp(-at / decay * 0.6) * np.exp(-tt / l) * (np.sin(TAU * f * tt + rng.uniform(0, 6)) * 0.5 + rng.normal(size=m) * 0.5)
    return x


TAU = 2 * np.pi


def step(seed):
    rng = np.random.default_rng(seed)
    t = t_(2.6)
    f0 = rng.uniform(29, 33)
    phase = TAU * np.cumsum(f0 + 44 * np.exp(-t / 0.055)) / SR
    x = 1.0 * np.sin(phase) * env(t, 0.012, 0.42)
    x += 0.45 * np.sin(phase * 1.51 + 1) * env(t, 0.02, 0.26)
    x += 1.6 * band(rng.normal(size=len(t)), 24, 95) * env(t, 0.03, 0.55)
    x += 0.7 * band(rng.normal(size=len(t)), 90, 420) * env(t, 0.008, 0.16)
    x += 0.16 * band(rng.normal(size=len(t)), 500, 2400) * env(t, 0.05, 0.38)          # grass and air under the sole
    x += 0.10 * band(crumbs(rng, 2.6, 150, 300, 2600, 0.5), 200, 5000)
    x = np.tanh(x * 1.3)
    save("pas_%d" % seed, room(x, 2.4, 0.42, 900, seed))


def splash(seed):
    rng = np.random.default_rng(seed + 50)
    t = t_(3.4)
    phase = TAU * np.cumsum(31 + 30 * np.exp(-t / 0.09)) / SR
    x = 0.8 * np.sin(phase) * env(t, 0.02, 0.4)
    n = rng.normal(size=len(t))
    x += 0.9 * band(n, 120, 900) * env(t, 0.06, 0.5)
    x += 0.55 * band(rng.normal(size=len(t)), 700, 5200) * env(t, 0.16, 0.62) * (0.7 + 0.3 * band(rng.normal(size=len(t)), 0, 9) * 60).clip(0.2, 1.6)
    drops = np.zeros(len(t))
    for _ in range(150):                                # what falls back
        at = 0.35 + rng.gamma(2.2, 0.38)
        l = rng.uniform(0.008, 0.03)
        k, m = int(at * SR), int(l * 7 * SR)
        if k + m >= len(t):
            continue
        tt = np.arange(m) / SR
        f = np.exp(rng.uniform(np.log(420), np.log(2400)))
        drops[k:k + m] += rng.uniform(0.1, 1) ** 2 * np.exp(-tt / l) * np.sin(TAU * (f + f * 9 * tt) * tt)
    x += 0.35 * drops * np.exp(-t / 2.0)
    save("eau_%d" % seed, room(np.tanh(x), 1.8, 0.30, 3000, seed + 9))


def song(name, notes, seconds, seed):
    """A choir of one: a hollow chest, a slow glide from note to note, two throats a little apart."""
    rng = np.random.default_rng(seed)
    t = t_(seconds)
    at = np.array([n[0] for n in notes]) * seconds
    semi = np.interp(t, at, [n[1] for n in notes])
    semi = signal.sosfiltfilt(signal.butter(2, 1.6, "low", fs=SR, output="sos"), semi)
    loud = np.interp(t, at, [n[2] for n in notes])
    loud = signal.sosfiltfilt(signal.butter(2, 2.2, "low", fs=SR, output="sos"), loud).clip(0)
    wander = signal.sosfiltfilt(signal.butter(2, 0.9, "low", fs=SR, output="sos"), rng.normal(size=len(t)))
    wander *= 0.10 / wander.std()
    x = np.zeros(len(t))
    for detune, gain in ((0.0, 1.0), (0.09, 0.55), (-11.98, 0.40)):
        vib = 0.16 * np.sin(TAU * (4.1 + detune) * t + detune * 30) * np.clip((t - 1.0) / 2.5, 0, 1)
        f = 73.42 * 2 ** ((semi + vib + wander + detune) / 12)
        ph = TAU * np.cumsum(f) / SR
        for h in range(1, 15):
            fh = f * h
            # A mouth that opens on the loud notes: two slow formants.
            open_ = 0.35 + 0.65 * loud
            form = np.exp(-((fh - (170 + 160 * open_)) / 120) ** 2) + 0.55 * np.exp(-((fh - (430 + 260 * open_)) / 170) ** 2) + 0.10 * np.exp(-((fh - 1150) / 300) ** 2)
            x += gain * (0.18 / h + form) * np.sin(h * ph + h * detune * 7) / h ** 0.35
    x *= loud
    breath = band(rng.normal(size=len(t)), 160, 1100) * (0.12 * loud + 0.10 * np.exp(-((t - 0.35) / 0.25) ** 2))
    x = x / np.abs(x).max() + breath * 0.5
    x *= 1 + 0.10 * np.sin(TAU * 11.3 * t) * np.clip(0.6 - loud, 0, 1)
    save(name, room(x, 5.5, 0.62, 1500, seed), 0.86)


def creak(seed):
    """Roots and old wood: stick and slip, through the resonances of a trunk."""
    rng = np.random.default_rng(seed + 90)
    t = t_(2.2)
    x = np.zeros(len(t))
    at = 0.05
    rate = rng.uniform(14, 24)
    while at < 1.7:
        k = int(at * SR)
        x[k] += rng.uniform(0.4, 1) * np.sin(np.pi * min(at / 1.7, 1)) ** 0.7
        rate *= np.exp(rng.normal(0, 0.10)) * (1.012 if at < 0.8 else 0.985)
        at += 1 / np.clip(rate, 9, 60)
    y = np.zeros(len(t))
    for f, q, g in ((96, 9, 1.0), (173, 12, 0.8), (311, 16, 0.6), (540, 20, 0.35), (870, 22, 0.16)):
        f *= rng.uniform(0.92, 1.08)
        b, a = signal.iirpeak(f, q, fs=SR)
        y += g * signal.lfilter(b, a, x)
    y += 0.02 * band(rng.normal(size=len(t)), 200, 1500) * np.abs(signal.hilbert(y)) / (np.abs(y).max() + 1e-9) * 8 * np.abs(y).max()
    save("bois_%d" % seed, room(y / np.abs(y).max(), 2.0, 0.35, 1600, seed + 3), 0.8)


def breath():
    """In and out, nine seconds, like the pulse of marche.gd."""
    rng = np.random.default_rng(5)
    t = t_(9.0)
    n = np.tile(rng.normal(size=len(t)), 1)
    cyc = np.sin(TAU * t / 9.0)
    inn, out = np.clip(cyc, 0, 1) ** 1.6, np.clip(-cyc, 0, 1) ** 1.3
    F = np.fft.rfft(n)
    f = np.fft.rfftfreq(len(n), 1 / SR)
    lo = np.fft.irfft(F * np.exp(-((np.log2(np.maximum(f, 1) / 190)) / 0.9) ** 2), len(n))
    hi = np.fft.irfft(F * np.exp(-((np.log2(np.maximum(f, 1) / 520)) / 0.8) ** 2), len(n))
    x = hi / hi.std() * inn * 0.55 + lo / lo.std() * out
    x += 0.35 * np.sin(TAU * np.round(41 * 9) / 9 * t) * out ** 2
    save("souffle", np.stack([x, np.roll(x, 400)]) , 0.7, loop=True)


def trickle():
    rng = np.random.default_rng(8)
    n = int(7.0 * SR)
    x = np.zeros(n)
    for _ in range(2600):
        k = rng.integers(n)
        l = rng.uniform(0.004, 0.022)
        m = int(l * 7 * SR)
        tt = np.arange(m) / SR
        f = np.exp(rng.uniform(np.log(500), np.log(3400)))
        s = rng.uniform(0.05, 1) ** 2 * np.exp(-tt / l) * np.sin(TAU * (f + f * 7 * tt) * tt)
        idx = (k + np.arange(m)) % n
        x[idx] += s
    F = np.fft.rfft(rng.normal(size=n))
    f = np.fft.rfftfreq(n, 1 / SR)
    hiss = np.fft.irfft(F * np.exp(-((np.log2(np.maximum(f, 1) / 1700)) / 1.3) ** 2), n)
    x = x / x.std() + 0.55 * hiss / hiss.std()
    save("ruisseau", np.stack([x, np.roll(x, 3000)]), 0.6, loop=True)


def bell():
    t = t_(5.5)
    x = np.zeros(len(t))
    f0 = 622.25
    rng = np.random.default_rng(2)
    for r, g, d in ((0.5, 0.35, 3.0), (1.0, 1.0, 2.4), (1.0035, 0.5, 2.1), (1.19, 0.55, 1.7), (1.51, 0.35, 1.2), (2.0, 0.75, 1.3), (2.66, 0.30, 0.7), (3.02, 0.25, 0.55), (4.1, 0.18, 0.35), (5.3, 0.12, 0.2)):
        x += g * np.sin(TAU * f0 * r * t + rng.uniform(0, 6)) * np.exp(-t / d)
    x += 0.5 * band(rng.normal(size=len(t)), 1800, 7000) * np.exp(-t / 0.012)
    save("cloche", room(x * np.clip(t / 0.002, 0, 1), 2.0, 0.22, 4000, 4), 0.8)


for k in (1, 2, 3):
    step(k)
    creak(k)
for k in (1, 2):
    splash(k)
# Slow phrases on the notes of the evening bells: D, A, F, E.
song("chant_1", [(0, -5, 0), (0.08, -5, 0.5), (0.22, 0, 0.9), (0.45, 0, 1.0), (0.58, 3, 0.8), (0.72, 2, 0.75), (0.86, 0, 0.4), (1, -5, 0)], 9.5, 1)
song("chant_2", [(0, 0, 0), (0.10, 0, 0.7), (0.32, 0, 0.9), (0.42, 7, 1.0), (0.62, 7, 0.85), (0.76, 3, 0.6), (0.90, 0, 0.3), (1, 0, 0)], 11.0, 2)
song("chant_3", [(0, 2, 0), (0.12, 3, 0.8), (0.40, 0, 0.8), (0.70, -5, 0.6), (0.90, -5, 0.3), (1, -7, 0)], 7.5, 3)
breath()
trickle()
bell()
