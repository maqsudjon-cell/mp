// Records the microphone as raw PCM blocks with the audio-clock time of each block's first sample.
class RecTap extends AudioWorkletProcessor {
  constructor() {
    super();
    this.on = false;
    this.buf = new Float32Array(4096);
    this.n = 0;
    this.bt = 0;
    this.pk = 0;
    this.lvlN = 0;
    this.lvlPk = 0;
    this.port.onmessage = (e) => {
      if (e.data === "start") {
        this.on = true;
        this.n = 0;
        this.pk = 0;
      } else if (e.data === "stop") {
        this.flush();
        this.on = false;
        this.port.postMessage({ type: "stopped" });
      }
    };
  }

  flush() {
    if (this.n > 0) {
      const out = this.buf.slice(0, this.n);
      this.port.postMessage({ type: "data", buf: out, t: this.bt, pk: this.pk }, [out.buffer]);
      this.n = 0;
      this.pk = 0;
    }
  }

  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    let pk = 0;
    for (let i = 0; i < ch.length; i++) {
      const v = ch[i] < 0 ? -ch[i] : ch[i];
      if (v > pk) pk = v;
    }
    if (this.on) {
      if (this.n + ch.length > this.buf.length) this.flush();
      if (this.n === 0) this.bt = currentTime;
      this.buf.set(ch, this.n);
      this.n += ch.length;
      if (pk > this.pk) this.pk = pk;
      if (this.n >= this.buf.length) this.flush();
    } else {
      if (pk > this.lvlPk) this.lvlPk = pk;
      if (++this.lvlN >= 16) {
        this.port.postMessage({ type: "lvl", pk: this.lvlPk });
        this.lvlN = 0;
        this.lvlPk = 0;
      }
    }
    return true;
  }
}

registerProcessor("rec-tap", RecTap);
