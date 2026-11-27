#!/usr/bin/env python3
"""Generate every LAST STOP audio asset (agent C). Plain CPython, no numpy.

    python3 games/nightshift/make_audio.py            # everything (voice is cached)
    python3 games/nightshift/make_audio.py voice      # only voice lines + index
    python3 games/nightshift/make_audio.py sfx amb music voice --force

Outputs (committed):
  assets/audio/sfx_<name>.wav     one-shots, mono 22.05 kHz 16-bit
  assets/audio/amb_<name>.wav     ambience loops (period AMB_SECONDS + crossfade tail)
  assets/audio/music_<name>.mp3   music loops (period MUSIC_SECONDS + crossfade tail)
  assets/audio/line_<id>.mp3      one per script_lines.LINES entry (MP3: 214 WAV lines were 12 MB)
  assets/audio/voice_manifest.json  cache: which text/voice made each line file
  audio_index.py                  UPPER_CASE constants for the game
  audio.py                        the generated `sounds=[...]` lists are rewritten in place

Loops: every loop file is one period L followed by TAIL seconds that repeat the
start of the period, with a linear fade-in over the first TAIL seconds and a
fade-out over the last TAIL seconds. Starting a second copy exactly L seconds
after the first gives a seamless crossfade (audio.py alternates two sound
entries that share the file). Everything inside a loop is periodic in L
(frequencies quantised to multiples of 1/L, noise tiled, events wrapped).

Voice: one `say` voice + ffmpeg chain per speaker (VOICES below). Re-run after
the STORY agent adds lines; unchanged lines are skipped (voice_manifest.json),
removed lines' files are deleted. Ray's act-3 lines (RAY_NIGHT id prefixes)
get a little room reverb.
"""

import hashlib
import importlib.util
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import wave
from array import array
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "assets" / "audio"
SR = 22050
TAU = 2 * math.pi
TAIL = 0.3                    # loop crossfade tail (seconds)
VOICE_KBPS = 40              # voice lines are MP3 (22.05 kHz mono); WAV would not fit the budget
VOICE_VERSION = 4             # bump to force all voice lines to regenerate
RAY_NIGHT = ("ray_stalk", "ray_hunt", "ray_search", "ray_door", "ray_breaker", "ray_photo", "ray_caught")
MP3_KBPS = 56


# ===========================================================================
# DSP toolkit (lists of floats at SR)
# ===========================================================================

def N(t):
    return int(round(t * SR))


def silence(t):
    return [0.0] * N(t)


def add(dst, src, at=0.0, gain=1.0):
    o = N(at)
    if o >= len(dst):
        return dst
    end = min(len(src), len(dst) - o)
    if o < 0:
        start = -o
    else:
        start = 0
    for i in range(start, end):
        dst[o + i] += src[i] * gain
    return dst


def mix(*parts):
    """mix((sig, at, gain), ...) into a new buffer long enough for all."""
    n = max(N(at) + len(s) for s, at, g in parts)
    out = [0.0] * n
    for s, at, g in parts:
        add(out, s, at, g)
    return out


def scale(sig, g):
    return [s * g for s in sig]


def mul(a, b):
    return [x * y for x, y in zip(a, b)]


def pad_to(sig, t):
    n = N(t)
    if len(sig) < n:
        sig = sig + [0.0] * (n - len(sig))
    return sig


def _blep(p, dt):
    if p < dt:
        p /= dt
        return p + p - p * p - 1.0
    if p > 1.0 - dt:
        p = (p - 1.0) / dt
        return p * p + p + p + 1.0
    return 0.0


def osc(freq, t, shape="sine", f_end=None, phase=0.0, vib=0.0, vib_rate=5.0,
        curve="exp", jitter=0.0, seed=0, n=None):
    """Oscillator; optional glide to f_end, vibrato (fraction), pitch jitter."""
    if n is None:
        n = N(t)
    out = [0.0] * n
    ph = phase % 1.0
    f = float(freq)
    k = 1.0
    lin = 0.0
    if f_end is not None and n > 1:
        if curve == "exp":
            k = (f_end / freq) ** (1.0 / n)
        else:
            lin = (f_end - freq) / n
    rnd = random.Random(seed)
    jit = 1.0
    vph = 0.0
    sin = math.sin
    for i in range(n):
        ff = f
        if vib:
            vph += vib_rate / SR
            ff *= 1.0 + vib * sin(TAU * vph)
        if jitter and i % 64 == 0:
            jit = 1.0 + rnd.uniform(-jitter, jitter)
        dt = ff * jit / SR
        ph += dt
        if ph >= 1.0:
            ph -= math.floor(ph)
        if shape == "sine":
            out[i] = sin(TAU * ph)
        elif shape == "saw":
            out[i] = 2.0 * ph - 1.0 - _blep(ph, dt)
        elif shape == "square":
            p2 = ph + 0.5
            if p2 >= 1.0:
                p2 -= 1.0
            out[i] = (1.0 if ph < 0.5 else -1.0) + _blep(ph, dt) - _blep(p2, dt)
        elif shape == "tri":
            out[i] = 1.0 - 4.0 * abs(ph - 0.5)
        if curve == "exp":
            f *= k
        else:
            f += lin
    return out


def env_ad(t, attack=0.005, tau=0.1, n=None):
    """Linear attack then exponential decay (time constant tau)."""
    if n is None:
        n = N(t)
    a = max(1, N(attack))
    out = [0.0] * n
    d = math.exp(-1.0 / (tau * SR))
    v = 1.0
    for i in range(n):
        if i < a:
            out[i] = i / a
        else:
            out[i] = v
            v *= d
    return out


def env_adsr(t, a, d, s, r, n=None):
    """Hold the sustain until t - r, then release linearly to 0 at t."""
    if n is None:
        n = N(t)
    na, nd, nr = max(1, N(a)), max(1, N(d)), max(1, N(r))
    rel_start = max(0, n - nr)
    out = [0.0] * n
    for i in range(n):
        if i < na:
            v = i / na
        elif i < na + nd:
            v = 1.0 - (1.0 - s) * (i - na) / nd
        else:
            v = s
        if i >= rel_start:
            v *= max(0.0, 1.0 - (i - rel_start) / nr)
        out[i] = v
    return out


def env_lin(t, points, n=None):
    """Piecewise-linear envelope through (time, value) points."""
    if n is None:
        n = N(t)
    out = [0.0] * n
    pts = sorted(points)
    j = 0
    for i in range(n):
        tt = i / SR
        while j < len(pts) - 2 and tt > pts[j + 1][0]:
            j += 1
        t0, v0 = pts[j]
        t1, v1 = pts[min(j + 1, len(pts) - 1)]
        if tt <= t0:
            out[i] = v0
        elif tt >= t1:
            out[i] = v1
        else:
            out[i] = v0 + (v1 - v0) * (tt - t0) / (t1 - t0)
    return out


def white(t, seed=0, n=None):
    if n is None:
        n = N(t)
    rnd = random.Random(seed)
    u = rnd.random
    return [u() * 2.0 - 1.0 for _ in range(n)]


def brown(sig, leak=0.995):
    out = [0.0] * len(sig)
    v = 0.0
    for i, x in enumerate(sig):
        v = v * leak + x * 0.1
        out[i] = v
    return out


def pink(sig):
    b0 = b1 = b2 = 0.0
    out = [0.0] * len(sig)
    for i, w in enumerate(sig):
        b0 = 0.99765 * b0 + w * 0.0990460
        b1 = 0.96300 * b1 + w * 0.2965164
        b2 = 0.57000 * b2 + w * 1.0526913
        out[i] = (b0 + b1 + b2 + w * 0.1848) * 0.25
    return out


def svf(sig, fc, q=0.707, mode="lp", every=32):
    """Zavalishin TPT state-variable filter. fc: Hz or callable(frac 0..1)."""
    n = len(sig)
    out = [0.0] * n
    ic1 = ic2 = 0.0
    k = 1.0 / q
    dyn = callable(fc)
    a1 = a2 = a3 = 0.0

    def coef(f):
        f = min(max(f, 10.0), SR * 0.45)
        g = math.tan(math.pi * f / SR)
        b1 = 1.0 / (1.0 + g * (g + k))
        b2 = g * b1
        return b1, b2, g * b2

    if not dyn:
        a1, a2, a3 = coef(fc)
    lp, bp, hp = mode == "lp", mode == "bp", mode == "hp"
    for i in range(n):
        if dyn and i % every == 0:
            a1, a2, a3 = coef(fc(i / n))
        x = sig[i]
        v3 = x - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if lp:
            out[i] = v2
        elif bp:
            out[i] = v1 * k          # unity gain at the centre
        elif hp:
            out[i] = x - k * v1 - v2
        else:                        # notch
            out[i] = x - k * v1
    return out


def lp(sig, fc, q=0.707):
    return svf(sig, fc, q, "lp")


def hp(sig, fc, q=0.707):
    return svf(sig, fc, q, "hp")


def bp(sig, fc, q=1.0):
    return svf(sig, fc, q, "bp")


def softclip(sig, drive=1.0):
    t = math.tanh
    g = 1.0 / t(drive)
    return [t(s * drive) * g for s in sig]


def reverb(sig, wet=0.3, room=0.82, damp=0.35, tail=1.5, predelay=0.012):
    """Small Freeverb-style reverb (mono): 6 damped combs + 4 allpasses."""
    src = list(sig) + [0.0] * N(tail)
    n = len(src)
    pd = N(predelay)
    combs = [557, 593, 641, 677, 709, 743]
    alls = [277, 221, 171, 113]
    wetbuf = [0.0] * n
    for cl in combs:
        buf = [0.0] * cl
        idx = 0
        store = 0.0
        for i in range(n):
            x = src[i - pd] if i >= pd else 0.0
            y = buf[idx]
            store = y * (1.0 - damp) + store * damp
            buf[idx] = x * 0.015 + store * room
            idx += 1
            if idx == cl:
                idx = 0
            wetbuf[i] += y
    for al in alls:
        buf = [0.0] * al
        idx = 0
        for i in range(n):
            x = wetbuf[i]
            b = buf[idx]
            y = -x + b
            buf[idx] = x + b * 0.5
            idx += 1
            if idx == al:
                idx = 0
            wetbuf[i] = y
    dry = 1.0 - wet * 0.5
    return [src[i] * dry + wetbuf[i] * wet * 3.0 for i in range(n)]


def peak(sig):
    if not sig:
        return 0.0
    return max(max(sig), -min(sig))


def rms(sig):
    if not sig:
        return 0.0
    return math.sqrt(sum(s * s for s in sig) / len(sig))


def normalize(sig, target=0.8):
    p = peak(sig)
    if p < 1e-9:
        return sig
    g = target / p
    return [s * g for s in sig]


def fade(sig, fin=0.003, fout=0.01):
    n = len(sig)
    a = min(n, max(1, N(fin)))
    b = min(n, max(1, N(fout)))
    for i in range(a):
        sig[i] *= i / a
    for i in range(b):
        sig[n - 1 - i] *= i / b
    return sig


def trim_tail(sig, thresh=0.0015, keep=0.03):
    """Drop trailing near-silence (keeps `keep` seconds after the last loud sample)."""
    last = 0
    for i in range(len(sig) - 1, -1, -1):
        if abs(sig[i]) > thresh:
            last = i
            break
    return sig[:min(len(sig), last + N(keep))]


def write_wav(path, sig, sr=SR):
    a = array("h", (int(max(-1.0, min(1.0, s)) * 32767.0) for s in sig))
    if sys.byteorder == "big":
        a.byteswap()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(a.tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    a = array("h")
    a.frombytes(raw)
    if sys.byteorder == "big":
        a.byteswap()
    if ch > 1:
        a = a[::ch]
    return [s / 32768.0 for s in a], sr


def mtof(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


# ---------------------------------------------------------------------------
# Building blocks for SFX
# ---------------------------------------------------------------------------

def thump(f0=120, f1=50, t=0.35, tau=0.06, noise_fc=700, noise=0.35, seed=1):
    body = mul(osc(f0, t, f_end=f1), env_ad(t, 0.002, tau))
    nz = mul(lp(white(t, seed), noise_fc), env_ad(t, 0.001, tau * 0.5))
    return [b + z * noise for b, z in zip(body, nz)]


def click(fc=2500, q=1.5, t=0.04, tau=0.007, seed=2):
    return mul(bp(white(t, seed), fc, q), env_ad(t, 0.0005, tau))


def modal(f, t, partials, attack=0.001, seed=0):
    """Sum of decaying sines: partials = [(ratio, amp, tau), ...]."""
    out = [0.0] * N(t)
    rnd = random.Random(seed)
    for ratio, amp, tau in partials:
        s = mul(osc(f * ratio, t, phase=rnd.random()), env_ad(t, attack, tau))
        add(out, s, 0, amp)
    return out


BELL = [(1.0, 1.0, 0.9), (2.0, 0.5, 0.6), (2.76, 0.45, 0.45), (4.07, 0.25, 0.3),
        (5.4, 0.18, 0.2), (8.93, 0.08, 0.1)]
METAL = [(1.0, 1.0, 0.5), (2.32, 0.7, 0.35), (3.87, 0.5, 0.25), (5.13, 0.4, 0.18),
         (7.21, 0.25, 0.1)]


def noise_burst(t, fc, q, tau, attack=0.002, seed=0, mode="bp"):
    return mul(svf(white(t, seed), fc, q, mode), env_ad(t, attack, tau))


def scatter(t, count, fn, seed=0, spread=None):
    """Place `count` events from fn(rnd) -> (sig, gain) at random times."""
    rnd = random.Random(seed)
    out = silence(t)
    for _ in range(count):
        at = rnd.uniform(0, t) if spread is None else spread(rnd)
        s, g = fn(rnd)
        add(out, s, at, g)
    return out


# ===========================================================================
# SFX
# ===========================================================================

def step_tile(v):
    rnd = random.Random(10 + v)
    k = 1.0 + (v - 1) * 0.06
    heel = mix((thump(150 * k, 70 * k, 0.12, 0.025, 1200, 0.5, seed=v), 0, 0.7),
               (click(2600 * k, 1.8, 0.05, 0.006, seed=20 + v), 0, 0.9))
    toe = mix((click(3200 * k, 2.0, 0.04, 0.004, seed=30 + v), 0, 0.5),
              (thump(200 * k, 120 * k, 0.06, 0.015, 1500, 0.3, seed=40 + v), 0, 0.3))
    return pad_to(mix((heel, 0, 1.0), (toe, 0.055 + rnd.uniform(0, 0.02), 1.0)), 0.25)


def step_concrete():
    grit = noise_burst(0.12, 1400, 0.9, 0.03, seed=51)
    scrape = mul(hp(white(0.15, 52), 2500), env_lin(0.15, [(0, 0), (0.03, 0.3), (0.15, 0)]))
    return pad_to(mix((thump(110, 60, 0.15, 0.03, 900, 0.6, 50), 0, 0.8), (grit, 0, 0.7),
                      (scrape, 0.04, 0.4)), 0.3)


def step_carpet():
    soft = lp(white(0.2, 61), 450)
    soft = mul(soft, env_ad(0.2, 0.01, 0.04))
    return pad_to(mix((thump(90, 55, 0.15, 0.035, 300, 0.4, 60), 0, 0.9), (soft, 0, 1.6),
                      (mul(lp(white(0.12, 62), 600), env_ad(0.12, 0.01, 0.03)), 0.06, 0.8)), 0.28)


def step_wet():
    base = step_tile(2)
    squelch = mul(svf(white(0.25, 71), lambda f: 500 + 1400 * f, 4.0, "bp"),
                  env_lin(0.25, [(0, 0), (0.02, 1), (0.12, 0.6), (0.25, 0)]))
    splash = mul(hp(white(0.15, 72), 3000), env_ad(0.15, 0.002, 0.03))
    return pad_to(mix((base, 0, 0.8), (squelch, 0.01, 0.6), (splash, 0.0, 0.35)), 0.35)


def door_chime():
    return pad_to(mix((modal(659.25, 1.8, BELL, seed=1), 0, 0.8),
                      (modal(523.25, 2.0, BELL, seed=2), 0.42, 0.8)), 2.45)


def door_open():
    latch = mix((click(3000, 3, 0.05, 0.005, 81), 0, 1), (modal(1900, 0.1, METAL[:3], seed=3), 0, 0.15))
    whoosh = mul(lp(white(0.8, 82), 700), env_lin(0.8, [(0, 0), (0.25, 0.7), (0.8, 0)]))
    squeak = mul(osc(900, 0.35, "saw", f_end=1150, vib=0.02, vib_rate=30), env_lin(0.35, [(0, 0), (0.1, 0.12), (0.35, 0)]))
    return mix((latch, 0, 0.7), (whoosh, 0.05, 0.7), (bp(squeak, 1200, 3), 0.12, 0.6))


def door_close():
    whoosh = mul(lp(white(0.4, 91), 600), env_lin(0.4, [(0, 0), (0.3, 0.6), (0.4, 0)]))
    thud = thump(85, 50, 0.4, 0.07, 500, 0.5, 92)
    latch = mix((click(2800, 3, 0.05, 0.004, 93), 0, 1), (click(4200, 4, 0.04, 0.003, 94), 0.03, 0.6))
    rattle = modal(1300, 0.3, METAL[:3], seed=4)
    return pad_to(mix((whoosh, 0, 0.6), (thud, 0.38, 1.0), (latch, 0.39, 0.8), (rattle, 0.39, 0.08)), 0.95)


def door_locked():
    out = silence(0.75)
    times = [0.0, 0.09, 0.2, 0.27, 0.4, 0.5]
    for j, at in enumerate(times):
        rnd = random.Random(100 + j)
        c = mix((click(rnd.uniform(1800, 2600), 2, 0.06, 0.006, 110 + j), 0, 1.0),
                (modal(rnd.uniform(700, 900), 0.2, METAL[:3], seed=j), 0, 0.25),
                (thump(140, 90, 0.08, 0.015, 900, 0.3, 120 + j), 0, 0.5))
        add(out, c, at, 0.6 + 0.4 * (j % 2))
    return out


def register_beep():
    t = 0.14
    s = [a + 0.15 * b for a, b in zip(osc(1760, t), osc(5280, t))]
    return fade(mul(s, env_lin(t, [(0, 0), (0.004, 1), (0.12, 1), (0.14, 0)])), 0.002, 0.01)


def register_drawer():
    clunk = mix((thump(160, 80, 0.15, 0.03, 1500, 0.5, 131), 0, 1), (click(2000, 2, 0.04, 0.006, 132), 0, 0.8))
    slide = mul(svf(white(0.35, 133), lambda f: 900 - 400 * f, 1.5, "bp"),
                env_lin(0.35, [(0, 0), (0.05, 0.6), (0.3, 0.5), (0.35, 0)]))
    ding = modal(2093, 0.9, BELL[:4], seed=5)
    stop = thump(120, 70, 0.3, 0.05, 1000, 0.6, 134)
    rattle = scatter(0.25, 8, lambda r: (modal(r.uniform(2500, 4000), 0.06, [(1, 1, 0.02)], seed=r.randint(0, 99)), r.uniform(0.1, 0.3)), 135)
    return mix((clunk, 0, 0.8), (ding, 0.02, 0.35), (slide, 0.05, 0.7), (stop, 0.4, 0.9), (rattle, 0.4, 0.6))


def scanner_beep():
    t = 0.1
    return fade(mul(osc(2400, t), env_lin(t, [(0, 0), (0.003, 1), (0.085, 1), (0.1, 0)])), 0.002, 0.008)


def coffee_brew():
    L = 4.0
    lp_ = Loop(L, tail=0.0)
    hiss = lp_.noise(141)
    hiss = lp(hp(hiss, 1500), 6000)
    rumble = lp(lp_.noise(142), 180)
    rnd = random.Random(143)
    for _ in range(70):
        f0 = rnd.uniform(250, 600)
        t = rnd.uniform(0.02, 0.06)
        b = mul(osc(f0, t, f_end=f0 * rnd.uniform(1.5, 2.4)), env_ad(t, 0.003, t * 0.4))
        lp_.place(b, rnd.uniform(0, L), rnd.uniform(0.2, 0.7))
    gurg = lp_.buf
    for _ in range(9):          # big glugs
        at = rnd.uniform(0, L)
        g = mul(svf(white(0.3, rnd.randint(0, 999)), lambda f: 300 + 500 * f, 6, "bp"), env_lin(0.3, [(0, 0), (0.05, 1), (0.3, 0)]))
        lp_.place(g, at, 0.8)
    out = [gurg[i] + hiss[i] * 0.06 + rumble[i] * 0.5 for i in range(lp_.n)]
    lp_.buf = out
    seg = lp_.cycle()
    return fade(seg, 0.03, 0.03)


def pour():
    t = 1.6
    stream = svf(white(t, 151), lambda f: 500 + 900 * f, 5.0, "bp")
    wob = osc(9, t)
    stream = [s * (0.8 + 0.2 * w) for s, w in zip(stream, wob)]
    base = mul(lp(white(t, 152), 1500), env_lin(t, [(0, 0), (0.08, 0.3), (1.4, 0.3), (1.6, 0)]))
    env = env_lin(t, [(0, 0), (0.06, 1), (1.4, 0.9), (1.6, 0)])
    return mix((mul(stream, env), 0, 0.8), (base, 0, 0.5))


def sip():
    t = 0.45
    slurp = mul(svf(white(t, 161), lambda f: 1800 + 1200 * f, 2.0, "bp"),
                env_lin(t, [(0, 0), (0.05, 0.6), (0.2, 1), (0.3, 0.3), (0.45, 0)]))
    gulp = mul(osc(220, 0.12, f_end=110), env_ad(0.12, 0.01, 0.04))
    return mix((slurp, 0, 0.6), (lp(gulp, 600), 0.42, 0.8))


def mop_squish():
    t = 0.45
    sq = mul(svf(white(t, 171), lambda f: 400 + 900 * f, 3.0, "bp"),
             [e * (0.7 + 0.3 * w) for e, w in zip(env_lin(t, [(0, 0), (0.05, 1), (0.3, 0.6), (0.45, 0)]), osc(23, t))])
    drip = scatter(t, 6, lambda r: (mul(osc(r.uniform(900, 1600), 0.03, f_end=2200), env_ad(0.03, 0.002, 0.008)), r.uniform(0.1, 0.25)), 172)
    return mix((sq, 0, 0.9), (drip, 0.1, 0.6))


def mop_slosh():
    t = 0.9
    swish = mul(svf(white(t, 181), lambda f: 700 + 600 * math.sin(math.pi * f), 1.2, "bp"),
                env_lin(t, [(0, 0), (0.3, 1), (0.7, 0.5), (0.9, 0)]))
    splash = scatter(t, 25, lambda r: (mul(osc(r.uniform(600, 1400), 0.05, f_end=r.uniform(1500, 2500)), env_ad(0.05, 0.002, 0.012)), r.uniform(0.05, 0.25)), 182)
    return mix((swish, 0, 0.8), (splash, 0.1, 0.6))


def bucket_fill():
    t = 2.6
    stream = svf(white(t, 191), lambda f: 300 + 450 * f, 6.0, "bp")
    roar = lp(white(t, 192), 900)
    env = env_lin(t, [(0, 0), (0.1, 1), (2.3, 1), (2.6, 0)])
    bub = scatter(t, 90, lambda r: (mul(osc(r.uniform(300, 700), 0.04, f_end=r.uniform(800, 1200)), env_ad(0.04, 0.003, 0.012)), r.uniform(0.05, 0.2)), 193)
    return mul(mix((stream, 0, 0.6), (roar, 0, 0.35), (bub, 0, 0.5)), pad_to(env, t + 0.1))


def tap_water():
    t = 1.6
    stream = bp(white(t, 201), 2200, 0.8)
    hiss = hp(white(t, 202), 4000)
    bub = scatter(t, 60, lambda r: (mul(osc(r.uniform(700, 1500), 0.03, f_end=r.uniform(1500, 2600)), env_ad(0.03, 0.002, 0.01)), r.uniform(0.05, 0.2)), 203)
    env = env_lin(t, [(0, 0), (0.05, 1), (1.45, 1), (1.6, 0)])
    squeak = mul(osc(1300, 0.12, f_end=1500), env_lin(0.12, [(0, 0), (0.03, 0.15), (0.12, 0)]))
    return mix((mul(mix((stream, 0, 0.5), (hiss, 0, 0.2), (bub, 0, 0.5)), pad_to(env, t + 0.1)), 0.05, 1.0), (squeak, 0, 0.5))


def box_pickup():
    t = 0.4
    rub = mul(bp(white(t, 211), 800, 1.2), env_lin(t, [(0, 0), (0.05, 1), (0.25, 0.4), (0.4, 0)]))
    return mix((rub, 0, 0.6), (thump(130, 80, 0.2, 0.03, 600, 0.5, 212), 0, 0.6))


def box_drop():
    thud = thump(110, 55, 0.6, 0.08, 500, 0.8, 221)
    card = mul(bp(white(0.3, 222), 650, 1.5), env_ad(0.3, 0.002, 0.05))
    rattle = scatter(0.3, 14, lambda r: (click(r.uniform(1500, 3500), 3, 0.03, 0.004, r.randint(0, 999)), r.uniform(0.1, 0.4)), 223)
    return mix((thud, 0, 1.0), (card, 0, 0.6), (rattle, 0.02, 0.5))


def shelf_place():
    knock = mix((click(1800, 2, 0.04, 0.005, 231), 0, 0.8), (modal(1150, 0.25, METAL[:2], seed=6), 0, 0.15),
                (thump(260, 180, 0.08, 0.015, 1200, 0.4, 232), 0, 0.6))
    return pad_to(knock, 0.3)


def bag_rustle():
    t = 0.9
    env = env_lin(t, [(0, 0), (0.1, 1), (0.6, 0.8), (0.9, 0)])
    crinkle = scatter(t, 220, lambda r: (noise_burst(0.012, r.uniform(3000, 8000), 1.5, 0.003, 0.0005, r.randint(0, 9999)), r.uniform(0.05, 0.5)), 241)
    swish = hp(white(t, 242), 2500)
    return mul(mix((crinkle, 0, 1.0), (swish, 0, 0.08)), env)


def dumpster_lid():
    creak = mul(bp(osc(45, 0.4, "saw", f_end=70, jitter=0.2, seed=1), 700, 4), env_lin(0.4, [(0, 0), (0.1, 0.5), (0.4, 0.2)]))
    slam = mix((modal(118, 1.6, METAL, seed=7), 0, 0.7), (thump(90, 40, 0.6, 0.1, 1500, 0.8, 251), 0, 1.0),
               (mul(hp(white(0.5, 252), 1500), env_ad(0.5, 0.001, 0.06)), 0, 0.5),
               (modal(341, 1.0, METAL, seed=8), 0, 0.3))
    return mix((creak, 0, 0.5), (slam, 0.38, 1.0))


def punch_hit():
    body = thump(95, 45, 0.3, 0.05, 2000, 0.9, 261)
    smack = noise_burst(0.08, 1500, 0.8, 0.012, 0.0005, 262)
    return softclip(mix((body, 0, 1.0), (smack, 0, 0.8)), 1.5)


def vocal(f0, f1, t, formants, breath=0.15, seed=0, jitter=0.03):
    src = osc(f0, t, "saw", f_end=f1, jitter=jitter, seed=seed)
    voiced = [0.0] * len(src)
    for fc, q, g in formants:
        add(voiced, bp(src, fc, q), 0, g)
    noise = bp(white(t, seed + 1), 1500, 0.8)
    return [v + n * breath for v, n in zip(voiced, noise)]


def hurt_grunt():
    t = 0.42
    v = vocal(150, 92, t, [(650, 6, 1.0), (1050, 7, 0.6), (2450, 8, 0.25)], 0.25, 271)
    env = env_lin(t, [(0, 0), (0.02, 1), (0.12, 0.8), (0.42, 0)])
    return softclip(mul(v, env), 1.3)


def body_fall():
    a = thump(90, 40, 0.5, 0.07, 400, 0.8, 281)
    b = thump(70, 40, 0.5, 0.09, 350, 0.9, 282)
    cloth = mul(bp(white(0.4, 283), 1200, 0.8), env_lin(0.4, [(0, 0), (0.05, 0.5), (0.4, 0)]))
    keys = scatter(0.2, 6, lambda r: (modal(r.uniform(3000, 4500), 0.08, [(1, 1, 0.03)], seed=r.randint(0, 99)), r.uniform(0.05, 0.15)), 284)
    return mix((cloth, 0, 0.6), (a, 0.05, 0.7), (b, 0.2, 1.0), (keys, 0.22, 0.6))


def phone_ring():
    out = silence(2.4)
    bell_a = modal(1180, 0.25, [(1, 1, 0.12), (2.2, 0.4, 0.06), (3.9, 0.2, 0.04)], seed=9)
    bell_b = modal(1410, 0.25, [(1, 1, 0.12), (2.3, 0.4, 0.06), (4.1, 0.2, 0.04)], seed=10)
    t = 0.0
    j = 0
    while t < 1.9:
        add(out, bell_a if j % 2 == 0 else bell_b, t, 0.6)
        t += 0.05
        j += 1
    return out


def phone_pickup():
    return pad_to(mix((thump(200, 120, 0.12, 0.02, 2000, 0.6, 291), 0, 0.8), (click(2500, 2, 0.04, 0.005, 292), 0, 0.8),
                      (click(1500, 2, 0.05, 0.008, 293), 0.08, 0.6),
                      (modal(1180, 0.2, [(1, 1, 0.05)], seed=11), 0, 0.1)), 0.35)


def breaker_clunk():
    return mix((click(3500, 2, 0.04, 0.003, 301), 0, 1.0), (thump(100, 55, 0.4, 0.06, 1200, 0.6, 302), 0.005, 1.0),
               (modal(620, 0.4, METAL, seed=12), 0.005, 0.15))


def power_down():
    t = 2.0
    pop = mix((click(1500, 0.8, 0.05, 0.01, 311), 0, 1), (thump(80, 40, 0.3, 0.05, 1000, 0.6, 312), 0, 0.8))
    hum = [0.0] * N(t)
    for h, a in ((1, 1.0), (2, 0.5), (3, 0.35), (5, 0.15)):
        add(hum, osc(120 * h, t, f_end=25 * h), 0, a)
    hum = mul(hum, env_lin(t, [(0, 1), (1.4, 0.3), (2.0, 0)]))
    return mix((pop, 0, 0.9), (hum, 0, 0.35))


def power_up():
    t = 2.0
    thunk = breaker_clunk()
    hum = [0.0] * N(t)
    for h, a in ((1, 1.0), (2, 0.5), (3, 0.35), (5, 0.15)):
        add(hum, osc(30 * h, t, f_end=120 * h), 0, a)
    hum = mul(hum, env_lin(t, [(0, 0), (0.5, 0.4), (2.0, 0.8)]))
    ticks = silence(t)
    for j, at in enumerate((0.35, 0.6, 0.72, 1.1, 1.25, 1.6)):
        add(ticks, click(5000, 2, 0.02, 0.002, 320 + j), at, 0.4)
    return fade(mix((thunk, 0, 0.8), (hum, 0.05, 0.3), (ticks, 0, 1.0)), 0.002, 0.15)


def light_buzz_flicker():
    t = 1.6
    raw = softclip(osc(120, t), 4.0)
    buzz = mix((bp(raw, 900, 0.6), 0, 0.7), (bp(raw, 2800, 1.0), 0, 0.3), (osc(120, t), 0, 0.2))
    segs = [(0.0, 0.12, 0.8), (0.2, 0.26, 0.5), (0.33, 0.62, 1.0), (0.7, 0.74, 0.6), (0.85, 1.6, 0.9)]
    gate = silence(t)
    ticks = silence(t)
    for j, (a, b, lvl) in enumerate(segs):
        for i in range(N(a), min(N(b), len(gate))):
            gate[i] = lvl
        add(ticks, click(4500, 2, 0.02, 0.002, 330 + j), a, 0.5)
        add(ticks, click(3500, 2, 0.02, 0.002, 340 + j), b, 0.3)
    gate = lp(gate, 200)
    return fade(mix((mul(buzz, pad_to(gate, t)), 0, 1.0), (ticks, 0, 1.0)), 0.003, 0.08)


def glass_knock():
    out = silence(1.3)
    for j, at in enumerate((0.0, 0.3, 0.6)):
        k = mix((click(2200, 1.5, 0.03, 0.004, 350 + j), 0, 1.0),
                (modal(1850, 0.35, [(1, 1, 0.07), (1.47, 0.6, 0.05), (2.3, 0.3, 0.03)], seed=13 + j), 0, 0.35),
                (thump(260, 200, 0.06, 0.01, 1500, 0.3, 360 + j), 0, 0.5))
        add(out, k, at, 1.0 if j < 2 else 1.2)
    return out


def door_bang():
    out = silence(1.5)
    for j, at in enumerate((0.0, 0.38, 0.72)):
        b = mix((thump(75, 45, 0.5, 0.08, 600, 0.8, 370 + j), 0, 1.0), (modal(185, 0.4, [(1, 1, 0.12), (2.4, 0.4, 0.06)], seed=16 + j), 0, 0.4),
                (modal(1400, 0.3, METAL[:3], seed=20 + j), 0, 0.05))
        add(out, b, at, 0.85 + 0.15 * j)
    return softclip(out, 1.4)


def heavy_step():
    return pad_to(mix((thump(85, 42, 0.35, 0.06, 700, 0.8, 381), 0, 1.0), (click(1800, 1.5, 0.05, 0.007, 382), 0, 0.6),
                      (mul(hp(white(0.15, 383), 2000), env_lin(0.15, [(0, 0), (0.03, 0.25), (0.15, 0)])), 0.06, 0.6)), 0.42)


def heartbeat():
    def beat(f, seed):
        return mix((mul(osc(f, 0.25, f_end=f * 0.6), env_ad(0.25, 0.006, 0.05)), 0, 1.0),
                   (mul(osc(f * 2.1, 0.12, f_end=f * 1.3), env_ad(0.12, 0.004, 0.025)), 0, 0.4),
                   (mul(lp(white(0.1, seed), 250), env_ad(0.1, 0.003, 0.02)), 0, 0.6))
    return pad_to(lp(mix((beat(70, 391), 0, 1.0), (beat(58, 392), 0.27, 0.75)), 400), 0.85)


def breath_fast():
    out = silence(2.5)
    at = 0.0
    for j in range(3):
        rnd = random.Random(400 + j)
        ti = 0.32 + rnd.uniform(-0.03, 0.03)
        te = 0.38 + rnd.uniform(-0.03, 0.03)
        inh = mul(mix((bp(white(ti, 401 + j), 1800, 1.4), 0, 0.7), (bp(white(ti, 411 + j), 3200, 2.0), 0, 0.4)),
                  env_lin(ti, [(0, 0), (ti * 0.6, 1), (ti, 0)]))
        exh = mul(mix((bp(white(te, 421 + j), 1100, 1.2), 0, 0.8), (bp(white(te, 431 + j), 2400, 2), 0, 0.3),
                      (vocal(130, 110, te, [(700, 6, 1.0), (1200, 6, 0.5)], 0.0, 440 + j), 0, 0.05)),
                  env_lin(te, [(0, 0), (0.04, 1), (te, 0)]))
        add(out, inh, at, 0.7)
        add(out, exh, at + ti + 0.02, 1.0)
        at += ti + te + 0.08
    return out


def _cluster(midis, t, cutoff, attack=0.01, tau=1.0, seed=0):
    out = silence(t)
    rnd = random.Random(seed)
    for m in midis:
        for d in (-0.006, 0.006):
            add(out, osc(mtof(m) * (1 + d), t, "saw", phase=rnd.random()), 0, 0.3)
    return mul(lp(out, cutoff), env_ad(t, attack, tau))


def stinger_1():
    t = 3.6
    boom = mix((mul(osc(60, t, f_end=32), env_ad(t, 0.003, 0.6)), 0, 1.0),
               (mul(lp(white(t, 451), 1500), env_ad(t, 0.001, 0.15)), 0, 0.6))
    clus = _cluster([50, 51, 56, 57], t, 2500, 0.008, 0.9, 452)
    screech = mul(osc(1800, 2.0, f_end=2150, vib=0.012, vib_rate=7), env_lin(2.0, [(0, 0), (0.05, 0.35), (2.0, 0)]))
    return softclip(reverb(mix((boom, 0, 0.9), (clus, 0, 0.6), (screech, 0.02, 0.25)), 0.4, 0.85, 0.3, 1.0), 1.2)


def stinger_2():
    rise = 1.6
    riser = mul(svf(white(rise, 461), lambda f: 300 * (14 ** f), 2.0, "bp"), env_lin(rise, [(0, 0), (rise, 1)]))
    gl = silence(rise)
    for j, (a, b) in enumerate(((200, 820), (240, 760), (300, 1010), (180, 690))):
        add(gl, mul(osc(a, rise, f_end=b, vib=0.01, vib_rate=6 + j), env_lin(rise, [(0, 0), (rise, 0.25)])), 0, 1.0)
    hit = mix((thump(70, 35, 1.2, 0.25, 1200, 0.7, 462), 0, 1.0), (_cluster([62, 63, 68], 1.2, 3000, 0.005, 0.35, 463), 0, 0.5))
    return softclip(reverb(mix((riser, 0, 0.45), (gl, 0, 0.5), (hit, rise, 1.0)), 0.35, 0.84, 0.3, 1.0), 1.2)


def stinger_3():
    t = 2.5
    clus = silence(t)
    for m in (33, 34, 40):
        add(clus, osc(mtof(m), t, "saw", vib=0.003, vib_rate=0.7), 0, 0.3)
    clus = svf(clus, lambda f: 180 * (7 ** f), 1.2, "lp")
    clus = mul(clus, env_lin(t, [(0, 0), (2.3, 1.0), (2.5, 0)]))
    scrape = mul(mix((svf(white(t, 471), lambda f: 1400 + 200 * f, 25, "bp"), 0, 1), (svf(white(t, 472), lambda f: 2100 - 300 * f, 25, "bp"), 0, 0.7)),
                 env_lin(t, [(0, 0), (1.0, 0.3), (2.4, 1.0), (2.5, 0)]))
    end = thump(55, 30, 1.5, 0.3, 800, 0.6, 473)
    return softclip(reverb(mix((clus, 0, 0.8), (scrape, 0, 0.6), (end, t, 1.0)), 0.4, 0.86, 0.3, 1.2), 1.2)


def engine(t, f_fn, amp_fn, seed=0):
    """Car engine: firing frequency f_fn(frac), amplitude amp_fn(frac)."""
    n = N(t)
    out = [0.0] * n
    ph = 0.0
    rnd = random.Random(seed)
    jit = 1.0
    for i in range(n):
        fr = i / n
        if i % 128 == 0:
            jit = 1.0 + rnd.uniform(-0.04, 0.04)
        ph += f_fn(fr) * jit / SR
        ph -= math.floor(ph)
        out[i] = (2 * ph - 1) * amp_fn(fr)
    rumble = lp(white(t, seed + 1), 160)
    body = lp(out, 380, 1.2)
    return [b + r * 0.6 * amp_fn(i / n) for i, (b, r) in enumerate(zip(body, rumble))]


def car_arrive():
    t = 5.0
    eng = engine(t, lambda f: 48 - 20 * min(1, f / 0.7), lambda f: (0.15 + 0.85 * min(1, f / 0.55)) * (1 if f < 0.76 else max(0, 1 - (f - 0.76) / 0.03)), 481)
    tires = mul(bp(white(t, 482), 2500, 0.5), env_lin(t, [(0, 0.1), (1.8, 0.6), (3.3, 0.0), (5, 0)]))
    squeak = mul(osc(2300, 0.3, f_end=2000), env_lin(0.3, [(0, 0), (0.05, 0.08), (0.3, 0)]))
    off = click(1200, 1, 0.05, 0.01, 483)
    door = door_close()[N(0.36):]
    return fade(mix((eng, 0, 0.8), (tires, 0, 0.35), (squeak, 2.9, 1.0), (off, 3.8, 0.4), (door, 4.3, 0.6)), 0.3, 0.05)


def car_leave():
    t = 5.5
    door = door_close()[N(0.36):]
    starter = mul(osc(170, 0.6, "saw", f_end=220), [0.5 + 0.5 * math.sin(TAU * 11 * i / SR) for i in range(N(0.6))])
    starter = lp(starter, 900)
    eng = engine(4.3, lambda f: 28 + 30 * min(1, f / 0.3) - 6 * max(0, f - 0.3), lambda f: min(1, f / 0.05) * max(0, 1 - max(0, f - 0.35) / 0.65) ** 1.5, 491)
    tires = mul(bp(white(4.3, 492), 2500, 0.5), env_lin(4.3, [(0, 0), (1.3, 0.5), (4.3, 0)]))
    return mix((door, 0, 0.6), (starter, 0.6, 0.5), (eng, 1.15, 0.85), (tires, 1.15, 0.35))


def pump_beep():
    t = 0.38
    b = mul(osc(1000, 0.1, "square"), env_lin(0.1, [(0, 0), (0.004, 1), (0.09, 1), (0.1, 0)]))
    return pad_to(lp(mix((b, 0, 1), (b, 0.16, 1)), 3500), t)


def rain_hit_window():
    t = 2.0
    dens = lambda r: r.betavariate(1.6, 3.0) * t
    drops = scatter(t, 340, lambda r: (mix((noise_burst(0.01, r.uniform(2500, 6000), 2, 0.002, 0.0003, r.randint(0, 9999)), 0, 1.0),
                                            (mul(osc(r.uniform(1400, 3500), 0.02), env_ad(0.02, 0.0005, 0.004)), 0, 0.5)), r.uniform(0.2, 1.0)), 501, dens)
    wash = mul(bp(white(t, 502), 3000, 0.6), env_lin(t, [(0, 0), (0.4, 0.5), (1.2, 0.3), (2.0, 0)]))
    return fade(mix((drops, 0, 0.8), (wash, 0, 0.25)), 0.05, 0.2)


def ui_click():
    return pad_to(mix((mul(osc(1500, 0.04), env_ad(0.04, 0.0005, 0.008)), 0, 0.8), (click(4000, 2, 0.02, 0.002, 511), 0, 0.5)), 0.05)


def ui_hover():
    return pad_to(mul(osc(2500, 0.025), env_ad(0.025, 0.0005, 0.005)), 0.03)


def notify():
    return pad_to(mix((modal(1318.5, 0.5, BELL[:3], seed=21), 0, 0.6), (modal(1760, 0.5, BELL[:3], seed=22), 0.11, 0.6)), 0.7)


def pickup():
    rub = mul(bp(white(0.25, 521), 1500, 1.0), env_lin(0.25, [(0, 0), (0.03, 1), (0.25, 0)]))
    return pad_to(mix((rub, 0, 0.5), (thump(180, 120, 0.1, 0.02, 1200, 0.4, 522), 0.01, 0.5),
                      (click(3000, 2, 0.03, 0.004, 523), 0.0, 0.4)), 0.3)


def drop():
    rattle = scatter(0.2, 6, lambda r: (click(r.uniform(1500, 3000), 3, 0.03, 0.004, r.randint(0, 999)), r.uniform(0.1, 0.3)), 531)
    return pad_to(mix((thump(150, 70, 0.4, 0.05, 900, 0.7, 532), 0, 1.0), (rattle, 0.03, 0.6),
                      (thump(170, 90, 0.2, 0.03, 900, 0.5, 533), 0.14, 0.35)), 0.55)


def coffee_done():
    b = mul(osc(1320, 0.12), env_lin(0.12, [(0, 0), (0.005, 1), (0.1, 1), (0.12, 0)]))
    hiss = mul(lp(hp(white(1.0, 541), 1500), 6000), env_lin(1.0, [(0, 0), (0.05, 0.4), (1.0, 0)]))
    drip = mul(osc(900, 0.06, f_end=1600), env_ad(0.06, 0.002, 0.015))
    return mix((b, 0, 0.7), (b, 0.2, 0.7), (b, 0.4, 0.7), (hiss, 0.55, 0.3), (drip, 1.2, 0.4), (drip, 1.6, 0.3))


def mop_dip():
    t = 0.7
    plunge = mul(svf(white(t, 551), lambda f: 1200 - 800 * f, 2.0, "bp"), env_lin(t, [(0, 0), (0.04, 1), (0.25, 0.5), (0.7, 0)]))
    splash = scatter(0.5, 30, lambda r: (mul(osc(r.uniform(500, 1300), 0.05, f_end=r.uniform(1400, 2400)), env_ad(0.05, 0.002, 0.012)), r.uniform(0.1, 0.3)), 552)
    return mix((plunge, 0, 0.8), (splash, 0.02, 0.6), (thump(120, 70, 0.2, 0.04, 400, 0.4, 553), 0, 0.4))


def mop_stroke():
    t = 0.7
    sw = mul(svf(white(t, 561), lambda f: 600 + 500 * f, 1.5, "bp"), env_lin(t, [(0, 0), (0.15, 1), (0.5, 0.8), (0.7, 0)]))
    sq = mul(svf(white(t, 562), lambda f: 900 + 700 * f, 5.0, "bp"), [0.5 + 0.5 * w for w in osc(17, t)])
    return mix((sw, 0, 0.7), (mul(sq, env_lin(t, [(0, 0), (0.2, 0.5), (0.7, 0)])), 0, 0.5))


def door_lock():
    return pad_to(mix((click(3500, 3, 0.04, 0.004, 571), 0, 0.6), (click(2800, 3, 0.04, 0.004, 572), 0.12, 0.6),
                      (thump(200, 120, 0.15, 0.02, 1800, 0.6, 573), 0.25, 1.0), (click(2200, 2, 0.05, 0.006, 574), 0.25, 0.9),
                      (modal(1600, 0.25, METAL[:3], seed=23), 0.25, 0.12)), 0.6)


def sign_flip():
    swish = mul(bp(white(0.2, 581), 1800, 1.0), env_lin(0.2, [(0, 0), (0.1, 1), (0.2, 0)]))
    return pad_to(mix((click(2500, 2, 0.03, 0.004, 582), 0, 0.6), (swish, 0.02, 0.4),
                      (thump(300, 200, 0.08, 0.015, 2000, 0.5, 583), 0.2, 0.7), (click(3200, 2, 0.03, 0.004, 584), 0.2, 0.5),
                      (thump(300, 200, 0.06, 0.012, 2000, 0.5, 585), 0.32, 0.3)), 0.5)


def punch_clock():
    chunk = mix((thump(170, 90, 0.2, 0.03, 1500, 0.6, 591), 0, 1.0), (click(2400, 2, 0.04, 0.005, 592), 0, 0.8))
    return mix((click(3000, 2, 0.03, 0.004, 593), 0, 0.4), (chunk, 0.12, 1.0), (chunk, 0.3, 0.7),
               (modal(1568, 0.8, BELL[:3], seed=24), 0.31, 0.3))


def flashlight_on():
    return pad_to(mix((click(3800, 3, 0.03, 0.003, 601), 0, 1.0), (thump(400, 300, 0.04, 0.008, 3000, 0.3, 602), 0, 0.5)), 0.08)


def flashlight_off():
    return pad_to(mix((click(3000, 3, 0.03, 0.003, 603), 0, 1.0), (thump(350, 260, 0.04, 0.008, 3000, 0.3, 604), 0, 0.5)), 0.08)


def cctv_on():
    t = 1.0
    thunk = thump(110, 60, 0.3, 0.05, 1500, 0.6, 611)
    whine = mul(osc(7800, t, f_end=9500), env_lin(t, [(0, 0), (0.3, 0.06), (1.0, 0.04)]))
    static = mul(bp(white(0.5, 612), 3000, 0.4), env_lin(0.5, [(0, 0), (0.05, 1), (0.5, 0)]))
    return fade(mix((thunk, 0, 0.8), (static, 0.05, 0.5), (whine, 0.05, 1.0)), 0.002, 0.1)


def cctv_switch():
    static = mul(bp(white(0.22, 621), 2500, 0.4), env_lin(0.22, [(0, 0), (0.01, 1), (0.22, 0)]))
    return mix((click(3500, 3, 0.03, 0.003, 622), 0, 0.8), (static, 0.01, 0.6))


def swing():
    t = 0.35
    return mul(svf(white(t, 631), lambda f: 400 + 1600 * math.sin(math.pi * f), 2.0, "bp"),
               env_lin(t, [(0, 0), (0.15, 1), (0.35, 0)]))


def car_door():
    return mix((thump(95, 55, 0.4, 0.06, 700, 0.6, 641), 0, 1.0), (click(2600, 3, 0.04, 0.004, 642), 0, 0.7),
               (modal(900, 0.3, METAL[:3], seed=25), 0, 0.06))


def clock_chime():
    out = silence(4.2)
    for j, m in enumerate((76, 72, 74, 67)):
        add(out, bell_note(m, 2.4, 0.6), j * 0.6)
    return reverb(out, 0.25, 0.8, 0.4, 0.3)


def coins():
    return scatter(0.7, 14, lambda r: (modal(r.uniform(3500, 6000), 0.25, [(1, 1, 0.08), (2.7, 0.5, 0.04), (5.1, 0.3, 0.02)], seed=r.randint(0, 999)),
                                       r.uniform(0.2, 0.6)), 651, lambda r: r.betavariate(1.5, 3) * 0.55)


def counter_bang():
    return mix((thump(110, 55, 0.5, 0.07, 900, 0.8, 661), 0, 1.0), (modal(240, 0.5, [(1, 1, 0.1), (2.3, 0.5, 0.05)], seed=26), 0, 0.4),
               (scatter(0.3, 8, lambda r: (click(r.uniform(2000, 4000), 3, 0.03, 0.004, r.randint(0, 999)), r.uniform(0.1, 0.3)), 662), 0.02, 0.5))


def door_force():
    creak = mul(bp(osc(30, 0.7, "saw", f_end=60, jitter=0.25, seed=671), 750, 5), env_lin(0.7, [(0, 0), (0.1, 0.6), (0.6, 1), (0.7, 0)]))
    crack = mix((thump(80, 40, 0.6, 0.09, 2500, 1.0, 672), 0, 1.0),
                (scatter(0.3, 12, lambda r: (click(r.uniform(1000, 3500), 2, 0.04, 0.006, r.randint(0, 999)), r.uniform(0.2, 0.6)), 673), 0, 0.8),
                (modal(1500, 0.5, METAL, seed=27), 0, 0.15))
    return softclip(mix((creak, 0, 0.5), (crack, 0.65, 1.0), (door_open(), 0.7, 0.4)), 1.3)


def door_slam():
    return softclip(mix((door_close()[N(0.3):], 0, 1.0), (thump(70, 40, 0.6, 0.1, 1200, 0.8, 681), 0.08, 0.8),
                        (modal(1300, 0.5, METAL[:3], seed=28), 0.08, 0.12)), 1.3)


def knock():
    out = silence(1.0)
    for j, at in enumerate((0.0, 0.22, 0.44)):
        k = mix((thump(160, 120, 0.15, 0.025, 1800, 0.6, 690 + j), 0, 1.0), (click(1500, 1.5, 0.04, 0.006, 695 + j), 0, 0.6),
                (modal(210, 0.2, [(1, 1, 0.05), (2.6, 0.4, 0.03)], seed=29 + j), 0, 0.5))
        add(out, k, at, 1.0)
    return out


def phone_hangup():
    return pad_to(mix((thump(180, 100, 0.2, 0.03, 1800, 0.6, 701), 0, 1.0), (click(2200, 2, 0.04, 0.005, 702), 0, 0.8),
                      (modal(1180, 0.25, [(1, 1, 0.06)], seed=30), 0.005, 0.12)), 0.35)


def radio_on():
    static = mul(bp(white(0.5, 711), 2200, 0.5), env_lin(0.5, [(0, 0), (0.02, 1), (0.25, 0.4), (0.5, 0)]))
    return mix((click(3000, 3, 0.03, 0.003, 712), 0, 0.8), (static, 0.02, 0.5))


def radio_off():
    static = mul(bp(white(0.12, 721), 2200, 0.5), env_lin(0.12, [(0, 0.6), (0.12, 0)]))
    return mix((static, 0, 0.5), (click(2600, 3, 0.03, 0.003, 722), 0.03, 0.8))


def spill():
    t = 0.9
    splash = mul(svf(white(t, 731), lambda f: 1500 - 900 * f, 1.2, "bp"), env_lin(t, [(0, 0), (0.02, 1), (0.3, 0.4), (0.9, 0)]))
    drops = scatter(0.7, 40, lambda r: (mul(osc(r.uniform(600, 1500), 0.04, f_end=r.uniform(1500, 2600)), env_ad(0.04, 0.002, 0.01)), r.uniform(0.1, 0.35)), 732)
    return mix((thump(200, 90, 0.2, 0.03, 1500, 0.6, 733), 0, 0.6), (splash, 0, 0.8), (drops, 0.05, 0.6))


# ---------------------------------------------------------------------------
# Round 3 SFX (STORY+AUDIO): road, jobs, radio, anomalies
# ---------------------------------------------------------------------------

def doppler_pass(t, f0, seed, semi=False):
    """A vehicle passing on wet asphalt: pitch falls through the closest point (t/2),
    loudness peaks there, tire hiss on top."""
    mid = t / 2
    c = 343.0
    v = 24.0 if not semi else 20.0
    d0 = 6.0
    def rel(fr):
        x = (fr * t - mid) * v
        return x, math.sqrt(x * x + d0 * d0)
    def fmul(fr):
        x, d = rel(fr)
        vr = v * x / d                      # receding speed (+ away)
        return c / (c + vr)
    def amp(fr):
        _x, d = rel(fr)
        return min(1.0, (d0 / d) ** 1.4)
    eng = engine(t, lambda fr: f0 * fmul(fr), amp, seed)
    n = N(t)
    hiss = bp(white(t, seed + 7), 1800, 0.45)
    hiss = svf(hiss, lambda fr: 900 + 2600 * fmul(fr) ** 6 * amp(fr), 0.6, "lp")
    spray = [h * amp(i / n) ** 1.2 for i, h in enumerate(hiss)]
    parts = [(eng, 0, 0.55 if not semi else 0.8), (spray, 0, 0.9)]
    if semi:
        whine = osc(f0 * 9, t, "saw")
        whine = [w * amp(i / n) ** 2 * fmul(i / n) for i, w in enumerate(lp(whine, 900))]
        parts.append((whine, 0, 0.12))
        rumble = [r * amp(i / n) for i, r in enumerate(lp(white(t, seed + 9), 70))]
        parts.append((rumble, 0, 1.6))
    return fade(mix(*parts), 0.2, 0.3)


def car_pass():
    return doppler_pass(3.2, 38, 801)


def truck_pass():
    return doppler_pass(4.2, 22, 811, semi=True)


def car_idle():
    t = 2.5
    return fade(engine(t, lambda f: 26 + 1.5 * math.sin(TAU * 3 * f), lambda f: 0.6, 821), 0.15, 0.15)


def car_start():
    t = 2.2
    starter = mul(osc(160, 0.7, "saw", f_end=210), [0.5 + 0.5 * math.sin(TAU * 12 * i / SR) for i in range(N(0.7))])
    starter = lp(starter, 900)
    eng = engine(1.5, lambda f: 26 + 30 * math.exp(-((f - 0.2) / 0.15) ** 2), lambda f: min(1, f / 0.05) * (1 - 0.3 * f), 831)
    return mix((starter, 0, 0.6), (eng, 0.65, 0.9))


def car_horn():
    t = 0.75
    a = osc(415, t, "square")
    b = osc(523, t, "square")
    s = lp(mix((a, 0, 0.5), (b, 0, 0.5)), 2200, 1.5)
    s = bp(s, 900, 0.7)
    return softclip(mul(s, env_lin(t, [(0, 0), (0.01, 1), (0.68, 1), (0.75, 0)])), 2.0)


def car_brake():
    t = 1.1
    sq = osc(1900, t, "saw", f_end=1500, jitter=0.02, seed=841)
    sq = bp(sq, 2100, 4)
    hiss = bp(white(t, 842), 2400, 0.5)
    env = env_lin(t, [(0, 0), (0.08, 1), (0.8, 0.8), (1.1, 0)])
    return mix((mul(sq, env), 0, 0.35), (mul(hiss, env), 0, 0.6))


def pump_handle():
    return mix((thump(220, 140, 0.2, 0.03, 2200, 0.7, 851), 0, 0.9), (modal(1250, 0.4, METAL[:3], seed=852), 0, 0.2),
               (click(2800, 3, 0.03, 0.004, 853), 0.12, 0.6))


def pump_run():
    t = 2.0
    hum = lp(osc(118, t, "saw"), 600)
    flow = bp(white(t, 861), 900, 0.8)
    trem = [0.8 + 0.2 * math.sin(TAU * 7 * i / SR) for i in range(N(t))]
    return fade(mix((hum, 0, 0.25), (mul(flow, trem), 0, 0.6)), 0.08, 0.15)


def toilet_flush():
    t = 3.6
    handle = mix((click(2400, 2, 0.04, 0.006, 871), 0, 0.7), (thump(180, 110, 0.15, 0.02, 1500, 0.5, 872), 0, 0.5))
    rush = svf(white(t, 873), lambda f: 600 + 1400 * math.sin(math.pi * min(1, f * 1.3)), 0.8, "bp")
    rush = mul(rush, env_lin(t, [(0, 0), (0.15, 1), (1.4, 0.9), (2.4, 0.35), (3.6, 0)]))
    gurgle = scatter(2.0, 24, lambda r: (mul(osc(r.uniform(200, 500), 0.08, f_end=r.uniform(600, 900)), env_ad(0.08, 0.004, 0.025)), r.uniform(0.1, 0.35)), 874,
                     lambda r: r.uniform(0.6, 2.4))
    refill = mul(bp(white(1.6, 875), 3000, 2.0), env_lin(1.6, [(0, 0), (0.4, 0.3), (1.6, 0)]))
    return reverb(mix((handle, 0, 1.0), (rush, 0.1, 0.8), (gurgle, 0, 0.7), (refill, 2.0, 0.4)), 0.2, 0.7, 0.4, 0.6)


def plunger():
    t = 0.8
    suck = mul(svf(white(t, 881), lambda f: 300 + 400 * f, 3.0, "bp"), env_lin(t, [(0, 0), (0.1, 1), (0.4, 0.6), (0.5, 0)]))
    pop = mix((thump(160, 260, 0.1, 0.02, 1200, 0.5, 882), 0, 1.0), (click(900, 2, 0.04, 0.008, 883), 0, 0.6))
    return mix((suck, 0, 0.7), (pop, 0.45, 0.9))


def spray():
    t = 0.45
    out = silence(t)
    for at in (0.0, 0.22):
        hs = mul(hp(white(0.18, 891 + int(at * 10)), 3500), env_lin(0.18, [(0, 0), (0.01, 1), (0.14, 0.8), (0.18, 0)]))
        add(out, hs, at, 0.7)
        add(out, click(2000, 3, 0.02, 0.003, 895), at, 0.4)
    return out


def wipe():
    t = 0.5
    sq = mul(svf(white(t, 901), lambda f: 1800 + 1200 * math.sin(TAU * f), 6.0, "bp"), [0.6 + 0.4 * w for w in osc(23, t)])
    return mul(sq, env_lin(t, [(0, 0), (0.08, 1), (0.4, 0.8), (0.5, 0)]))


def broom():
    t = 0.6
    s = mul(svf(white(t, 911), lambda f: 2500 + 2000 * f, 0.7, "bp"), env_lin(t, [(0, 0), (0.12, 1), (0.45, 0.6), (0.6, 0)]))
    bristle = scatter(t, 40, lambda r: (click(r.uniform(3000, 7000), 2, 0.015, 0.002, r.randint(0, 999)), r.uniform(0.05, 0.2)), 912)
    return mix((s, 0, 0.6), (bristle, 0, 0.5))


def squeegee():
    t = 0.9
    sq = osc(420, t, "saw", f_end=560, jitter=0.12, seed=921)
    sq = bp(sq, 1300, 3)
    water = bp(white(t, 922), 1100, 0.7)
    env = env_lin(t, [(0, 0), (0.1, 1), (0.75, 0.8), (0.9, 0)])
    return mix((mul(sq, env), 0, 0.35), (mul(water, env), 0, 0.6))


def glass_break():
    t = 1.6
    crash = noise_burst(0.4, 4500, 0.5, 0.06, 0.0005, 931, "hp")
    shards = scatter(1.2, 50, lambda r: (modal(r.uniform(2500, 7500), 0.25, [(1, 1, 0.05), (2.4, 0.5, 0.03)], seed=r.randint(0, 999)), r.uniform(0.1, 0.5)), 932,
                     lambda r: r.betavariate(1.2, 3) * 1.2)
    thud = thump(140, 70, 0.3, 0.04, 1500, 0.6, 933)
    splat = mul(bp(white(0.5, 934), 900, 1.0), env_lin(0.5, [(0, 0), (0.02, 0.6), (0.5, 0)]))
    return mix((thud, 0, 0.8), (crash, 0, 0.9), (shards, 0.01, 0.8), (splat, 0.05, 0.5))


def splat():
    t = 0.7
    wet = mul(svf(white(t, 941), lambda f: 700 - 400 * f, 1.5, "bp"), env_lin(t, [(0, 0), (0.02, 1), (0.25, 0.4), (0.7, 0)]))
    drops = scatter(0.5, 18, lambda r: (mul(osc(r.uniform(300, 800), 0.05, f_end=r.uniform(900, 1500)), env_ad(0.05, 0.002, 0.012)), r.uniform(0.1, 0.3)), 942)
    return mix((thump(110, 60, 0.25, 0.04, 600, 0.6, 943), 0, 0.6), (wet, 0, 0.9), (drops, 0.05, 0.6))


def scratch_off():
    t = 0.6
    s = svf(white(t, 951), lambda f: 3000 + 1500 * math.sin(TAU * 3 * f), 1.2, "bp")
    am = [0.4 + 0.6 * abs(math.sin(TAU * 6 * i / SR)) for i in range(N(t))]
    return fade(mul(s, am), 0.03, 0.06)


def ticket_tear():
    t = 0.45
    rip = svf(white(t, 961), lambda f: 2500 + 2500 * f, 1.0, "bp")
    perf = [0.3 + 0.7 * (1 if math.sin(TAU * 60 * i / SR) > 0.3 else 0) for i in range(N(t))]
    return mul(mul(rip, perf), env_lin(t, [(0, 0), (0.02, 1), (0.35, 0.8), (0.45, 0)]))


def win_ding():
    out = silence(1.6)
    for j, m in enumerate((79, 84, 88)):
        add(out, bell_note(m, 1.2, 0.5), j * 0.11)
    return reverb(out, 0.2, 0.75, 0.4, 0.4)


def receipt_print():
    t = 1.3
    buzz = mul(bp(osc(220, t, "square"), 1800, 1.2), [0.5 + 0.5 * (1 if (i // N(0.035)) % 2 else 0) for i in range(N(t))])
    buzz = mul(buzz, env_lin(t, [(0, 0), (0.02, 1), (1.0, 1), (1.05, 0), (1.3, 0)]))
    tear = mul(bp(white(0.2, 971), 3500, 1.0), env_lin(0.2, [(0, 0), (0.02, 1), (0.2, 0)]))
    return mix((buzz, 0, 0.35), (tear, 1.08, 0.5))


def ice_bag():
    t = 0.9
    thud = thump(120, 60, 0.4, 0.06, 900, 0.8, 981)
    cubes = scatter(0.5, 30, lambda r: (modal(r.uniform(1800, 4200), 0.12, [(1, 1, 0.02), (2.1, 0.4, 0.01)], seed=r.randint(0, 999)), r.uniform(0.1, 0.4)), 982)
    crinkle = mul(hp(white(0.4, 983), 3000), env_lin(0.4, [(0, 0), (0.03, 0.4), (0.4, 0)]))
    return mix((thud, 0, 1.0), (cubes, 0.01, 0.7), (crinkle, 0, 0.4))


def ice_rattle():
    return scatter(0.8, 45, lambda r: (modal(r.uniform(1500, 4500), 0.1, [(1, 1, 0.015), (2.3, 0.4, 0.008)], seed=r.randint(0, 999)), r.uniform(0.1, 0.4)), 991)


def sizzle():
    t = 2.0
    crackle = scatter(t, 160, lambda r: (click(r.uniform(2500, 7000), 2, 0.012, 0.0015, r.randint(0, 9999)), r.uniform(0.1, 0.6)), 1001)
    hiss = bp(white(t, 1002), 5000, 0.5)
    return fade(mix((crackle, 0, 0.8), (hiss, 0, 0.12)), 0.1, 0.2)


def trash_bin():
    return mix((thump(130, 70, 0.4, 0.05, 1600, 0.8, 1011), 0, 1.0), (modal(380, 0.6, METAL[:4], seed=1012), 0, 0.25),
               (scatter(0.3, 8, lambda r: (click(r.uniform(1500, 3500), 2, 0.03, 0.004, r.randint(0, 999)), r.uniform(0.1, 0.4)), 1013), 0.03, 0.6))


def hand_truck():
    t = 1.6
    roll = lp(white(t, 1021), 300)
    rattle = scatter(t, 40, lambda r: (click(r.uniform(1200, 2600), 3, 0.03, 0.004, r.randint(0, 999)), r.uniform(0.1, 0.35)), 1022)
    squeak = mul(osc(1700, t, f_end=1900, vib=0.02, vib_rate=3), [max(0.0, math.sin(TAU * 1.6 * i / SR)) ** 4 for i in range(N(t))])
    return fade(mix((roll, 0, 1.0), (rattle, 0, 0.6), (squeak, 0, 0.05)), 0.1, 0.2)


def clipboard():
    t = 0.9
    scrib = svf(white(t, 1031), lambda f: 2500 + 1200 * math.sin(TAU * 5 * f), 2.5, "bp")
    am = [abs(math.sin(TAU * 4.5 * i / SR)) for i in range(N(t))]
    return mix((mul(scrib, am), 0, 0.5), (click(2000, 2, 0.04, 0.006, 1032), 0.85, 0.5))


def raccoon():
    t = 1.2
    out = silence(t)
    rnd = random.Random(1041)
    at = 0.0
    while at < 0.95:
        d = rnd.uniform(0.04, 0.09)
        f = rnd.uniform(1400, 2600)
        ch = vocal(f, f * rnd.uniform(0.7, 1.3), d, [(2800, 4, 1.0), (4200, 5, 0.5)], 0.3, rnd.randint(0, 999), 0.08)
        add(out, mul(ch, env_lin(d, [(0, 0), (0.005, 1), (d, 0)])), at, rnd.uniform(0.5, 1.0))
        at += d + rnd.uniform(0.01, 0.07)
    return out


def raccoon_crash():
    boxes = mix((thump(120, 55, 0.5, 0.07, 800, 0.8, 1051), 0, 1.0), (thump(150, 70, 0.4, 0.05, 900, 0.7, 1052), 0.18, 0.8),
                (thump(100, 50, 0.4, 0.06, 700, 0.7, 1053), 0.4, 0.7))
    cans = scatter(1.0, 14, lambda r: (modal(r.uniform(900, 2400), 0.3, METAL[:3], seed=r.randint(0, 999)), r.uniform(0.05, 0.2)), 1054,
                   lambda r: r.uniform(0.1, 1.0))
    return mix((boxes, 0, 1.0), (cans, 0, 0.6), (raccoon(), 0.7, 0.5))


def truck_beep():
    t = 0.62
    b = mul(osc(1040, 0.3, "square"), env_lin(0.3, [(0, 0), (0.005, 1), (0.29, 1), (0.3, 0)]))
    return pad_to(reverb(lp(b, 2500), 0.25, 0.7, 0.4, 0.3), t)


def text_buzz():
    out = silence(0.8)
    bz = mul(lp(osc(170, 0.22, "square"), 600), env_lin(0.22, [(0, 0), (0.01, 1), (0.2, 1), (0.22, 0)]))
    add(out, bz, 0, 0.8)
    add(out, bz, 0.32, 0.8)
    return out


# --- radio beds (one-shots ~10 s, the radio re-triggers them) --------------------

def _radio_fx(sig, seed):
    s = bp(sig, 1500, 0.55)
    hiss = bp(white(len(s) / SR, seed), 2500, 0.6)
    crack = [random.Random(seed + i).uniform(-1, 1) if (i * 7919 + seed) % 2203 == 0 else 0.0 for i in range(len(s))]
    return softclip([x + h * 0.03 + c * 0.2 for x, h, c in zip(s, hiss, crack)], 1.6)


def radio_oldies():
    t = 10.0
    out = silence(t)
    prog = [(48, [60, 64, 67]), (45, [60, 64, 69]), (41, [60, 65, 69]), (43, [59, 62, 67])]
    beat = 0.5
    for bar in range(5):
        root, tri = prog[bar % 4]
        b0 = bar * 4 * beat
        for k in range(4):
            add(out, piano(root - 12 if k % 2 == 0 else root - 5, 0.6, 0.4), b0 + k * beat)
            if k % 2 == 1:
                for m in tri:
                    add(out, epiano(m, 0.45, 0.18), b0 + k * beat + 0.25)
            add(out, hat(1100 + bar * 4 + k, 0.03), b0 + k * beat + 0.25, 0.08)
        mel = [tri[2] + 12, tri[1] + 12, tri[2] + 12, tri[0] + 12]
        for k, m in enumerate(mel):
            add(out, epiano(m, 0.9, 0.22), b0 + k * beat * (2 if k else 1))
    out = reverb(out, 0.25, 0.8, 0.4, 0.4)[:N(t)]
    return fade(_radio_fx(out, 1101), 0.3, 0.6)


def radio_talk():
    """Quiet late-night talk-show bed: soft pad under the host, lots of air."""
    t = 10.0
    p = pad([45, 52, 57, 60], 9.0, 2.0, 1.0, 700, 0.06, seed=1111, shape="tri")
    out = pad_to(p, t)
    add(out, lp(white(t, 1112), 300), 0, 0.03)
    return fade(_radio_fx(out, 1113), 0.5, 1.0)


def radio_static():
    t = 6.0
    s = svf(white(t, 1121), lambda f: 1800 + 900 * math.sin(TAU * 1.5 * f), 0.7, "bp")
    am = [0.6 + 0.4 * math.sin(TAU * 0.7 * i / SR) * math.sin(TAU * 3.1 * i / SR) for i in range(N(t))]
    ghost = mul(osc(660, t, vib=0.02, vib_rate=0.4), env_lin(t, [(0, 0), (2.5, 0), (3.2, 0.05), (4.0, 0)]))
    return fade(mix((mul(s, am), 0, 0.7), (ghost, 0, 1.0)), 0.2, 0.4)


def radio_tune():
    t = 0.7
    sweep = osc(400, t, "sine", f_end=3200)
    s = svf(white(t, 1131), lambda f: 800 + 2500 * f, 2.0, "bp")
    return mix((mul(s, env_lin(t, [(0, 0), (0.05, 1), (0.6, 0.8), (0.7, 0)])), 0, 0.7),
               (mul(sweep, env_lin(t, [(0, 0), (0.3, 0.1), (0.7, 0)])), 0, 1.0))


def _music_box(melody, step, t, seed):
    out = silence(t)
    tine = [(1.0, 1.0, 0.7), (3.0, 0.25, 0.2), (5.9, 0.1, 0.08)]
    for k, m in enumerate(melody):
        if m:
            add(out, modal(mtof(m), 1.6, tine, seed=seed + k), k * step, 0.35)
    return reverb(out, 0.35, 0.85, 0.3, 0.8)[:N(t)]


LULLABY = [72, 76, 79, 76, 72, 0, 74, 77, 81, 77, 74, 0, 72, 76, 79, 84, 83, 79, 77, 74, 72, 0, 0, 0]


def radio_lullaby():
    """The station that only exists after hours: a music box, slightly too slow, drifting."""
    t = 12.0
    mb = _music_box(LULLABY, 0.46, t, 1141)
    # slow pitch drift: resample with a wobbling read speed
    n = N(t)
    out = [0.0] * n
    pos = 0.0
    for i in range(n):
        j = int(pos)
        if j + 1 >= len(mb):
            break
        fr = pos - j
        out[i] = mb[j] * (1 - fr) + mb[j + 1] * fr
        pos += 0.97 + 0.02 * math.sin(TAU * 0.23 * i / SR)
    return fade(_radio_fx(out, 1142), 0.4, 0.8)


def music_box():
    return fade(_music_box(LULLABY[:12], 0.42, 5.6, 1151), 0.01, 0.5)


# --- anomaly / dread ---------------------------------------------------------------

def snap_back():
    """Put-back sting: a reversed swell that snaps shut, a light-tube flicker, a low thud."""
    t = 1.6
    swell = mul(svf(white(0.9, 1161), lambda f: 300 * (12 ** f), 3.0, "bp"), env_lin(0.9, [(0, 0), (0.85, 1), (0.9, 0)]))
    tone = mul(osc(110, 0.9, "saw", f_end=220), env_lin(0.9, [(0, 0), (0.85, 0.5), (0.9, 0)]))
    snap = mix((thump(90, 40, 0.6, 0.1, 2500, 0.9, 1162), 0, 1.0), (click(3000, 1.5, 0.05, 0.006, 1163), 0, 0.8))
    buzz = light_buzz_flicker()[:N(0.6)]
    return mix((swell, 0, 0.5), (lp(tone, 900), 0, 0.3), (snap, 0.9, 1.0), (buzz, 0.92, 0.4))


def anomaly_appear():
    t = 3.0
    lo = mul(osc(41, t, f_end=38), env_lin(t, [(0, 0), (1.5, 1), (3.0, 0)]))
    air = mul(svf(white(t, 1171), lambda f: 200 + 500 * math.sin(math.pi * f), 4, "bp"), env_lin(t, [(0, 0), (1.5, 0.6), (3.0, 0)]))
    return reverb(mix((lo, 0, 0.8), (air, 0, 0.5)), 0.4, 0.86, 0.4, 0.8)


def whisper():
    """Breathy formant noise shaped like syllables (no words)."""
    t = 1.8
    out = silence(t)
    rnd = random.Random(1181)
    at = 0.05
    while at < 1.5:
        d = rnd.uniform(0.12, 0.28)
        f1, f2 = rnd.choice(((700, 1200), (400, 2000), (300, 900), (600, 1700)))
        n = white(d, rnd.randint(0, 9999))
        syl = mix((bp(n, f1, 6), 0, 1.0), (bp(n, f2, 8), 0, 0.7), (hp(n, 4000), 0, 0.25 if rnd.random() < 0.4 else 0.05))
        add(out, mul(syl, env_lin(d, [(0, 0), (d * 0.3, 1), (d, 0)])), at, 1.0)
        at += d + rnd.uniform(0.02, 0.12)
    return reverb(out, 0.35, 0.82, 0.4, 0.6)


def kid_laugh():
    t = 1.6
    out = silence(t)
    rnd = random.Random(1191)
    at = 0.05
    f = 520
    for k in range(6):
        d = 0.11
        v = vocal(f, f * 0.92, d, [(1000, 5, 1.0), (1800, 6, 0.6), (3100, 8, 0.3)], 0.4, rnd.randint(0, 999), 0.03)
        add(out, mul(v, env_lin(d, [(0, 0), (0.02, 1), (d, 0)])), at, 1.0 - k * 0.1)
        at += d + 0.06
        f *= 0.96
    out = lp(out, 2200)                       # far away, through a wall
    return reverb(out, 0.5, 0.87, 0.4, 0.9)


def cam_reboot():
    t = 2.2
    down = mul(osc(9000, 0.6, f_end=200), env_lin(0.6, [(0, 0.05), (0.6, 0)]))
    clk = click(2500, 2, 0.04, 0.006, 1201)
    whine = mul(osc(200, 1.2, f_end=9200), env_lin(1.2, [(0, 0), (1.2, 0.05)]))
    static = mul(bp(white(0.4, 1202), 3000, 0.4), env_lin(0.4, [(0, 0), (0.02, 1), (0.4, 0)]))
    return mix((down, 0, 1.0), (clk, 0.6, 0.8), (whine, 0.8, 1.0), (static, 1.8, 0.6))


def static_burst():
    t = 0.6
    return mul(bp(white(t, 1211), 2600, 0.35), env_lin(t, [(0, 0), (0.01, 1), (0.4, 0.7), (0.6, 0)]))


def blink():
    t = 0.8
    wh = mul(svf(white(t, 1221), lambda f: 1500 - 1200 * math.sin(math.pi * f), 1.0, "lp"), env_lin(t, [(0, 0), (0.3, 1), (0.8, 0)]))
    thud = thump(55, 40, 0.5, 0.15, 300, 0.2, 1222)
    return mix((wh, 0, 0.5), (thud, 0.25, 0.6))


# name -> (generator, peak)
SFX = {
    "step_tile1": (lambda: step_tile(1), 0.55),
    "step_tile2": (lambda: step_tile(2), 0.55),
    "step_tile3": (lambda: step_tile(3), 0.55),
    "step_concrete": (step_concrete, 0.55),
    "step_carpet": (step_carpet, 0.45),
    "step_wet": (step_wet, 0.6),
    "door_chime": (door_chime, 0.7),
    "door_open": (door_open, 0.7),
    "door_close": (door_close, 0.8),
    "door_locked": (door_locked, 0.8),
    "register_beep": (register_beep, 0.5),
    "register_drawer": (register_drawer, 0.75),
    "scanner_beep": (scanner_beep, 0.45),
    "coffee_brew": (coffee_brew, 0.6),
    "pour": (pour, 0.6),
    "sip": (sip, 0.55),
    "mop_squish": (mop_squish, 0.6),
    "mop_slosh": (mop_slosh, 0.65),
    "bucket_fill": (bucket_fill, 0.6),
    "tap_water": (tap_water, 0.55),
    "box_pickup": (box_pickup, 0.6),
    "box_drop": (box_drop, 0.85),
    "shelf_place": (shelf_place, 0.6),
    "bag_rustle": (bag_rustle, 0.55),
    "dumpster_lid": (dumpster_lid, 0.9),
    "punch_hit": (punch_hit, 0.9),
    "hurt_grunt": (hurt_grunt, 0.8),
    "body_fall": (body_fall, 0.9),
    "phone_ring": (phone_ring, 0.65),
    "phone_pickup": (phone_pickup, 0.65),
    "breaker_clunk": (breaker_clunk, 0.85),
    "power_down": (power_down, 0.85),
    "power_up": (power_up, 0.8),
    "light_buzz_flicker": (light_buzz_flicker, 0.55),
    "glass_knock": (glass_knock, 0.85),
    "door_bang": (door_bang, 0.95),
    "heavy_step": (heavy_step, 0.85),
    "heartbeat": (heartbeat, 0.9),
    "breath_fast": (breath_fast, 0.6),
    "stinger_1": (stinger_1, 0.95),
    "stinger_2": (stinger_2, 0.95),
    "stinger_3": (stinger_3, 0.95),
    "car_arrive": (car_arrive, 0.7),
    "car_leave": (car_leave, 0.7),
    "pump_beep": (pump_beep, 0.45),
    "rain_hit_window": (rain_hit_window, 0.7),
    "ui_click": (ui_click, 0.4),
    "ui_hover": (ui_hover, 0.25),
    "notify": (notify, 0.5),
    # names used by tasks.py
    "pickup": (pickup, 0.5),
    "drop": (drop, 0.75),
    "coffee_done": (coffee_done, 0.55),
    "mop_dip": (mop_dip, 0.65),
    "mop_stroke": (mop_stroke, 0.55),
    "door_lock": (door_lock, 0.75),
    "sign_flip": (sign_flip, 0.6),
    "punch_clock": (punch_clock, 0.7),
    "breaker": (breaker_clunk, 0.85),
    "flashlight_on": (flashlight_on, 0.5),
    "flashlight_off": (flashlight_off, 0.5),
    "cctv_on": (cctv_on, 0.6),
    "cctv_switch": (cctv_switch, 0.55),
    "swing": (swing, 0.6),
    # names used by npc.py / story.py
    "car_door": (car_door, 0.75),
    "clock_chime": (clock_chime, 0.6),
    "coins": (coins, 0.55),
    "counter_bang": (counter_bang, 0.9),
    "door_force": (door_force, 0.95),
    "door_rattle": (door_locked, 0.8),
    "door_slam": (door_slam, 0.95),
    "flicker": (light_buzz_flicker, 0.55),
    "knock": (knock, 0.85),
    "phone_hangup": (phone_hangup, 0.65),
    "punch": (punch_hit, 0.9),
    "radio_on": (radio_on, 0.5),
    "radio_off": (radio_off, 0.5),
    "spill": (spill, 0.7),
    # round 3 (STORY+AUDIO): road, jobs, radio, anomalies
    "car_pass": (car_pass, 0.8),
    "truck_pass": (truck_pass, 0.9),
    "car_idle": (car_idle, 0.55),
    "car_start": (car_start, 0.7),
    "car_horn": (car_horn, 0.75),
    "car_brake": (car_brake, 0.6),
    "pump_handle": (pump_handle, 0.6),
    "pump_run": (pump_run, 0.45),
    "toilet_flush": (toilet_flush, 0.75),
    "plunger": (plunger, 0.7),
    "spray": (spray, 0.5),
    "wipe": (wipe, 0.45),
    "broom": (broom, 0.5),
    "squeegee": (squeegee, 0.55),
    "glass_break": (glass_break, 0.9),
    "splat": (splat, 0.7),
    "scratch_off": (scratch_off, 0.45),
    "ticket_tear": (ticket_tear, 0.5),
    "win_ding": (win_ding, 0.6),
    "receipt_print": (receipt_print, 0.5),
    "ice_bag": (ice_bag, 0.75),
    "ice_rattle": (ice_rattle, 0.55),
    "sizzle": (sizzle, 0.4),
    "trash_bin": (trash_bin, 0.75),
    "hand_truck": (hand_truck, 0.55),
    "clipboard": (clipboard, 0.45),
    "raccoon": (raccoon, 0.6),
    "raccoon_crash": (raccoon_crash, 0.85),
    "text_buzz": (text_buzz, 0.5),
    "truck_beep": (truck_beep, 0.5),
    "radio_oldies": (radio_oldies, 0.5),
    "radio_talk": (radio_talk, 0.35),
    "radio_static": (radio_static, 0.4),
    "radio_tune": (radio_tune, 0.45),
    "radio_lullaby": (radio_lullaby, 0.5),
    "music_box": (music_box, 0.55),
    "snap_back": (snap_back, 0.9),
    "anomaly_appear": (anomaly_appear, 0.6),
    "whisper": (whisper, 0.55),
    "kid_laugh": (kid_laugh, 0.5),
    "cam_reboot": (cam_reboot, 0.55),
    "static_burst": (static_burst, 0.6),
    "blink": (blink, 0.55),
}


def make_sfx(name):
    fn, pk = SFX[name]
    sig = fn()
    sig = trim_tail(sig)
    fade(sig, 0.002, 0.02)
    sig = normalize(sig, pk)
    path = OUT / f"sfx_{name}.wav"
    write_wav(path, sig)
    return name, len(sig) / SR


# ===========================================================================
# Loops (ambience + music)
# ===========================================================================

class Loop:
    """A buffer of 2 periods + tail; anything placed is wrapped at period L."""

    def __init__(self, L, tail=TAIL):
        self.L = L
        self.tail = tail
        self.nL = N(L)
        self.n = 2 * self.nL + N(tail)
        self.buf = [0.0] * self.n

    def q(self, f):
        """Quantise a frequency so it repeats exactly every L seconds."""
        return max(1, round(f * self.L)) / self.L

    def place(self, sig, t, gain=1.0):
        t = t % self.L
        for k in range(3):
            add(self.buf, sig, t + k * self.L, gain)

    def noise(self, seed):
        base = white(0, seed, n=self.nL)
        out = base * 3
        return out[:self.n]

    def osc(self, f, shape="sine", phase=0.0):
        return osc(self.q(f), 0, shape, phase=phase, n=self.n)

    def lfo(self, rate, phase=0.0, lo=0.0, hi=1.0):
        r = self.q(rate)
        s = math.sin
        return [lo + (hi - lo) * (0.5 + 0.5 * s(TAU * (r * i / SR + phase))) for i in range(self.n)]

    def svf(self, sig, rate, lo_hz, hi_hz, q=0.707, mode="lp", phase=0.0):
        """Filter the whole buffer with a cutoff swept periodically (rate quantised to 1/L)."""
        cut = self.lfo(rate, phase, lo_hz, hi_hz)
        n = self.n
        return svf(sig, lambda f: cut[min(n - 1, int(f * n))], q, mode)

    def add_full(self, sig, gain=1.0):
        for i in range(self.n):
            self.buf[i] += sig[i] * gain

    def cycle(self):
        """One period (no tail) from the steady-state middle."""
        return self.buf[self.nL:2 * self.nL]

    def finish(self):
        seg = self.buf[self.nL:]
        nt = N(self.tail)
        for i in range(nt):
            g = i / nt
            seg[i] *= g
            seg[len(seg) - 1 - i] *= g
        return seg


# --- instruments -----------------------------------------------------------

def pad(midis, dur, attack=1.5, release=2.5, cutoff=900, amp=0.12, seed=0, shape="saw"):
    total = dur + release
    out = silence(total)
    rnd = random.Random(seed)
    for m in midis:
        f = mtof(m)
        for d in (-0.0035, 0.0035):
            add(out, osc(f * (1 + d), total, shape, phase=rnd.random()), 0, amp)
    out = lp(out, cutoff)
    return mul(out, env_adsr(total, attack, 0.01, 1.0, release))


def epiano(m, dur=3.0, vel=0.5):
    f = mtof(m)
    n = N(dur)
    out = [0.0] * n
    s = math.sin
    e = math.exp
    for i in range(n):
        tt = i / SR
        idx = 1.6 * vel * e(-tt / 0.35) + 0.1
        mod = s(TAU * f * tt) * idx
        out[i] = (s(TAU * f * tt + mod) * e(-tt / 1.6) + 0.12 * s(TAU * f * 7.0 * tt) * e(-tt / 0.06)) * vel
    return fade(out, 0.002, 0.3)


def piano(m, dur=4.0, vel=0.5):
    f = mtof(m)
    parts = [(k * (1 + 0.0004 * k * k), (1.0 / k ** 1.3), 1.8 / (1 + 0.6 * (k - 1))) for k in range(1, 7)]
    out = modal(f, dur, parts, attack=0.003, seed=m)
    out = [o * vel for o in out]
    hammer = mul(lp(white(0.03, m), 3000), env_ad(0.03, 0.0005, 0.006))
    add(out, hammer, 0, 0.15 * vel)
    return fade(out, 0.001, 0.4)


def bell_note(m, dur=4.0, vel=0.5, partials=BELL):
    return fade([s * vel for s in modal(mtof(m), dur, partials, seed=m)], 0.001, 0.3)


def kick():
    return mix((mul(osc(150, 0.4, f_end=45), env_ad(0.4, 0.002, 0.12)), 0, 1.0), (click(3000, 1, 0.01, 0.002, 7), 0, 0.3))


def tom(f=120):
    return mix((mul(osc(f, 0.5, f_end=f * 0.65), env_ad(0.5, 0.002, 0.15)), 0, 1.0),
               (mul(lp(white(0.2, int(f)), 1500), env_ad(0.2, 0.001, 0.04)), 0, 0.4))


def hat(seed=0, tau=0.03):
    return mul(hp(white(0.12, seed), 6000), env_ad(0.12, 0.0005, tau))


def sub_pulse(f=48, tau=0.12):
    return mul(osc(f, 0.6, f_end=f * 0.8), env_ad(0.6, 0.004, tau))


# --- ambience ------------------------------------------------------------------

def amb_store():
    lo = Loop(12)
    hum = [0.0] * lo.n
    for f, a in ((60, 0.25), (120, 1.0), (240, 0.45), (360, 0.3), (480, 0.12), (600, 0.06)):
        add(hum, lo.osc(f, phase=f * 0.013), 0, a)
    sizzle = bp(softclip(lo.osc(120), 6.0), 2600, 1.2)
    am = lo.lfo(0.25, 0.0, 0.85, 1.0)
    lo.add_full([h * 0.11 * m for h, m in zip(hum, am)])
    lo.add_full(sizzle, 0.012)
    comp = lp(lo.noise(601), 140)
    swell = lo.lfo(1 / 6, 0.2, 0.6, 1.0)
    rattle = bp(lo.noise(602), 420, 3.0)
    ram = lo.lfo(25, 0.0, 0.3, 1.0)
    lo.add_full([c * 0.9 * s for c, s in zip(comp, swell)])
    lo.add_full([r * 0.03 * a * s for r, a, s in zip(rattle, ram, swell)])
    lo.add_full(lo.osc(50), 0.05)
    room = lp(pink(lo.noise(603)), 1500)
    lo.add_full(room, 0.05)
    for j, at in enumerate((3.7, 9.1)):
        lo.place(click(5000, 2, 0.02, 0.002, 610 + j), at, 0.03)
    return lo.finish()


def _rain_layer(lo, seed, density=55, wash=1.0, drops=1.0):
    wn = lo.noise(seed)
    w = lp(hp(wn, 400), 5500)
    swell = lo.lfo(1 / 7, 0.0, 0.75, 1.0)
    out = [x * 0.3 * s * wash for x, s in zip(w, swell)]
    rumble = lp(lo.noise(seed + 1), 120)
    for i in range(lo.n):
        out[i] += rumble[i] * 0.9 * wash
    rnd = random.Random(seed + 2)
    tmp = Loop(lo.L, lo.tail)
    for _ in range(int(density * lo.L)):
        f = rnd.uniform(1500, 5000)
        d = mul(osc(f, 0.012, phase=rnd.random()), env_ad(0.012, 0.0004, 0.0025))
        tmp.place(d, rnd.uniform(0, lo.L), rnd.uniform(0.02, 0.12) * drops)
    for _ in range(int(lo.L / 1.6)):
        f = rnd.uniform(700, 1100)
        d = mul(osc(f, 0.06, f_end=f * 1.8), env_ad(0.06, 0.002, 0.015))
        tmp.place(d, rnd.uniform(0, lo.L), 0.12 * drops)
    for i in range(lo.n):
        out[i] += tmp.buf[i]
    return out


def amb_rain():
    lo = Loop(14)
    lo.add_full(_rain_layer(lo, 620))
    return lo.finish()


def amb_blackout():
    lo = Loop(15)
    room = lp(brown(lo.noise(630)), 180)
    lo.add_full(room, 0.5)
    rain = lp(_rain_layer(lo, 640, density=25, drops=0.5), 700)
    lo.add_full(rain, 0.35)
    wind = lo.svf(lo.noise(650), 2 / 15, 190, 470, 6, "bp")
    wamp = lo.lfo(1 / 7.5, 0.3, 0.0, 1.0)
    lo.add_full([w * a * a * 0.05 for w, a in zip(wind, wamp)])
    for j, (at, dur, f0, f1, fc) in enumerate(((3.2, 0.9, 28, 55, 650), (10.4, 0.7, 40, 22, 850))):
        cr = osc(f0, dur, "saw", f_end=f1, jitter=0.25, seed=660 + j)
        cr = bp(cr, fc, 5)
        cr = mul(cr, env_lin(dur, [(0, 0), (0.1, 0.8), (dur * 0.7, 1.0), (dur, 0)]))
        cr = reverb(cr, 0.4, 0.8, 0.4, 0.8)
        lo.place(cr, at, 0.06)
    drip = mul(osc(1100, 0.07, f_end=1900), env_ad(0.07, 0.002, 0.015))
    for at in (1.1, 6.8, 7.9, 12.6):
        lo.place(reverb(drip, 0.5, 0.82, 0.3, 0.6), at, 0.05)
    return lo.finish()


def amb_road():
    """Out front by Route 9: rain on asphalt, gutter runoff, a far car every few seconds."""
    lo = Loop(16)
    lo.add_full(_rain_layer(lo, 1300, density=40, wash=1.1, drops=0.7))
    runoff = lo.svf(lo.noise(1310), 1 / 8, 500, 900, 2.0, "bp")
    lo.add_full(runoff, 0.06)
    for j, at in enumerate((2.5, 10.5)):
        far = lp(doppler_pass(5.0, 30 + 6 * j, 1320 + j), 1200)
        lo.place(far, at, 0.25)
    return lo.finish()


def amb_whisper():
    """Dread bed: low drone, breathing air, whispers (audio.py fades it in from `dread`)."""
    lo = Loop(18)
    for m, a in ((31, 0.10), (38, 0.05), (43.3, 0.03)):
        lo.add_full(lp(lo.osc(mtof(m), "saw"), 220), a)
    air = lo.svf(lo.noise(1330), 1 / 6, 250, 700, 5, "bp")
    breath = lo.lfo(1 / 4.5, 0.0, 0.0, 1.0)
    lo.add_full([a * b * b * 0.12 for a, b in zip(air, breath)])
    w = whisper()
    for j, at in enumerate((1.3, 6.1, 9.8, 14.4)):
        lo.place(w[::1] if j % 2 == 0 else list(reversed(w)), at, 0.18)
    lo.place(kid_laugh(), 12.0, 0.05)
    lo.buf = reverb(lo.buf, 0.4, 0.88, 0.35, 0.0)[:lo.n]
    return lo.finish()


AMB = {"store": amb_store, "rain": amb_rain, "blackout": amb_blackout, "road": amb_road, "whisper": amb_whisper}
AMB_LEN = {"store": 12, "rain": 14, "blackout": 15, "road": 16, "whisper": 18}


def make_amb(name):
    sig = AMB[name]()
    sig = normalize(sig, 0.8)
    write_wav(OUT / f"amb_{name}.wav", sig)
    return name, AMB_LEN[name]


# --- music ---------------------------------------------------------------------

def mus_menu():
    L = 40
    lo = Loop(L)
    chords = [[45, 48, 52, 57], [41, 45, 48, 52], [48, 52, 55, 60], [40, 43, 47, 52]]
    for j, ch in enumerate(chords):
        lo.place(pad(ch, 10.0, 2.5, 3.0, 700, 0.05, seed=j), j * 10.0)
    drone = lo.osc(mtof(33))
    lo.add_full(drone, 0.05)
    rnd = random.Random(700)
    tones = [[69, 72, 76, 81, 79], [69, 72, 77, 76, 81], [72, 76, 79, 84, 74], [71, 76, 79, 83, 74]]
    t = 0.6
    while t < L - 1.0:
        ci = int(t // 10)
        if rnd.random() < 0.75:
            m = rnd.choice(tones[ci])
            lo.place(piano(m, 4.0, rnd.uniform(0.22, 0.35)), t)
            if rnd.random() < 0.3:
                lo.place(piano(m - 12, 4.0, 0.15), t + 0.02)
        t += rnd.choice((1.25, 2.5, 2.5, 3.75))
    lo.buf = reverb(lo.buf, 0.4, 0.86, 0.35, 0.0)[:lo.n]
    return lo.finish()


def mus_shift():
    L = 48
    lo = Loop(L)
    prog = [[50, 57, 60, 64, 65], [46, 53, 57, 60, 62], [41, 48, 52, 57, 60], [48, 55, 57, 60, 64],
            [50, 57, 60, 64, 65], [43, 50, 53, 58, 62], [46, 53, 57, 60, 65], [45, 52, 55, 57, 62]]
    for j, ch in enumerate(prog):
        at = j * 6.0
        lo.place(pad([m + 12 for m in ch[1:4]], 6.0, 2.0, 2.0, 600, 0.03, seed=10 + j), at)
        lo.place(mul(osc(mtof(ch[0] - 12), 5.5), env_adsr(5.5, 0.08, 0.5, 0.6, 1.5)), at, 0.18)
        for k, m in enumerate(ch[1:]):
            lo.place(epiano(m + 12, 3.0, 0.22), at + 0.07 * k)
        if j % 2 == 1:
            lo.place(epiano(ch[-1] + 19, 2.5, 0.14), at + 3.0)
            lo.place(epiano(ch[-2] + 12, 2.5, 0.12), at + 4.5)
    lo.buf = reverb(lo.buf, 0.35, 0.84, 0.4, 0.0)[:lo.n]
    return lo.finish()


def mus_tension():
    L = 36
    lo = Loop(L)
    for m, a in ((33, 0.12), (34, 0.1), (40, 0.06)):
        d = lp(lo.osc(mtof(m), "saw"), 260)
        lo.add_full(d, a)
    hi = osc(lo.q(1760), 0, n=lo.n, vib=0.009, vib_rate=lo.q(0.37))
    trem = lo.lfo(lo.q(5.5), 0, 0.4, 1.0)
    swell = lo.lfo(1 / 12, 0.6, 0.0, 1.0)
    lo.add_full([h * t * s * 0.02 for h, t, s in zip(hi, trem, swell)])
    wind = lo.svf(lo.noise(720), 1 / 12, 100, 900, 3, "bp")
    wsw = lo.lfo(1 / 9, 0.1, 0.1, 1.0)
    lo.add_full([w * s * 0.07 for w, s in zip(wind, wsw)])
    for j in range(9):
        lo.place(sub_pulse(45, 0.25), j * 4.0, 0.5)
    for at, m in ((9.0, 63), (21.0, 69), (30.0, 62)):
        lo.place(bell_note(m, 4.0, 0.12, METAL), at)
        lo.place(bell_note(m + 6, 4.0, 0.08, METAL), at + 0.4)
    lo.buf = reverb(lo.buf, 0.45, 0.87, 0.35, 0.0)[:lo.n]
    return lo.finish()


def mus_night():
    L = 40
    lo = Loop(L)
    for m, a in ((26, 0.18), (38, 0.08), (45, 0.05)):
        lo.add_full(lo.osc(mtof(m), "saw"), a)
    lo.buf = lo.svf(lo.buf, 1 / 10, 180, 480, 1.5, "lp")
    thump_a = sub_pulse(55, 0.1)
    thump_b = sub_pulse(48, 0.12)
    for j in range(32):
        lo.place(thump_a, j * 1.25, 0.55)
        lo.place(thump_b, j * 1.25 + 0.3, 0.4)
    rnd = random.Random(730)
    for j in range(7):
        m = rnd.choice((62, 63, 68, 69, 74))
        lo.place(bell_note(m - 12, 4.0, 0.1, METAL), rnd.uniform(0, L))
    for j in range(4):
        sw = mul(svf(white(2.5, 740 + j), lambda f: 200 * (10 ** f), 2.0, "bp"), env_lin(2.5, [(0, 0), (2.4, 1), (2.5, 0)]))
        lo.place(sw, j * 10.0 + 7.5, 0.06)
    lo.buf = reverb(lo.buf, 0.4, 0.86, 0.35, 0.0)[:lo.n]
    return lo.finish()


def mus_chase():
    L = 32
    lo = Loop(L)
    step = 0.1
    roots = [38] * 4 + [34] * 4 + [36] * 4 + [33] * 4 + [38, 38, 39, 33]
    pattern = [0, 0, 12, 0, 0, 0, 1, 0, 0, 0, 12, 0, 3, 0, 1, 0]
    triads = {38: [62, 65, 69], 34: [58, 62, 65], 36: [60, 63, 67], 33: [61, 64, 69], 39: [63, 67, 70]}
    cache = {}

    def bass(m):
        if m not in cache:
            s = osc(mtof(m), 0.12, "saw")
            s = add(s, osc(mtof(m) * 0.5, 0.12, "square"), 0, 0.5)
            cache[m] = mul(lp(s, 700, 1.4), env_ad(0.12, 0.002, 0.05))
        return cache[m]

    k, tm, hh, hho = kick(), tom(110), hat(1, 0.02), hat(2, 0.06)
    tom_hi = tom(160)
    for bar in range(20):
        r = roots[bar]
        b0 = bar * 16 * step
        for s in range(16):
            t = b0 + s * step
            lo.place(bass(r + pattern[s]), t, 0.35)
            if s in (0, 8) or (s == 11 and bar % 2 == 1):
                lo.place(k, t, 0.9)
            if s in (4, 12):
                lo.place(tm, t, 0.55)
            if s % 2 == 0:
                lo.place(hh if s % 4 else hho, t, 0.12 if s % 4 else 0.08)
        if bar % 4 == 3:
            for s, f in ((12, tom_hi), (13, tom_hi), (14, tm), (15, tm)):
                lo.place(f, b0 + s * step, 0.45)
        stab = mul(_cluster(triads[r], 0.5, 2200, 0.004, 0.12, bar), env_lin(0.5, [(0, 1), (0.4, 0.5), (0.5, 0)]))
        lo.place(stab, b0, 0.35)
        if bar % 2 == 1:
            lo.place(stab, b0 + 10 * step, 0.2)
    for bar in (14, 18):
        dur = 1.6
        riser = mul(svf(white(dur, 750 + bar), lambda f: 400 * (12 ** f), 2.5, "bp"), env_lin(dur, [(0, 0), (dur, 1)]))
        lo.place(riser, bar * 1.6 + 1.6, 0.15)
    lo.buf = reverb(lo.buf, 0.15, 0.78, 0.4, 0.0)[:lo.n]
    lo.buf = softclip(lo.buf, 1.1)
    return lo.finish()


def mus_ending():
    L = 48
    lo = Loop(L)
    prog = [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [55, 60, 64]), (43, [55, 59, 62]),
            (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62]), (48, [55, 60, 64])]
    melody = {0: [76, None, 74, 72], 1: [72, None, 69, None], 2: [67, None, 72, 74], 3: [74, None, 71, None],
              4: [76, 79, 76, 74], 5: [72, None, 77, 76], 6: [74, None, 71, 74], 7: [72, None, None, None]}
    for j, (root, tri) in enumerate(prog):
        at = j * 6.0
        lo.place(pad(tri, 6.0, 1.5, 2.0, 800, 0.035, seed=30 + j), at)
        arp = [root, root + 7, root + 12, tri[1], tri[2], root + 12, root + 7, tri[0]]
        for k, m in enumerate(arp):
            lo.place(piano(m, 3.0, 0.16 if k else 0.24), at + k * 0.75)
        for k, m in enumerate(melody[j]):
            if m is not None:
                lo.place(piano(m, 3.5, 0.3), at + k * 1.5 + 0.01)
    lo.buf = reverb(lo.buf, 0.38, 0.86, 0.35, 0.0)[:lo.n]
    return lo.finish()


MUSIC = {"menu": (mus_menu, 40), "shift": (mus_shift, 48), "tension": (mus_tension, 36),
         "night": (mus_night, 40), "chase": (mus_chase, 32), "ending": (mus_ending, 48)}


def make_music(name):
    fn, L = MUSIC[name]
    sig = normalize(fn(), 0.89)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "m.wav"
        write_wav(tmp, sig)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-c:a", "libmp3lame",
                        "-b:a", f"{MP3_KBPS}k", "-ar", str(SR), "-ac", "1", str(OUT / f"music_{name}.mp3")], check=True)
    return name, L


# ===========================================================================
# Voice
# ===========================================================================

VOICES = {
    "sam":   dict(voice="Reed (English (US))", rate=165, pitch=0.95, fx="dry"),
    "marla": dict(voice="Flo (English (US))", rate=182, pitch=1.0, fx="phone"),
    "ray":   dict(voice="Grandpa (English (US))", rate=138, pitch=0.9, fx="ray"),
    "gil":   dict(voice="Rocko (English (US))", rate=200, pitch=1.05, fx="dry"),
    "cop":   dict(voice="Eddy (English (US))", rate=170, pitch=0.9, fx="dry"),
    "radio": dict(voice="Shelley (English (US))", rate=180, pitch=1.0, fx="radio"),
    # round 3 speakers (one stable voice each)
    "caller":  dict(voice="Grandpa (English (US))", rate=132, pitch=0.9, fx="radio"),   # the dad on Night Line
    "kid":     dict(voice="Junior", rate=150, pitch=1.12, fx="radio"),                  # the act-3 station
    "karen":   dict(voice="Samantha (English (US))", rate=195, pitch=1.0, fx="dry"),
    "trucker": dict(voice="Ralph", rate=160, pitch=0.95, fx="dry"),
    "teen":    dict(voice="Junior", rate=185, pitch=0.97, fx="dry"),
    "drunk":   dict(voice="Fred", rate=135, pitch=0.93, fx="dry"),
    "nurse":   dict(voice="Kathy", rate=170, pitch=1.0, fx="dry"),
    "trooper": dict(voice="Eddy (English (US))", rate=165, pitch=0.85, fx="dry"),
    "robot":   dict(voice="Fred", rate=190, pitch=1.0, fx="phone"),
}
CUSTOMER_POOL = [
    dict(voice="Sandy (English (US))", rate=180, pitch=1.0, fx="dry"),
    dict(voice="Eddy (English (UK))", rate=175, pitch=0.95, fx="dry"),
    dict(voice="Grandma (English (US))", rate=165, pitch=1.0, fx="dry"),
    dict(voice="Rocko (English (UK))", rate=175, pitch=0.92, fx="dry"),
    dict(voice="Shelley (English (UK))", rate=178, pitch=1.0, fx="dry"),
]
FX_CHAINS = {
    "dry": "highpass=f=70,lowpass=f=8000",
    "phone": "highpass=f=320,lowpass=f=3300,highpass=f=320,lowpass=f=3300,"
             "acompressor=threshold=0.125:ratio=3:attack=5:release=80,asoftclip=type=tanh",
    "radio": "highpass=f=450,lowpass=f=3800,highpass=f=450,"
             "acompressor=threshold=0.1:ratio=4:attack=5:release=80,asoftclip=type=atan",
    "ray": "highpass=f=70,lowpass=f=5200,tremolo=f=5.5:d=0.12",
    "ray_night": "highpass=f=70,lowpass=f=5000,tremolo=f=5.5:d=0.12,"
                 "aecho=0.8:0.55:53|109|167:0.32|0.2|0.12",
}


def voice_for(lid, speaker):
    spk = speaker.lower()
    if spk in VOICES:
        v = dict(VOICES[spk])
    elif spk.startswith("phone_"):
        # anyone heard through the store phone (spam calls, wrong numbers): stable voice, phone EQ
        v = dict(CUSTOMER_POOL[int(hashlib.md5(spk.encode()).hexdigest(), 16) % len(CUSTOMER_POOL)])
        v["fx"] = "phone"
    else:
        # customers & unknown speakers: a stable pick from the pool per speaker+id prefix
        key = spk + ":" + lid
        v = dict(CUSTOMER_POOL[int(hashlib.md5(key.encode()).hexdigest(), 16) % len(CUSTOMER_POOL)])
    if spk == "ray" and (lid.startswith(RAY_NIGHT + ("a3", "act3", "night")) or "_night" in lid or "_a3" in lid):
        v["fx"] = "ray_night"
    return v


def tts_text(text):
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]|\*[^*]*\*", " ", text)
    t = t.replace("—", ", ").replace("–", ", ").replace("--", ", ")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def line_hash(lid, speaker, text, rate):
    v = voice_for(lid, speaker)
    blob = json.dumps([VOICE_VERSION, rate, v, tts_text(text), FX_CHAINS[v["fx"]]], sort_keys=True)
    return hashlib.sha1(blob.encode()).hexdigest()[:16]


def make_line(args):
    lid, speaker, text, rate = args
    v = voice_for(lid, speaker)
    out = OUT / f"line_{lid}.mp3"
    spoken = tts_text(text)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        if spoken:
            (td / "t.txt").write_text(spoken, encoding="utf-8")
            subprocess.run(["say", "-v", v["voice"], "-r", str(v["rate"]), "-f", str(td / "t.txt"),
                            "-o", str(td / "s.wav"), "--file-format=WAVE", "--data-format=LEI16@22050"], check=True)
            p = v["pitch"]
            chain = FX_CHAINS[v["fx"]]
            if abs(p - 1.0) > 1e-3:
                chain = f"asetrate={22050 * p:.0f},aresample=22050,atempo={1 / p:.4f}," + chain
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(td / "s.wav"), "-af", chain,
                            "-ar", "22050", "-ac", "1", "-c:a", "pcm_s16le", str(td / "f.wav")], check=True)
            sig, _sr = read_wav(td / "f.wav")
        else:
            sig = silence(0.6)
        # trim leading/trailing silence
        th = 0.01
        a = next((i for i, s in enumerate(sig) if abs(s) > th), 0)
        b = next((i for i in range(len(sig) - 1, -1, -1) if abs(sig[i]) > th), len(sig) - 1)
        sig = sig[max(0, a - N(0.02)):min(len(sig), b + N(0.12))] or silence(0.3)
        if spoken:
            r = rms(sig)
            g = min(0.14 / max(r, 1e-6), 0.95 / max(peak(sig), 1e-6))
            sig = [s * g for s in sig]
            if v["fx"] in ("phone", "radio"):
                rnd = random.Random(lid)
                hiss = bp([rnd.uniform(-1, 1) for _ in sig], 2000, 0.7)
                crackle = [rnd.uniform(-1, 1) if rnd.random() < 0.0015 else 0.0 for _ in sig]
                amt = 0.012 if v["fx"] == "phone" else 0.03
                sig = [s + h * amt + c * amt * 3 for s, h, c in zip(sig, hiss, crackle)]
        fade(sig, 0.015, 0.04)
        tmp = td / "o.wav"
        write_wav(tmp, sig, 22050)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-c:a", "libmp3lame",
                        "-b:a", f"{rate}k", "-ar", "22050", "-ac", "1", str(out)], check=True)
    return lid, round(len(sig) / 22050, 3)


def load_lines():
    spec = importlib.util.spec_from_file_location("script_lines", HERE / "script_lines.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    lines = []
    seen = set()
    for entry in mod.LINES:
        lid, speaker, text = str(entry[0]), str(entry[1]), str(entry[2])
        if not re.fullmatch(r"[A-Za-z0-9_]+", lid):
            raise SystemExit(f"line id {lid!r}: use letters, digits and _ only")
        if lid in seen:
            raise SystemExit(f"duplicate line id {lid!r}")
        seen.add(lid)
        lines.append((lid, speaker, text))
    return lines


def make_voice(lines, jobs, force=False):
    man_path = OUT / "voice_manifest.json"
    try:
        manifest = json.loads(man_path.read_text())
    except (OSError, ValueError):
        manifest = {}
    rate = VOICE_KBPS
    todo = []
    for lid, spk, text in lines:
        h = line_hash(lid, spk, text, rate)
        ent = manifest.get(lid)
        if force or not ent or ent.get("hash") != h or not (OUT / f"line_{lid}.mp3").exists():
            todo.append((lid, spk, text, rate))
    if todo:
        print(f"voice: generating {len(todo)} of {len(lines)} lines")
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            for (lid, secs), (_l, spk, text, _r) in zip(ex.map(make_line, todo), todo):
                manifest[lid] = {"hash": line_hash(lid, spk, text, rate), "seconds": secs}
    ids = {l for l, _s, _t in lines}
    for f in list(OUT.glob("line_*.wav")) + list(OUT.glob("line_*.mp3")):
        if f.suffix == ".wav" or f.stem[5:] not in ids:
            f.unlink()
    manifest = {l: manifest[l] for l in ids}
    man_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return manifest


# ===========================================================================
# Index + audio.py sound lists
# ===========================================================================

def wav_seconds(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def py_list(name, values, per_line=6):
    if not values:
        return f"{name} = []\n"
    items = [repr(v) for v in values]
    rows = [", ".join(items[i:i + per_line]) for i in range(0, len(items), per_line)]
    return f"{name} = [\n    " + ",\n    ".join(rows) + ",\n]\n"


def write_index(lines, manifest):
    sfx_names = list(SFX)
    sfx_secs = [round(wav_seconds(OUT / f"sfx_{n}.wav"), 3) if (OUT / f"sfx_{n}.wav").exists() else 0 for n in sfx_names]
    music = list(MUSIC)
    amb = list(AMB)
    src = ['"""Generated by make_audio.py - do not edit. Flat lists for the game (agent C)."""\n\n',
           f"AUDIO_LOOP_TAIL = {TAIL}\n\n",
           py_list("SFX_NAMES", sfx_names, 4), "\n",
           py_list("SFX_SECONDS", sfx_secs, 8), "\n",
           py_list("MUSIC_TRACKS", music), "\n",
           "# loop period in seconds (the files are this long plus AUDIO_LOOP_TAIL)\n",
           py_list("MUSIC_SECONDS", [MUSIC[m][1] for m in music]), "\n",
           py_list("AMB_NAMES", amb), "\n",
           py_list("AMB_SECONDS", [AMB_LEN[a] for a in amb]), "\n",
           py_list("LINE_IDS", [l for l, _s, _t in lines], 3), "\n",
           py_list("LINE_SECONDS", [manifest[l]["seconds"] for l, _s, _t in lines], 8), "\n",
           py_list("LINE_SPEAKER", [s for _l, s, _t in lines], 6), "\n",
           py_list("LINE_TEXT", [t for _l, _s, t in lines], 1)]
    (HERE / "audio_index.py").write_text("".join(src))


def sound_entries(pairs, indent="    "):
    return "".join(f'{indent}("{name}", "{path}"),\n' for name, path in pairs)


def update_audio_py(lines):
    path = HERE / "audio.py"
    src = path.read_text()
    sfx = [(n, f"assets/audio/sfx_{n}.wav") for n in SFX]
    blocks = {
        "sfx": sfx,
        "voice": [(f"line_{l}", f"assets/audio/line_{l}.mp3") for l, _s, _t in lines],
    }
    for m in MUSIC:
        blocks[f"music_{m}"] = [(m, f"assets/audio/music_{m}.mp3"), (f"{m}_b", f"assets/audio/music_{m}.mp3")]
    for a in AMB:
        blocks[f"amb_{a}"] = [(a, f"assets/audio/amb_{a}.wav"), (f"{a}_b", f"assets/audio/amb_{a}.wav")]
    for key, pairs in blocks.items():
        pat = re.compile(r"(?P<head>[ \t]*# >>> sounds:" + re.escape(key) + r"\b[^\n]*\n)(?P<body>.*?)(?P<tail>[ \t]*# <<< sounds\n)", re.S)
        matches = list(pat.finditer(src))
        if not matches:
            print(f"warning: audio.py has no '# >>> sounds:{key}' marker")
            continue
        for m in reversed(matches):
            indent = re.match(r"[ \t]*", m.group("head")).group(0)
            src = src[:m.start("body")] + sound_entries(pairs, indent) + src[m.end("body"):]
    path.write_text(src)


# ===========================================================================

def main(argv):
    force = "--force" in argv
    jobs = os.cpu_count() or 4
    parts = [a for a in argv if not a.startswith("-")] or ["sfx", "amb", "music", "voice"]
    OUT.mkdir(parents=True, exist_ok=True)
    work = []
    if "sfx" in parts:
        work += [(make_sfx, n) for n in SFX]
    if "amb" in parts:
        work += [(make_amb, n) for n in AMB]
    if "music" in parts:
        work += [(make_music, n) for n in MUSIC]
    if work:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            futs = [(fn.__name__, n, ex.submit(fn, n)) for fn, n in work]
            for kind, n, f in futs:
                name, secs = f.result()
                print(f"{kind[5:]:6s} {name:20s} {secs:6.2f}s")
    lines = load_lines()
    if "voice" in parts or not (OUT / "voice_manifest.json").exists():
        manifest = make_voice(lines, jobs, force)
    else:
        manifest = json.loads((OUT / "voice_manifest.json").read_text())
        missing = [l for l, _s, _t in lines if l not in manifest]
        if missing:
            manifest = make_voice(lines, jobs, force)
    write_index(lines, manifest)
    update_audio_py(lines)
    total = sum(f.stat().st_size for f in OUT.iterdir() if f.is_file())
    print(f"audio: {len(list(OUT.iterdir()))} files, {total / 1e6:.2f} MB in {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
