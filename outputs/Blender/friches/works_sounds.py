"""Voices of the gestures of the places (Les Friches, works lot): fog horn, train of 8.12, clock, winches, molten
iron, singing stones. Everything is synthesised with the helpers of sounds.py, nothing is recorded.
python works_sounds.py [name ...]   ->  VesperGodot/friches/sites/works/sfx/<name>.ogg (mono, played in 3D)
"""
import os
import sys

import numpy as np

from sounds import (N, SR, bp, burst, close, curve, drive, encode, finish, hp, hump, lp, Mix, modal, morph, noise, perc,
                    pk, plate, ring, saw, seed, space, thump, tone, tt, wander)

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "VesperGodot", "friches", "sites", "works", "sfx"))
ALL = {}


def voice(loud, loop=False, q=2):
    def deco(fn):
        ALL[fn.__name__] = (fn, loud, loop, q)
        return fn
    return deco


@voice(-13.0, q=3)
def corne(r):
    """Fog horn of the stranded ship: one long note, a second a fourth below, brass that shakes with rust."""
    m = Mix(9.0)
    for at, f0, d in ((0.0, 98.0, 2.7), (3.0, 73.4, 3.4)):
        n = N(d)
        f = f0 * curve([(0, 0.93), (0.25, 1.0), (d - 0.3, 1.0), (d, 0.95)], n) * (1 + 0.004 * wander(r, n, 7))
        x = saw(f) + 0.8 * saw(f * 1.004, 0.3) + 0.5 * saw(f * 0.5, 0.1)
        x = drive(lp(x, 900) + 0.25 * bp(x, 700, 1900), 1.6)
        x = x + 0.10 * noise(r, n, 300, 3000, -3)
        x = ring(x, (210, 440, 690, 1180), (0.05, 0.05, 0.035, 0.02), (0.03, 0.03, 0.02, 0.02)) + 0.6 * x
        m.add(x * hump(n, 0, 0.35, d, 0.35) * close(n, 0.12), at)
    return space(pk(m.x), "valley", 0.55, 2.8, 1)


@voice(-16.0, q=3)
def train(r):
    """The 8.12 that nobody sees: a whistle over the hill, wheels on the joints, wind, then grass again."""
    D = 15.0
    n = N(D)
    m = Mix(D + 1)
    # Whistle: three notes, breath under them; it falls by a third of a tone as it goes by.
    for at, d in ((0.3, 0.9), (1.5, 1.9)):
        k = N(d)
        env = hump(k, 0, 0.12, d, 0.4)
        x = np.zeros(k)
        for f, g in ((587, 1.0), (698, 0.8), (880, 0.6)):
            w = f * curve([(0, 0.97), (0.15, 1.0), (d, 0.985)], k) * (1 + 0.003 * wander(r, k, 9))
            x += g * (tone(w) + 0.22 * tone(w * 2.0) + 0.08 * tone(w * 3.01))
        x += 0.35 * noise(r, k, 900, 5000, -3)
        m.add(space(lp(x, 3800) * env, "valley", 0.7, 2.0, 1), at, 0.30)
    # Wheels: pairs of blows, nearer and nearer, then away.
    near = hump(n, 2.5, 8.6, 14.6, 1.6)
    t = 3.4
    while t < 14.2:
        g = float(np.interp(t, np.arange(n) / SR, near))
        for o, a in ((0.0, 1.0), (0.15, 0.85), (0.52, 0.9), (0.67, 0.75)):
            hit = thump(150, 70, 0.22, 0.02, 0.06, dirt=0.5) + 0.5 * plate(r, 0.22, r.uniform(620, 700), 7, 0.05, 0.6)
            m.add(lp(hit, 700 + 3800 * g), t + o + r.uniform(-0.006, 0.006), 0.85 * a * g)
        t += 1.30
    roll = morph(noise(r, n, 40, 6000, -4), lambda a, f: np.exp(-(np.log2(np.maximum(f, 20) / (180 + 900 * np.interp(a, [2.5, 8.6, 14.6], [0, 1, 0]))) / 1.6) ** 2))
    m.add(roll * near * (1 + 0.25 * wander(r, n, 9)), 0, 0.42)
    k = N(D)                                                     # puffs of steam under the roll
    puff = noise(r, k, 500, 4500, -4) * np.clip(np.sin(np.arange(k) / SR * 2 * np.pi * 3.1), 0, 1) ** 3 * near
    m.add(puff, 0, 0.22)
    leaves = noise(r, k, 2200, 9000, -3) * hump(k, 6.0, 9.4, 14.8, 1.0) * (1 + 0.4 * wander(r, k, 5))
    m.add(leaves, 0, 0.10)
    return m.x


@voice(-24.0, loop=True, q=2)
def tictac(r):
    """Great clock heard from its own room: escapement twice in two seconds, wood and brass."""
    x = np.zeros(N(2.0))
    for at, base in ((0.0, 1350), (1.0, 1120)):
        k = pk(plate(r, 0.35, base, 9, 0.035, 0.6)) + 0.7 * pk(plate(r, 0.35, base * 0.31, 6, 0.06, 0.4)) + 0.5 * thump(190, 110, 0.35, 0.02, 0.05)
        k2 = pk(plate(r, 0.2, base * 1.4, 7, 0.02, 0.6)) * 0.25
        for y, o in ((k, 0.0), (k2, 0.07)):
            i = (N(at + o) + np.arange(len(y))) % len(x)
            x[i] += y
    return x


@voice(-19.0, q=2)
def treuil(r):
    """Hand winch: pawl on the teeth, a wheel that has not turned for a hundred years, then turns."""
    D = 4.6
    m = Mix(D + 0.4)
    t, gap = 0.05, 0.30
    while t < D - 0.3:
        k = pk(plate(r, 0.16, r.uniform(1500, 1900), 8, 0.02, 0.6)) + 0.6 * thump(240, 120, 0.16, 0.015, 0.03)
        m.add(k, t, r.uniform(0.6, 0.9))
        gap = max(0.095, gap * 0.93)
        t += gap * r.uniform(0.93, 1.07)
    n = N(3.4)
    f = curve([(0, 310), (0.6, 370), (1.3, 330), (2.2, 420), (3.4, 390)], n) * (1 + 0.05 * wander(r, n, 5))
    sq = bp(saw(f), 500, 3500) * np.clip(wander(r, n, 3) + 0.2, 0, 2)
    m.add(ring(sq, (640, 1240, 2100), (0.05, 0.04, 0.03), (0.02, 0.02, 0.01)) * hump(n, 0, 0.9, 3.4), 0.2, 2.2)
    m.add(noise(r, N(D), 60, 500, -4) * hump(N(D), 0, 2.2, D), 0, 0.18)
    return m.x


@voice(-15.0, q=3)
def coulee(r):
    """The furnace gives way: a blow, a breath, then iron that runs and spits."""
    D = 12.0
    n = N(D)
    m = Mix(D)
    m.add(thump(120, 42, 1.2, 0.06, 0.35, dirt=0.8), 0.02, 1.0)
    m.add(burst(r, 1.0, 0.25, 200, 5000, tilt=-3), 0.02, 0.5)
    fire = noise(r, n, 50, 1800, -4) * (1 + 0.35 * wander(r, n, 14)) * curve([(0, 0), (0.4, 1.0), (3, 0.8), (8, 0.55), (D, 0)], n)
    m.add(fire, 0, 0.42)
    air = noise(r, n, 900, 7000, -4) * curve([(0, 0), (0.15, 1.0), (1.4, 0.35), (7, 0.16), (D, 0)], n) * (1 + 0.3 * wander(r, n, 20))
    m.add(air, 0, 0.22)
    for _ in range(170):                                         # sparks
        at = 0.3 + 10.5 * r.random() ** 1.4
        m.add(burst(r, 0.05, r.uniform(0.002, 0.009), r.uniform(1800, 3500), 12000), at, r.uniform(0.04, 0.28) * (1 - at / D))
    for _ in range(26):                                          # heavy bubbles
        m.add(thump(r.uniform(90, 170), r.uniform(60, 90), 0.16, 0.02, 0.05), 0.8 + 9.0 * r.random(), r.uniform(0.08, 0.25))
    return m.x


@voice(-17.0, q=3)
def pierre(r):
    """A slab of white stone that sings, struck with a wooden mallet: A4, played back at other speeds."""
    f = 440.0
    x = modal(3.6, (f, f * 2.76, f * 5.40, f * 2.02, f * 8.93, f * 0.5), (1.0, 0.42, 0.16, 0.10, 0.07, 0.10), (0.95, 0.42, 0.16, 0.5, 0.06, 0.4))
    x += modal(3.6, (f * 1.0035, f * 2.77), (0.5, 0.2), (1.1, 0.4))
    k = thump(300, 180, 0.12, 0.01, 0.022, dirt=0.7)
    x[:len(k)] += 0.55 * k
    k = burst(r, 0.05, 0.004, 900, 6000)
    x[:len(k)] += 0.16 * k
    return space(x, "valley", 0.30, 2.2, 1)


@voice(-22.0, loop=True, q=2)
def rouelibre(r):
    """A bicycle that runs by itself: ratchet of the hub, tyres on planks."""
    n = N(2.0)
    x = 0.26 * noise(r, n, 90, 900, -3) * (1 + 0.25 * wander(r, n, 8))
    for i in range(36):
        k = pk(plate(r, 0.05, r.uniform(2900, 3100), 5, 0.006, 0.7)) * r.uniform(0.5, 0.8)
        x[(N(i / 18.0) + np.arange(len(k))) % n] += k * 0.5
    for i in range(14):                                          # the joints of the boards
        k = thump(170, 95, 0.09, 0.012, 0.022)
        x[(N(i / 7.0) + np.arange(len(k))) % n] += k * 0.55
    return x


@voice(-15.0, q=3)
def flamme(r):
    """The great lamp takes: gas, a soft blow, a low hum that settles in the lens."""
    D = 5.0
    n = N(D)
    m = Mix(D)
    m.add(noise(r, N(0.9), 1500, 9000, -3) * hump(N(0.9), 0, 0.6, 0.9), 0, 0.16)
    m.add(thump(95, 45, 0.9, 0.05, 0.28, dirt=0.6), 0.75, 0.9)
    m.add(noise(r, N(3.8), 60, 1600, -4) * curve([(0, 0), (0.08, 1), (0.9, 0.35), (3.8, 0)], N(3.8)) * (1 + 0.3 * wander(r, N(3.8), 12)), 0.75, 0.6)
    for f, g in ((262, 0.5), (393, 0.35), (524, 0.28), (786, 0.14)):          # the glass answers
        k = N(4.2)
        m.add(tone(f, k) * hump(k, 0, 1.6, 4.2) * (1 + 0.2 * wander(r, k, 3)), 0.8, 0.10 * g * 2)
    return space(m.x, "hollow", 0.30, 1.6, 1)


@voice(-15.0, q=3)
def pistolet(r):
    """The starter's pistol, a paper cap and its echo."""
    x = burst(r, 0.5, 0.045, 300, 12000) + 0.7 * thump(260, 90, 0.5, 0.012, 0.05, dirt=0.8)
    return space(x, "valley", 0.5, 1.6, 1)


@voice(-20.0, q=2)
def coupole(r):
    """The dome on its rollers: iron thunder far off, copper that creaks."""
    D = 8.0
    n = N(D)
    env = curve([(0, 0), (0.7, 1), (6.6, 0.9), (7.6, 0.25), (D, 0)], n)
    x = noise(r, n, 35, 420, -4) * (1 + 0.5 * np.clip(np.sin(tt(n) * 2 * np.pi * 5.1), 0, 1) + 0.3 * wander(r, n, 11)) * env
    m = Mix(D)
    m.add(x, 0, 0.6)
    for _ in range(9):
        k = N(r.uniform(0.5, 1.1))
        f = r.uniform(180, 420) * curve([(0, 1), (k / SR, r.uniform(0.9, 1.3))], k) * (1 + 0.03 * wander(r, k, 9))
        m.add(ring(bp(saw(f), 200, 2500), (410, 830, 1510), (0.05, 0.05, 0.03), (0.03, 0.03, 0.02)) * hump(k, 0, k / SR * 0.4, k / SR), r.uniform(0.4, 6.3), r.uniform(0.6, 1.3))
    m.add(thump(110, 55, 0.7, 0.03, 0.2, dirt=0.7), 7.2, 0.7)
    return space(m.x, "hollow", 0.35, 1.8, 1)


@voice(-17.0, q=2)
def gong(r):
    """One blow on the two brass domes of a level crossing."""
    f = 940.0
    x = modal(1.5, (f, f * 1.012, f * 2.31, f * 2.36, f * 3.9, f * 5.7, f * 0.5), (1.0, 0.8, 0.5, 0.4, 0.22, 0.10, 0.12), (0.42, 0.36, 0.20, 0.18, 0.09, 0.05, 0.3))
    k = burst(r, 0.03, 0.002, 1800, 9000)
    x[:len(k)] += 0.22 * k
    return x


@voice(-16.0, q=3)
def tour(r):
    """The bell of the last lap: a small bronze bell with a rope, struck hard."""
    f = 612.0
    x = modal(3.4, (f * 0.5, f, f * 1.19, f * 1.5, f * 2.0, f * 2.01, f * 2.67, f * 4.1, f * 5.4), (0.35, 0.9, 0.7, 0.28, 0.8, 0.5, 0.35, 0.2, 0.1), (1.3, 0.9, 0.75, 0.5, 0.6, 0.55, 0.3, 0.16, 0.08))
    k = burst(r, 0.04, 0.003, 1200, 9000)
    x[:len(k)] += 0.25 * k
    return space(x, "valley", 0.25, 1.8, 1)


@voice(-15.0, q=3)
def chant(r):
    """Somebody blows in a rib as long as a boat: a hollow note that slides, breath in it. Half as fast, it is she."""
    m = Mix(7.5)
    for at, d, line in ((0.0, 2.6, [(0, 150), (0.5, 196), (1.7, 220), (2.6, 185)]), (2.9, 3.6, [(0, 220), (0.6, 294), (1.5, 262), (2.6, 330), (3.6, 165)])):
        n = N(d)
        f = curve(line, n) * (1 + 0.006 * wander(r, n, 5))
        env = hump(n, 0, 0.35, d, 0.8) * (0.85 + 0.15 * wander(r, n, 4))
        x = tone(f) + 0.34 * tone(f * 2.0, 0.2) + 0.20 * tone(f * 3.0, 0.4) + 0.07 * tone(f * 4.02)
        x += 0.16 * noise(r, n, 250, 2600, -3) * (0.6 + 0.4 * wander(r, n, 12))
        x = ring(x, (165, 330, 498, 830), (0.10, 0.08, 0.06, 0.04), (0.04, 0.03, 0.03, 0.02)) * 0.7 + x * 0.6
        m.add(lp(x, 2600) * env * close(n, 0.1), at)
    return space(pk(m.x), "valley", 0.65, 3.2, 1)


@voice(-15.0, q=2)
def event(r):
    """She breathes out: a gust that starts all at once, then the drops."""
    D = 3.2
    n = N(D)
    env = curve([(0, 0), (0.05, 1.0), (0.45, 0.75), (1.1, 0.18), (1.9, 0.04), (D, 0)], n)
    x = morph(noise(r, n, 60, 7000, -3), lambda a, f: np.exp(-(np.log2(np.maximum(f, 20) / np.interp(a, [0, 0.1, 0.8, 2.0], [300, 1500, 700, 320])) / 1.3) ** 2)) * env
    rain = noise(r, n, 1800, 9000, -3) * curve([(0, 0), (0.7, 0.0), (1.2, 0.20), (D, 0)], n) * (0.5 + 0.5 * np.clip(wander(r, n, 25), 0, 1))
    return space(x + rain, "valley", 0.35, 2.0, 1)


@voice(-15.0, q=2)
def queue(r):
    """The tail goes under: water falls from it, then the slap."""
    D = 4.6
    n = N(D)
    m = Mix(D)
    m.add(noise(r, n, 700, 8000, -3) * curve([(0, 0), (0.5, 0.25), (1.6, 0.45), (2.2, 0.1), (D, 0)], n) * (0.7 + 0.3 * wander(r, n, 14)), 0, 0.5)
    m.add(thump(90, 42, 1.0, 0.03, 0.3, dirt=0.7), 1.9, 1.3)
    k = N(2.4)
    m.add(noise(r, k, 160, 6500, -4) * curve([(0, 0), (0.03, 1), (0.4, 0.5), (2.4, 0)], k), 1.92, 0.9)
    return space(m.x, "valley", 0.4, 2.2, 1)


@voice(-17.0, q=2)
def gaz(r):
    """The gas comes back: it coughs in the pipes, then flame after flame catches round the ring, higher and higher."""
    D = 10.5
    n = N(D)
    m = Mix(D)
    for t in (0.1, 0.55, 0.85):                       # knocks in the pipe
        m.add(plate(r, 0.5, r.uniform(190, 260), 6, 0.09, 0.5) + 0.6 * thump(120, 70, 0.5, 0.02, 0.1, dirt=0.4), t, 0.5)
    m.add(noise(r, n, 2500, 9000, -3) * curve([(0, 0), (0.3, 0.6), (1.4, 0.35), (2.5, 0.12), (D, 0.0)], n), 0, 0.28)
    for i in range(40):
        t = 1.35 + 7.0 * (i / 39.0) ** 0.86
        k = N(0.45)
        f = 190 + 5.5 * i
        pop = lp(noise(r, k, 90, 2400, -4), 900 + 30 * i) * curve([(0, 0), (0.012, 1), (0.10, 0.35), (0.45, 0)], k) + 0.35 * tone(f * curve([(0, 1.25), (0.08, 1.0)], k)) * curve([(0, 0), (0.01, 1), (0.16, 0.0)], k)
        m.add(pop, t + r.uniform(-0.02, 0.02), 0.55 * r.uniform(0.7, 1.1))
    m.add(noise(r, n, 70, 700, -5) * curve([(0, 0), (1.4, 0.0), (8.0, 0.55), (9.4, 0.4), (D, 0)], n) * (0.85 + 0.15 * wander(r, n, 10)), 0, 0.5)
    return space(m.x, "hollow", 0.35, 2.2, 1)


@voice(-16.0, q=2)
def vent(r):
    """Three whistled notes, as sailors do; a silence; then the wind gets up over the whole moor."""
    D = 14.0
    n = N(D)
    m = Mix(D)
    for at, d, a, b in ((0.0, 0.34, 1175, 1318), (0.42, 0.30, 1318, 1318), (0.80, 0.95, 1568, 1175)):
        k = N(d)
        f = curve([(0, a), (d * 0.35, a), (d * 0.65, b), (d, b)], k) * (1 + 0.006 * np.sin(tt(k) * 2 * np.pi * 5.5))
        m.add((tone(f) + 0.05 * tone(f * 2) + 0.10 * noise(r, k, 900, 5000, -3)) * hump(k, 0, 0.05, d, 0.12), at, 0.42)
    gust = curve([(0, 0), (2.4, 0.0), (5.2, 1.0), (7.0, 0.8), (8.6, 1.0), (11.0, 0.35), (D, 0)], n) * (0.8 + 0.2 * wander(r, n, 3))
    m.add(morph(noise(r, n, 60, 7000, -4), lambda a, f: np.exp(-(np.log2(np.maximum(f, 20) / np.interp(a, [2.4, 5.2, 8.6, 13.0], [160, 620, 760, 200])) / 1.1) ** 2)) * gust, 0, 1.0)
    m.add(noise(r, n, 2600, 9500, -3) * gust ** 2 * (0.6 + 0.4 * wander(r, n, 9)), 0, 0.16)
    howl = 330 * curve([(0, 0.8), (5.2, 1.0), (6.6, 0.9), (8.6, 1.08), (D, 0.75)], n) * (1 + 0.01 * wander(r, n, 2))
    m.add(tone(howl) * gust ** 3, 0, 0.10)
    return m.x


@voice(-19.0, q=2)
def banc(r):
    """A shoal in shallow water: tails, small leaps, drops."""
    D = 6.5
    m = Mix(D)
    for i in range(26):
        t = 0.2 + 5.2 * r.random() ** 0.8
        k = N(r.uniform(0.18, 0.5))
        s = k / SR
        x = noise(r, k, 500, 6500, -3) * curve([(0, 0), (0.01, 1), (s * 0.4, 0.3), (s, 0)], k)
        f = r.uniform(500, 1100)
        x += 0.5 * tone(f * curve([(0, 0.7), (0.05, 1.5)], k)) * curve([(0, 0), (0.008, 1), (0.07, 0)], k)
        m.add(x, t, r.uniform(0.25, 1.0))
    return space(m.x, "hollow", 0.30, 1.4, 1)


@voice(-16.0, q=2)
def leviers(r):
    """Three great levers thrown over, the wires that run under the yard, the arms that fall into place far off."""
    D = 5.2
    m = Mix(D)
    for t in (0.05, 0.75, 1.5):
        m.add(plate(r, 0.7, r.uniform(300, 380), 9, 0.10, 0.6) + 1.1 * thump(140, 70, 0.7, 0.03, 0.12, dirt=0.6), t, 0.9)
        m.add(burst(r, 0.12, 0.02, 700, 6000), t + 0.20, 0.35)
        k = N(1.1)
        m.add(bp(noise(r, k, 900, 7000, -3), 1200, 5200) * hump(k, 0, 0.3, 1.1, 0.2) * (0.5 + 0.5 * np.clip(np.sin(tt(k) * 2 * np.pi * 23), 0, 1)), t + 0.2, 0.13)
    for t in (1.7, 2.5, 3.3):
        m.add(lp(plate(r, 0.6, r.uniform(230, 270), 7, 0.12, 0.4), 1600), t, 0.38)
    return space(m.x, "valley", 0.45, 2.2, 1)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for name in sys.argv[1:] or ALL:
        fn, loud, loop, q = ALL[name]
        x = finish(fn(seed("works." + name)), loud, loop=loop)
        path = os.path.join(OUT, name + ".ogg")
        encode(x, path, q)
        total += os.path.getsize(path)
        print("%-10s %5.1f s  %4d Ko  crête %.2f" % (name, len(x) / SR, os.path.getsize(path) // 1024, np.abs(x).max()))
    print("%d Ko" % (total // 1024))
