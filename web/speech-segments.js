/** Incremental, bounded sentence segmentation for low-latency conversational speech. */
export class SpeechSegments {
  constructor(limit = 320, phrases = false) { this.phrases = phrases; this.limit = limit; this.buffer = ''; }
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
      if (this.phrases) {
        // Begin a complete opening clause as the model streams the rest.
        const edge = /[,;](?=\s+(?:and|but|so|then|while|because)\s)/ig;
        for (const match of this.buffer.matchAll(edge)) {
          if (match.index < 25) continue;
          if (match.index < (cut || this.limit)) cut = match.index + 1;
          break;
        }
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

/**
 * Prepare at most one sentence ahead. Synthesis stays serial, even during a
 * burst of tokens. Playback never overlaps or resumes after an interruption.
 */
export class SpeechQueue {
  constructor(play, isCurrent, prepare = null, phrases = false) {
    this.play = play;
    this.isCurrent = isCurrent;
    this.prepare = prepare;
    this.segments = new SpeechSegments(320, phrases);
    this.pending = [];
    this.first = true;
    this.tail = Promise.resolve();
    this.closed = false;
    this.error = null;
  }

  active() { return !this.closed && !this.error && this.isCurrent(); }

  prime() {
    const next = this.pending[0];
    if (!next || next.ready || !this.active() || !this.prepare) return;
    next.ready = Promise.resolve().then(() => {
      if (this.active()) return this.prepare(next.text);
    }).catch(error => { if (this.active()) this.error = error; });
  }

  enqueue(parts) {
    for (const text of parts) {
      const part = {text};
      this.pending.push(part);
      this.prime();
      this.tail = this.tail.then(async () => {
        if (!this.active()) return;
        const audio = this.prepare ? await part.ready : text;
        if (!this.active()) return;
        this.pending.shift();
        try {
          // Prime the next clip before starting playback. Only the opening
          // clip can borrow a little time to avoid a mid-sentence stall.
          this.prime();
          const next = this.first ? this.pending[0] : null;
          this.first = false;
          await this.play(audio, next);
        } catch (error) {
          if (!this.closed) this.error = error;
        }
      });
    }
  }

  push(delta) { if (!this.closed) this.enqueue(this.segments.push(delta)); }
  async finish() {
    if (!this.closed) this.enqueue(this.segments.finish());
    await this.tail;
    if (this.error) throw this.error;
  }
  cancel() { this.closed = true; this.pending.length = 0; }
}

// Start only one sentence ahead. The next request can use the GPU as soon as
// the previous response is complete, while its audio is still playing.
export function streamingSpeechQueue(request,play,isCurrent) {
  const controller=new AbortController();
  let available=Promise.resolve();
  const queue=new SpeechQueue(async part=>{
    try {
      await play(part.response,controller.signal,part.release);
    } catch(error) {
      controller.abort();
      throw error;
    } finally {
      part.release();
    }
  },isCurrent,async text=>{
    await available;
    if(!queue.active()||controller.signal.aborted)return;
    let release;
    available=new Promise(resolve=>{release=resolve});
    const response=await request(text,controller.signal);
    return {response,release};
  });
  return {
    push(delta){queue.push(delta)},
    cancel(){queue.cancel();controller.abort()},
    async finish(){
      try{await queue.finish()}finally{controller.abort()}
    }
  };
}
