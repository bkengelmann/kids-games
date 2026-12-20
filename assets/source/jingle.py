"""Synthesize the intro jingle, timed to the Blender animation (30 fps, 120 frames = 4 s)."""
import numpy as np, wave, sys

SR = 44100
DUR = 4.0
out = np.zeros(int(SR * DUR))


def env(n, a=0.005, r=0.25):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / r)
    return e


def add(t0, sig, gain=1.0):
    i = int(t0 * SR)
    j = min(len(out), i + len(sig))
    out[i:j] += sig[: j - i] * gain


def tone(freq, dur, kind='tri', r=0.2, glide=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (glide ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    if kind == 'sine':
        w = np.sin(ph)
    else:
        w = 2 / np.pi * np.arcsin(np.sin(ph))
    return w * env(n, r=r)


def boing(t0, f):
    add(t0, tone(f * 0.7, 0.22, 'sine', 0.09, glide=2.2), 0.5)
    add(t0 + 0.01, tone(f, 0.18, 'tri', 0.07), 0.25)


def pop(t0, f):
    add(t0, tone(f, 0.12, 'sine', 0.05, glide=1.8), 0.35)


# bee buzz while flying in (0 - 2.5 s)
n = int(2.5 * SR)
t = np.arange(n) / SR
buzz = np.sign(np.sin(2 * np.pi * (190 + 25 * np.sin(2 * np.pi * 5 * t)) * t)) * 0.5
buzz = np.convolve(buzz, np.ones(30) / 30, mode='same')
buzz *= np.minimum(1, t / 0.4) * np.clip((2.5 - t) / 0.6, 0, 1) * 0.10
add(0.0, buzz)

# big letters land: frames 20,25,30,35,40 -> C major arpeggio boings
for k, fr in enumerate((20, 25, 30, 35, 40)):
    boing(fr / 30, [262, 330, 392, 523, 659][k])
# small letters pop: frames 46..58
for k, fr in enumerate((46, 49, 52, 55, 58)):
    pop(fr / 30, [784, 880, 988, 1047, 1175][k])
# star swoosh + sparkle chord at frame ~70
nn = int(0.5 * SR)
noise = np.random.default_rng(1).standard_normal(nn)
noise = np.convolve(noise, np.ones(8) / 8, mode='same') * np.linspace(0, 1, nn) ** 2 * 0.12
add(56 / 30, noise)
for k, f in enumerate((1047, 1319, 1568, 2093)):
    add(70 / 30 + k * 0.06, tone(f, 0.9, 'sine', 0.35), 0.18)
# final "ta-da" chord
for f in (523, 659, 784, 1047):
    add(76 / 30, tone(f, 1.6, 'tri', 0.6), 0.12)

out /= max(1e-6, np.abs(out).max()) / 0.85
fade = np.clip((DUR - np.arange(len(out)) / SR) / 0.3, 0, 1)
out *= fade
pcm = (out * 32767).astype('<i2')
with wave.open(sys.argv[1] if len(sys.argv) > 1 else '/tmp/jingle.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('ok')
