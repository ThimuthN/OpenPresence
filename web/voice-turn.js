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
  constructor({threshold=.045, minSpeech=240, maxGap=100}={}) {
    Object.assign(this,{threshold,minSpeech,maxGap});this.first=null;this.last=null;
  }
  observe(rms, now) {
    if(!Number.isFinite(now)||!Number.isFinite(rms)||rms<this.threshold){this.first=null;this.last=null;return false;}
    if(this.last===null||now<this.last||now-this.last>this.maxGap)this.first=now;
    this.last=now;
    return now-this.first>=this.minSpeech;
  }
}

// Match only the entire utterance in hands-free mode. Dictation remains literal.
export function isVoiceStop(text) {
  const words=text.toLowerCase().replace(/[.,!?]/g,' ').trim().replace(/\s+/g,' ');
  return /^(?:(?:can|could|would) you )?(?:please )?(?:stop(?: listening| talking| speaking| voice mode)?|end voice mode|pause(?: for a (?:moment|second|minute))?)(?: please)?$/.test(words);
}
