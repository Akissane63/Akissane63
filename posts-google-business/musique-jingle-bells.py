import numpy as np, wave, sys

SR = 44100
TOTAL = float(sys.argv[2]) if len(sys.argv) > 2 else 29.5
INTRO_BEATS = 2
MEL = [  # (note, beats) in C major — refrain de Jingle Bells (domaine public)
 ('E5',1),('E5',1),('E5',2), ('E5',1),('E5',1),('E5',2), ('E5',1),('G5',1),('C5',1.5),('D5',.5), ('E5',4),
 ('F5',1),('F5',1),('F5',1.5),('F5',.5), ('F5',1),('E5',1),('E5',1),('E5',.5),('E5',.5), ('E5',1),('D5',1),('D5',1),('E5',1), ('D5',2),('G5',2),
 ('E5',1),('E5',1),('E5',2), ('E5',1),('E5',1),('E5',2), ('E5',1),('G5',1),('C5',1.5),('D5',.5), ('E5',4),
 ('F5',1),('F5',1),('F5',1.5),('F5',.5), ('F5',1),('E5',1),('E5',1),('E5',.5),('E5',.5), ('G5',1),('G5',1),('F5',1),('D5',1), ('C5',4),
]
CHORDS = ['C','C','C','C','F','C','D7','G7','C','C','C','C','F','C','G7','C']
CH = {'C':['C3','G3',['C4','E4','G4']], 'F':['F2','C3',['F3','A3','C4']],
      'D7':['D3','A3',['F#3','A3','C4']], 'G7':['G2','D3',['F3','B3','D4']]}
NOTES = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def freq(n):
    name, octv = n[:-1], int(n[-1])
    return 440 * 2 ** ((NOTES[name] + 12 * (octv + 1) - 69) / 12)

beats_total = INTRO_BEATS + sum(b for _, b in MEL) + 2
BEAT = (TOTAL - 0.3) / beats_total
out = np.zeros(int(SR * (TOTAL + 1)))

def add(sig, t):
    i = int(t * SR); out[i:i + len(sig)] += sig[:len(out) - i]

def bell(f, dur=1.6, amp=0.3):
    t = np.arange(int(SR * dur)) / SR
    s = np.zeros_like(t)
    for ratio, a, dec in [(1, 1, 3.0), (2, .45, 4.5), (3, .22, 6), (4.2, .12, 8), (5.4, .06, 10)]:
        s += a * np.sin(2 * np.pi * f * ratio * t) * np.exp(-dec * t)
    att = np.minimum(1, t / 0.003)
    return amp * s * att

def bass(f, dur, amp=0.22):
    t = np.arange(int(SR * dur)) / SR
    s = np.sin(2*np.pi*f*t) + .3*np.sin(4*np.pi*f*t)
    return amp * s * np.exp(-2.2 * t) * np.minimum(1, t / 0.01)

rng = np.random.default_rng(7)
def jingle(amp=0.05):
    n = int(SR * 0.12); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    hp = np.diff(np.concatenate([[0], noise]))  # crude high-pass
    ring = sum(np.sin(2*np.pi*f*t) for f in (5200, 6700, 8100)) / 3
    return amp * (0.6 * hp + 0.6 * ring) * np.exp(-28 * t)

t0 = INTRO_BEATS * BEAT
# sleigh bells every half beat throughout (intro included)
k = 0
while k * BEAT / 2 < TOTAL - 0.5:
    add(jingle(0.06 if k % 2 == 0 else 0.035), k * BEAT / 2); k += 1
# melody
t = t0
for n, b in MEL:
    add(bell(freq(n), amp=0.32), t); t += b * BEAT
# accompaniment: bass on 1 & 3, soft chord bells on 2 & 4
for bar, c in enumerate(CHORDS):
    root, fifth, triad = CH[c]; tb = t0 + bar * 4 * BEAT
    add(bass(freq(root), 2 * BEAT), tb); add(bass(freq(fifth), 2 * BEAT), tb + 2 * BEAT)
    for off in (1, 3):
        for nn in triad: add(bell(freq(nn), dur=0.8, amp=0.06), tb + off * BEAT)
# final sparkle
for i, nn in enumerate(['C5', 'E5', 'G5', 'C6']):
    add(bell(freq(nn), dur=2.5, amp=0.12), t + i * 0.08)

out = out[:int(SR * TOTAL)]
fade = int(SR * 1.2); out[-fade:] *= np.linspace(1, 0, fade)
out = out / np.max(np.abs(out)) * 0.89
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('beat', round(BEAT, 3), 'bpm', round(60 / BEAT))
