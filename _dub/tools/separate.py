"""Split a film soundtrack into dialogue and "music + effects" with an MDX-Net vocal model (ONNX, runs on onnxruntime).

Usage: python -I separate.py <model.onnx> <in_audio> <out_music.wav> [out_voice.wav] [--nfft 7680]
The input can be any file ffmpeg reads; it is resampled to 44.1 kHz stereo. Outputs are 32-bit float WAV, 44.1 kHz.
music = input - dialogue estimate, so nothing but the speech is taken out.

Model used for the AIFU dub: UVR-MDX-NET-Voc_FT.onnx (Ultimate Vocal Remover public models,
github.com/TRvlvr/model_repo, 66,762,490 bytes, sha256 534b2070...e111). Not in git.
The chunks overlap by half and are blended with a Hann window; each chunk also runs with the sign flipped and the two
estimates are averaged ("denoise"), which removes most of the model's own noise.
"""
import subprocess, sys

import numpy as np
import onnxruntime as ort

SR, HOP, DIM_F, DIM_T = 44100, 1024, 3072, 256


def read_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).T.copy()


def write_audio(path, x):
    data = np.ascontiguousarray(x.T.astype("<f4")).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_f32le", path], input=data, check=True)


class MDX:
    def __init__(self, model, n_fft):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 0
        self.sess = ort.InferenceSession(model, opts, providers=["CPUExecutionProvider"])
        self.n_fft = n_fft
        self.n_bins = n_fft // 2 + 1
        self.chunk = HOP * (DIM_T - 1)
        n = np.arange(n_fft)
        self.win = (0.5 - 0.5 * np.cos(2 * np.pi * n / n_fft)).astype(np.float32)   # periodic Hann, as torch

    def stft(self, x):                       # x: [B, 2, chunk] -> [B, 4, DIM_F, DIM_T]
        p = self.n_fft // 2
        x = np.pad(x, ((0, 0), (0, 0), (p, p)), mode="reflect")
        idx = np.arange(DIM_T)[:, None] * HOP + np.arange(self.n_fft)[None, :]
        fr = x[:, :, idx] * self.win          # [B, 2, T, n_fft]
        sp = np.fft.rfft(fr, axis=-1)          # [B, 2, T, bins]
        sp = sp.transpose(0, 1, 3, 2)[:, :, :DIM_F, :]   # [B, 2, F, T]
        out = np.stack([sp.real, sp.imag], axis=2)        # [B, 2, 2, F, T]
        return out.reshape(x.shape[0], 4, DIM_F, DIM_T).astype(np.float32)

    def istft(self, s):                       # s: [B, 4, DIM_F, DIM_T] -> [B, 2, chunk]
        B = s.shape[0]
        s = s.reshape(B, 2, 2, DIM_F, DIM_T)
        sp = np.zeros((B, 2, self.n_bins, DIM_T), dtype=np.complex64)
        sp[:, :, :DIM_F, :] = s[:, :, 0] + 1j * s[:, :, 1]
        fr = np.fft.irfft(sp.transpose(0, 1, 3, 2), n=self.n_fft, axis=-1) * self.win   # [B, 2, T, n_fft]
        total = self.n_fft + HOP * (DIM_T - 1)
        y = np.zeros((B, 2, total), dtype=np.float64)
        env = np.zeros(total, dtype=np.float64)
        for t in range(DIM_T):
            y[:, :, t * HOP:t * HOP + self.n_fft] += fr[:, :, t]
            env[t * HOP:t * HOP + self.n_fft] += self.win ** 2
        p = self.n_fft // 2
        y = y[:, :, p:p + self.chunk] / np.maximum(env[p:p + self.chunk], 1e-8)
        return y.astype(np.float32)

    def run(self, chunks):                    # [B, 2, chunk] -> dialogue estimate, same shape
        spec = self.stft(chunks)
        a = self.sess.run(None, {"input": spec})[0]
        b = self.sess.run(None, {"input": -spec})[0]
        return self.istft((a - b) * 0.5)

    def separate(self, mix, batch=2):
        """mix: [2, n] -> dialogue estimate [2, n]. Half-overlapping chunks, Hann-blended, edges padded."""
        n = mix.shape[1]
        step = self.chunk // 2
        pad_l = self.chunk
        total = pad_l + n + self.chunk + (-(n + self.chunk) % step)
        x = np.zeros((2, total), dtype=np.float32)
        x[:, pad_l:pad_l + n] = mix
        starts = list(range(0, total - self.chunk + 1, step))
        out = np.zeros((2, total), dtype=np.float64)
        wsum = np.zeros(total, dtype=np.float64)
        w = np.hanning(self.chunk + 2)[1:-1]
        for i in range(0, len(starts), batch):
            group = starts[i:i + batch]
            est = self.run(np.stack([x[:, s:s + self.chunk] for s in group]))
            for s, e in zip(group, est):
                out[:, s:s + self.chunk] += e * w
                wsum[s:s + self.chunk] += w
        out /= np.maximum(wsum, 1e-8)
        return out[:, pad_l:pad_l + n].astype(np.float32)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n_fft = int(sys.argv[sys.argv.index("--nfft") + 1]) if "--nfft" in sys.argv else 7680
    if "--nfft" in sys.argv:
        args.remove(str(n_fft))
    model, src, out_music = args[0], args[1], args[2]
    out_voice = args[3] if len(args) > 3 else None
    mix = read_audio(src)
    voice = MDX(model, n_fft).separate(mix)
    write_audio(out_music, mix - voice)
    if out_voice:
        write_audio(out_voice, voice)
    rms = lambda a: 20 * np.log10(np.sqrt(np.mean(a.astype(np.float64) ** 2)) + 1e-12)
    print(f"{src}: {mix.shape[1] / SR:.1f}s mix {rms(mix):.1f} dB, voice {rms(voice):.1f} dB, music {rms(mix - voice):.1f} dB")


if __name__ == "__main__":
    main()
