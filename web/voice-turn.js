/** Half-duplex microphone endpoint detection; no recording or network side effects. */
export class VoiceTurn {
  constructor(start, {threshold=.025, minSpeech=120, silence=750, initialTimeout=15000, maxTurn=45000}={}) {
    Object.assign(this,{start,threshold,minSpeech,silence,initialTimeout,maxTurn});
    this.speechStart=null;this.lastSpeech=null;this.detected=false;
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
