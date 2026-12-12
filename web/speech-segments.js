/** Incremental, bounded sentence segmentation for low-latency conversational speech. */
export class SpeechSegments {
  constructor(limit = 320) { this.limit = limit; this.buffer = ''; }
  push(delta) {
    this.buffer += delta;
    const parts = [];
    while (this.buffer.trim()) {
      const matches = [...this.buffer.matchAll(/[.!?]+["'”’)]*(?=\s)/g)];
      let cut = 0;
      for (const match of matches) {
        const end = match.index + match[0].length;
        if (end > this.limit) break;
        const prefix = this.buffer.slice(0, end);
        if (/\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|[A-Z])\.$/i.test(prefix)) continue;
        cut = end; break;
      }
      if (!cut && this.buffer.length > this.limit) {
        cut = this.buffer.lastIndexOf(' ', this.limit);
        if (cut < this.limit / 2) cut = this.limit;
        // Never split a UTF-16 surrogate pair.
        if (/[\uD800-\uDBFF]/.test(this.buffer[cut - 1])) cut--;
      }
      if (!cut) break;
      const text = this.buffer.slice(0, cut).trim();
      this.buffer = this.buffer.slice(cut).trimStart();
      if (text) parts.push(text);
    }
    return parts;
  }
  finish() {
    const parts = this.push(' ');
    if (this.buffer.trim()) parts.push(this.buffer.trim());
    this.buffer = '';
    return parts;
  }
}

/** One ordered speech worker per conversation. No unhandled rejection or overlap. */
export class SpeechQueue {
  constructor(play, isCurrent) {
    this.play = play; this.isCurrent = isCurrent; this.segments = new SpeechSegments();
    this.tail = Promise.resolve(); this.error = null; this.closed = false;
  }
  enqueue(parts) {
    for (const text of parts) {
      this.tail = this.tail.then(async () => {
        if (!this.closed && !this.error && this.isCurrent()) {
          try { await this.play(text); } catch (e) { this.error = e; }
        }
      });
    }
  }
  push(delta) { if (!this.closed) this.enqueue(this.segments.push(delta)); }
  async finish() { if (!this.closed) this.enqueue(this.segments.finish()); await this.tail; if (this.error) throw this.error; }
  cancel() { this.closed = true; }
}
