#!/usr/bin/env python3
"""Synthesises the battle sound effects into Sounds/*.ogg (needs ffmpeg on PATH, no other packages).

Run from anywhere:  python3 scripts/make_sounds.py
"""
import math
import os
import random
import struct
import subprocess
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Sounds")
SR = 44100
TAU = 2 * math.pi


def buf(seconds):
    return [0.0] * int(SR * seconds)


def mix(dst, src, at=0.0, gain=1.0):
    o = int(at * SR)
    for i, v in enumerate(src):
        if 0 <= o + i < len(dst):
            dst[o + i] += v * gain


def env(n, attack=0.004, decay=0.1, curve=3.0):
    """fast attack, exponential-ish decay; n samples"""
    a = max(1, int(attack * SR))
    out = []
    for i in range(n):
        if i < a:
            out.append(i / a)
        else:
            out.append(max(0.0, 1 - (i - a) / max(1, n - a)) ** curve)
    return out


def tone(freq, dur, wave_="sine", sweep=None, vib=0.0, harmonics=None):
    """freq may sweep to `sweep` exponentially over dur"""
    n = int(dur * SR)
    out, ph = [], 0.0
    for i in range(n):
        f = freq if sweep is None else freq * (sweep / freq) ** (i / n)
        if vib:
            f *= 1 + vib * math.sin(TAU * 6 * i / SR)
        ph += TAU * f / SR
        if wave_ == "sine":
            v = math.sin(ph)
        elif wave_ == "saw":
            v = ((ph / TAU) % 1) * 2 - 1
        elif wave_ == "square":
            v = 1.0 if math.sin(ph) >= 0 else -1.0
        elif wave_ == "bell":
            v = sum(a * math.sin(ph * m) for m, a in (harmonics or ((1, 1), (2.76, .5), (5.4, .3), (8.93, .15))))
        else:
            v = 0.0
        out.append(v)
    return out


def noise(dur, seed=1):
    r = random.Random(seed)
    return [r.uniform(-1, 1) for _ in range(int(dur * SR))]


def lowpass(x, cutoff):
    a = 1 - math.exp(-TAU * cutoff / SR)
    y, out = 0.0, []
    for v in x:
        y += a * (v - y)
        out.append(y)
    return out


def highpass(x, cutoff):
    lp = lowpass(x, cutoff)
    return [v - l for v, l in zip(x, lp)]


def apply(x, e):
    return [v * k for v, k in zip(x, e)]


def norm(x, peak=0.85):
    m = max(abs(v) for v in x) or 1
    return [v * peak / m for v in x]


def fade_edges(x, ms=4):
    n = int(ms / 1000 * SR)
    for i in range(min(n, len(x))):
        k = i / n
        x[i] *= k
        x[-1 - i] *= k
    return x


# ---------------------------------------------------------------------------
def swing(v=1):
    # whoosh: noise whose brightness rises then falls
    n = int((0.30 + 0.03 * v) * SR)
    r = random.Random(3 + v)
    out, y = [], 0.0
    for i in range(n):
        p = i / n
        cutoff = 300 + 3800 * math.sin(math.pi * p)
        a = 1 - math.exp(-TAU * cutoff / SR)
        y += a * (r.uniform(-1, 1) - y)
        out.append(y * math.sin(math.pi * p) ** 1.5)
    return out


def hit(v=1):
    n = 0.22
    body = apply(tone(150 * (1 + 0.14 * (v - 2)), n, sweep=48), env(int(n * SR), 0.002, n, 3))
    click = apply(highpass(noise(0.05, 5 + v), 1500 + 300 * v), env(int(0.05 * SR), 0.001, 0.05, 3))
    out = buf(n)
    mix(out, body, 0, 1.0)
    mix(out, click, 0, 0.5)
    return out


def crit():
    out = buf(0.55)
    mix(out, apply(tone(120, 0.4, sweep=35), env(int(.4 * SR), .002, .4, 2.5)), 0, 1.1)
    mix(out, apply(highpass(noise(0.12, 7), 900), env(int(.12 * SR), .001, .12, 2)), 0, 0.6)
    ring = apply(tone(620, 0.5, "bell"), env(int(.5 * SR), .002, .5, 3))
    mix(out, ring, 0.0, 0.35)
    return out


def shield():
    out = buf(0.5)
    mix(out, apply(tone(1318, 0.45, "bell", harmonics=((1, 1), (2.0, .6), (3.01, .35), (4.2, .2))), env(int(.45 * SR), .002, .45, 2.5)), 0, 0.7)
    mix(out, apply(tone(1975, 0.3, "bell"), env(int(.3 * SR), .002, .3, 3)), 0.03, 0.35)
    mix(out, apply(highpass(noise(0.08, 9), 4000), env(int(.08 * SR), .001, .08, 2)), 0, 0.3)
    return out


def death(v=1):
    out = buf(0.55)
    d = apply(tone(300 - 60 * (v - 1), 0.5, "saw", sweep=55), env(int(.5 * SR), .005, .5, 1.6))
    out_d = lowpass(d, 900)
    mix(out, out_d, 0, 0.9)
    mix(out, apply(lowpass(noise(0.35, 11), 700), env(int(.35 * SR), .005, .35, 2)), 0, 0.5)
    return out


def summon():
    out = buf(0.4)
    for k, f in enumerate((392, 523, 659)):
        mix(out, apply(tone(f, 0.18, "sine"), env(int(.18 * SR), .004, .18, 2)), k * 0.07, 0.6)
    mix(out, apply(tone(1046, 0.2, "sine"), env(int(.2 * SR), .004, .2, 3)), 0.21, 0.35)
    return out


def arpeggio(notes, step, length, wave_="square", gain=0.45):
    out = buf(step * len(notes) + length)
    for k, f in enumerate(notes):
        t = apply(lowpass(tone(f, length, wave_), 2600), env(int(length * SR), .006, length, 1.6))
        mix(out, t, k * step, gain)
    return out


def win():
    out = arpeggio([523.25, 659.25, 783.99, 1046.5], 0.13, 0.45)
    last = apply(lowpass(tone(1046.5, 0.7, "saw", vib=0.004), 3000), env(int(.7 * SR), .01, .7, 1.4))
    mix(out, last, 0.39, 0.35)
    mix(out, apply(tone(523.25, 0.9, "sine"), env(int(.9 * SR), .01, .9, 1.5)), 0.39, 0.35)
    return out


def lose():
    out = arpeggio([392.0, 311.13, 261.63, 196.0], 0.2, 0.5, "saw", 0.4)
    return out


def coin():
    out = buf(0.3)
    mix(out, apply(tone(1760, 0.2, "bell", harmonics=((1, 1), (2.4, .5), (4.1, .25))), env(int(.2 * SR), .001, .2, 3)), 0, 0.6)
    mix(out, apply(tone(2349, 0.25, "bell", harmonics=((1, 1), (2.4, .5), (4.1, .25))), env(int(.25 * SR), .001, .25, 3)), 0.07, 0.6)
    return out


def click():
    out = apply(highpass(noise(0.04, 13), 1800), env(int(.04 * SR), .001, .04, 3))
    mix(out, apply(tone(900, 0.04), env(int(.04 * SR), .001, .04, 3)), 0, 0.4)
    return out


def start():
    # two war-drum hits then a rising horn swell
    out = buf(0.9)
    for t in (0.0, 0.22):
        mix(out, apply(tone(95, 0.3, sweep=45), env(int(.3 * SR), .002, .3, 2.4)), t, 1.0)
        mix(out, apply(lowpass(noise(0.1, int(t * 100) + 3), 600), env(int(.1 * SR), .001, .1, 2)), t, 0.5)
    horn = apply(lowpass(tone(220, 0.5, "saw", sweep=330), 1400), env(int(.5 * SR), .12, .5, 0.8))
    mix(out, horn, 0.42, 0.4)
    return out


# name -> (generator, variants, target loudness). Variants are numbered _1.._n so the game can pick one at random
# and a long fight does not repeat the exact same sample.
SOUNDS = {"swing": (swing, 2, 0.12), "hit": (hit, 3, 0.16), "crit": (crit, 1, 0.18), "shield": (shield, 1, 0.11),
          "death": (death, 2, 0.16), "summon": (summon, 1, 0.11), "win": (win, 1, 0.12), "lose": (lose, 1, 0.12),
          "coin": (coin, 1, 0.11), "click": (click, 1, 0.08), "start": (start, 1, 0.15)}


def level(x, rms_target):
    """bring every effect to a similar perceived loudness, then soft-clip any peaks"""
    rms = math.sqrt(sum(v * v for v in x) / len(x)) or 1
    g = rms_target / rms
    return [math.tanh(v * g * 1.2) / 1.2 * 1.05 for v in x]


def write_ogg(name, samples):
    samples = fade_edges(samples)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, name + ".wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32000)) for v in samples))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4",
                        os.path.join(OUT, name + ".ogg")], check=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):          # drop files from earlier versions of this script
        if old.endswith(".ogg") and old != "coin.ogg":
            os.remove(os.path.join(OUT, old))
    for name, (fn, variants, target) in SOUNDS.items():
        for v in range(1, variants + 1):
            samples = fn(v) if variants > 1 else fn()
            fname = "%s_%d" % (name, v) if variants > 1 else name
            write_ogg(fname, level(samples, target))
            print("wrote Sounds/%s.ogg" % fname)


if __name__ == "__main__":
    main()
