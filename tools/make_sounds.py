"""Generate the MM8BDM Access sound cues (16-bit mono WAV, 22050 Hz).

Run:  python tools/make_sounds.py
Writes into accessibility/sounds/.
"""
import math
import os
import struct

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'accessibility', 'sounds')


def tone(freq, ms, vol=0.6, shape='sine'):
    n = int(SR * ms / 1000)
    out = []
    for i in range(n):
        t = i / SR
        if shape == 'square':
            v = 1.0 if (t * freq) % 1.0 < 0.5 else -1.0
        elif shape == 'thud':
            v = math.sin(2 * math.pi * freq * t) * math.exp(-6.0 * i / n)
        else:
            v = math.sin(2 * math.pi * freq * t)
        env = min(1.0, i / 80.0) * min(1.0, (n - i) / 160.0)
        out.append(v * vol * env)
    return out


def silence(ms):
    return [0.0] * int(SR * ms / 1000)


def glide(f0, f1, ms, vol=0.5):
    n = int(SR * ms / 1000)
    out = []
    ph = 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / max(1, n - 1)
        ph += 2 * math.pi * f / SR
        env = min(1.0, i / 100.0) * min(1.0, (n - i) / 250.0)
        out.append(math.sin(ph) * vol * env)
    return out


def save(name, samples):
    data = b''.join(struct.pack('<h', int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
    path = os.path.join(OUT, name)
    with open(path, 'wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 36 + len(data)) + b'WAVEfmt ')
        f.write(struct.pack('<IHHIIHH', 16, 1, 1, SR, SR * 2, 2, 16))
        f.write(b'data' + struct.pack('<I', len(data)) + data)
    print('wrote', path)


def main():
    os.makedirs(OUT, exist_ok=True)
    # ready: two rising notes
    save('mmacc_ready.wav', tone(660, 90, 0.5) + silence(40) + tone(990, 140, 0.5))
    # hit: low thud
    save('mmacc_hit.wav', tone(140, 110, 0.8, 'thud'))
    # low health: repeating two-tone alarm
    a = tone(880, 110, 0.55, 'square') + tone(660, 110, 0.55, 'square')
    save('mmacc_low.wav', a + a + a)
    # death: falling glide
    save('mmacc_death.wav', glide(420, 90, 650, 0.6))
    # respawn: rising three-note arpeggio
    save('mmacc_respawn.wav', glide(330, 500, 140, 0.5) + glide(500, 660, 140, 0.5) + glide(660, 990, 220, 0.5))
    # weapon switch: short high click pair
    save('mmacc_switch.wav', tone(1250, 35, 0.5, 'square') + silence(25) + tone(900, 45, 0.5, 'square'))


if __name__ == '__main__':
    main()
