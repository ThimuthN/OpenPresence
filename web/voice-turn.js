/** Half-duplex microphone endpoint detection; no recording or network side effects. */
export class VoiceTurn {
  constructor(start, {threshold=.025, minSpeech=120, silence=750, initialTimeout=15000, maxTurn=45000, interrupted=false}={}) {
    Object.assign(this,{start,threshold,minSpeech,silence,initialTimeout,maxTurn});
    // An interruption already passed the live speech gate. Its first words
    // are in the delayed stream even if the user stops speaking immediately.
    this.speechStart=null;this.lastSpeech=interrupted?start:null;this.detected=interrupted;
  }
  observe(rms, now) {
    if (now-this.start>=this.maxTurn) return this.detected?'complete':'timeout';
    if (Number.isFinite(rms)&&rms>=this.threshold) {
      if(this.speechStart===null)this.speechStart=now;
      if(now-this.speechStart>=this.minSpeech)this.detected=true;
      this.lastSpeech=now;
    } else if(!this.detected) this.speechStart=null;
    if(this.detected)return now-this.lastSpeech>=this.silence?'complete':'speech';
    return now-this.start>=this.initialTimeout?'timeout':'waiting';
  }
}

/** Conservative amplitude gate for explicitly opted-in headphone mode.
 * Not a speech classifier or acoustic echo canceller. Sampling gaps reset it.
 */
export class SpeechInterrupt {
  static headphones() {
    const normal=new SpeechInterrupt({minSpeech:200,quietGap:90});
    // A short, clear word can end before the slower gate opens. Demand
    // consecutive louder samples and never accumulate across a pause.
    const strong=new SpeechInterrupt({threshold:.075,minSpeech:120,maxGap:45});
    return {
      get last(){return normal.last;},
      reset(){normal.reset();strong.reset();},
      observe(rms,now){
        const sustained=normal.observe(rms,now);
        return strong.observe(rms,now)||sustained;
      }
    };
  }
  constructor({threshold=.045, minSpeech=240, maxGap=100, quietGap=0}={}) {
    Object.assign(this,{threshold,minSpeech,maxGap,quietGap});
    this.reset();
  }
  reset(){
    this.last=null;
    this.voiced=0;
    this.above=false;
  }
  observe(rms, now) {
    if(!Number.isFinite(now)||!Number.isFinite(rms)){this.reset();return false;}
    const gap=now-this.last;
    if(gap<0||gap>this.maxGap)this.reset();
    if(rms<this.threshold){
      if(this.last===null||gap>=this.quietGap)this.reset();
      this.above=false;
      return false;
    }
    // A short dip between syllables can preserve the accumulated evidence,
    // but neither silence nor isolated spikes count as sustained speech.
    if(this.above)this.voiced+=gap;
    else if(gap>this.quietGap)this.voiced=0;
    this.last=now;
    this.above=true;
    return this.voiced>=this.minSpeech;
  }
}

// Match only the entire utterance in hands-free mode. Dictation remains literal.
export function isVoiceStop(text) {
  const words=text.toLowerCase().replace(/[.,!?]/g,' ').trim().replace(/\s+/g,' ');
  return /^(?:(?:can|could|would) you )?(?:please )?(?:stop(?: listening| talking| speaking| voice mode)?|end voice mode|pause(?: for a (?:moment|second|minute))?)(?: please)?$/.test(words);
}

// Start local recognition while the end-of-turn timer is still running.
// The transcript is never published early. Resuming speech invalidates it.
// Only WebM has a supported incremental container here. Other formats,
// manual stops and missed previews use the finalized recording. For a delayed
// stream a live PCM snapshot can reach recognition before the encoder catches up.
export class PauseTranscript {
  constructor(recognize) {
    this.recognize = recognize;
    this.remaining = 3;
    this.pending = null;
    this.boundary = null;
  }
  observe(turn, now, parts, type, snapshot=null) {
    if (turn.lastSpeech !== this.boundary) {
      this.boundary = turn.lastSpeech;
      this.candidate = null;
    }
    // A longer question may exhaust three attempts on natural pauses.
    // Allow one more after six seconds of input, never on trailing silence.
    if (!this.extended && this.boundary - turn.start >= 6000) {
      this.extended = true;
      this.remaining++;
    }
    const wait = this.remaining === 1 && !this.extended ? 450 : 300;
    if (!turn.detected || this.pending || this.candidate || !this.remaining ||
        now - this.boundary < wait || now - this.boundary >= turn.silence ||
        (!snapshot && (!type?.startsWith('audio/webm') || !parts.length))) return;
    const clip = snapshot ? snapshot() : new Blob(parts,{type});
    if (!clip || clip.size < 512 || clip.size > 12000000) return;
    this.remaining--;
    this.candidate = this.pending = this.recognize(clip).catch(() => null)
      .finally(() => { this.pending = null; });
  }
  async finish(clip, automatic) {
    if (this.pending) await this.pending;
    const text = automatic && this.candidate ? await this.candidate : null;
    return text?.trim() ? text : this.recognize(clip);
  }
}

// AudioContext may be shared by many turns. Unsupported browsers keep the
// delayed MediaRecorder, which also remains the authoritative fallback.
const captureModules = new WeakMap();
export async function headphonePreview(ctx, source) {
  if (!ctx.audioWorklet || ctx.sampleRate > 96000) return null;
  if (!captureModules.has(ctx)) {
    captureModules.set(ctx, ctx.audioWorklet.addModule('/assets/headphone-capture.js'));
  }
  await captureModules.get(ctx);
  const node = new AudioWorkletNode(ctx, 'headphone-capture', {
    numberOfOutputs:0, channelCount:1, channelCountMode:'explicit'
  });
  const chunks = [];
  let size = 0, started = null, closed = false;
  function discard() {
    if (closed) return;
    closed = true;
    chunks.length = 0;
    node.port.postMessage('discard');
    node.port.close();
    try { source.disconnect(node); } catch {}
  }
  node.onprocessorerror = discard;
  node.port.onmessage = ({data}) => {
    if (closed || started === null || !data) return;
    if (size + data.byteLength > 11999956) return discard();
    if (!chunks.length) started -= data.length / ctx.sampleRate;
    chunks.push(data);
    size += data.byteLength;
  };
  source.connect(node);
  return {
    start() {
      if (closed || started !== null) return;
      started = ctx.currentTime;
      node.port.postMessage('start');
    },
    snapshot() {
      // Never submit an incomplete tail if the audio thread fell behind.
      if (closed || !size || ctx.currentTime - started - size/(2*ctx.sampleRate) > .1) return null;
      return pcmWave(chunks, size, ctx.sampleRate);
    },
    discard
  };
}

export function pcmWave(chunks, size, rate) {
  const header = new DataView(new ArrayBuffer(44));
  header.setUint32(0, 0x52494646); // RIFF
  header.setUint32(4, 36 + size, true);
  header.setUint32(8, 0x57415645); // WAVE
  header.setUint32(12, 0x666d7420); // fmt
  header.setUint32(16, 16, true);
  header.setUint16(20, 1, true);
  header.setUint16(22, 1, true);
  header.setUint32(24, rate, true);
  header.setUint32(28, rate * 2, true);
  header.setUint16(32, 2, true);
  header.setUint16(34, 16, true);
  header.setUint32(36, 0x64617461); // data
  header.setUint32(40, size, true);
  return new Blob([header, ...chunks], {type:'audio/wav'});
}
