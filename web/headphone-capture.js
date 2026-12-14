// Dedicated audio thread. Before an interruption only a 600 ms ring exists.
// No audio leaves the processor until the speech gate explicitly arms it.
class HeadphoneCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ring = new Int16Array(Math.round(sampleRate * .6));
    this.index = 0;
    this.count = 0;
    this.live = false;
    this.closed = false;
    this.port.onmessage = ({data}) => {
      if (this.closed) return;
      if (data === 'start' && !this.live) {
        const first = this.count === this.ring.length ? this.index : 0;
        const prefix = new Int16Array(this.count);
        prefix.set(this.ring.subarray(first, this.count));
        if (first) prefix.set(this.ring.subarray(0, first), this.count - first);
        this.port.postMessage(prefix, [prefix.buffer]);
        this.ring.fill(0);
        this.live = true;
        this.index = 0;
      } else if (data === 'discard') {
        this.ring.fill(0);
        this.closed = true;
      }
    };
  }

  process(inputs) {
    if (this.closed) return false;
    const input = inputs[0]?.[0];
    if (!input) return true;
    for (let i = 0; i < input.length; i++) {
      this.ring[this.index++] = Math.max(-32768, Math.min(32767, input[i] * 32768));
      if (this.live) {
        if (this.index >= sampleRate / 25) {
          const block = this.ring.slice(0, this.index);
          this.port.postMessage(block, [block.buffer]);
          this.index = 0;
        }
      } else {
        if (this.index === this.ring.length) this.index = 0;
        if (this.count < this.ring.length) this.count++;
      }
    }
    return true;
  }
}
registerProcessor('headphone-capture', HeadphoneCapture);
