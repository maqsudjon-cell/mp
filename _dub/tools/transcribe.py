import sys, json, wave
import numpy as np
from faster_whisper import WhisperModel

def load(p):
    with wave.open(p, 'rb') as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

model = WhisperModel("small.en", device="cpu", compute_type="int8")
for path in sys.argv[1:]:
    segs, info = model.transcribe(load(path), language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    out = []
    for s in segs:
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "words": [{"s": round(w.start, 2), "e": round(w.end, 2), "w": w.word} for w in (s.words or [])]})
    with open(path.rsplit('.', 1)[0] + '.json', 'w') as f:
        json.dump(out, f, indent=1)
    print(path.rsplit('/', 1)[-1], len(out), "segments")
