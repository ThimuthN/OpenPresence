import {VoiceTurn, SpeechInterrupt, PauseTranscript} from './voice-turn.js';

// One deliberate recording into an editable field. Never accepts a call
// stream, submits a question, or resumes recording after an interruption.
export function createMeetingMic({button, field, status, headers, allowed,
  constraints, onBusy = () => {}, onCapture, onTranscript, directButton, onVoiceQuestion,
  reviewMessage = 'Review your question before asking.'}) {
  const idle = button.textContent;
  const directLabel = directButton?.textContent;
  const supported = !!(navigator.mediaDevices?.getUserMedia && globalThis.MediaRecorder && globalThis.AudioContext);
  let current = null, disposed = false;

  function eligible() {
    return supported && !disposed && !document.hidden && allowed();
  }
  function refresh() {
    if (current && !eligible()) cancel();
    for (const control of [button, directButton]) {
      if (!control) continue;
      const active = current?.control === control;
      control.disabled = !eligible() || (!!current && !active) ||
        (control === directButton && !current && !!field.value.trim());
      control.textContent = active ? (current.recording ? 'Finish' : 'Cancel') :
        (control === button ? idle : directLabel);
      control.setAttribute('aria-pressed', String(active && !!current.recording));
    }
    if (!supported) status.textContent = 'Microphone input is unavailable here. Type your question instead.';
  }
  function releaseAudio(job) {
    clearInterval(job.meter);
    job.stream?.getTracks().forEach(track => { track.onended = null; track.stop(); });
    job.retained?.release();
    job.retained = null;
    job.source?.disconnect();
    job.context?.close().catch(() => {});
    if (job.stream) onCapture?.(false);
    job.stream = job.source = job.context = null;
  }
  function release(job) {
    if (job.recorder) {
      job.recorder.onstop = job.recorder.onerror = job.recorder.ondataavailable = null;
      if (job.recorder.state !== 'inactive') job.recorder.stop();
      job.recorder = null;
    }
    releaseAudio(job);
  }
  function end(job, message) {
    if (current !== job) return;
    current = null;
    clearTimeout(job.timeout);
    job.controller.abort();
    release(job);
    job.parts.length = 0;
    status.textContent = message;
    onBusy(false);
    refresh();
  }
  function cancel() {
    if (current) end(current, '');
  }
  function valid(job) {
    if (current !== job) return false;
    if (eligible()) return true;
    cancel();
    return false;
  }
  async function recognize(job, clip) {
    job.controller.signal.throwIfAborted();
    const data = new FormData();
    data.append('audio', clip, 'recording');
    const token = new Headers(headers()).get('x-op-token');
    if (!token) throw Error();
    const response = await fetch('/api/transcribe', {method:'POST', body:data,
      headers:{'x-op-token':token}, redirect:'error', signal:job.controller.signal});
    if (!response.ok) throw Error();
    const {text} = await response.json();
    return text;
  }
  async function transcribe(job) {
    if (!valid(job)) return;
    const clip = new Blob(job.parts, {type:job.recorder.mimeType});
    job.parts.length = 0;
    release(job);
    if (!clip.size || clip.size > 12_000_000) return end(job, 'Try again with a short question.');
    status.textContent = 'Transcribing on this device…';
    clearTimeout(job.timeout);
    job.timeout = setTimeout(() => end(job, 'Transcription timed out. Try again or type your question.'), 90000);
    try {
      const text = await job.preview.finish(clip, job.automatic);
      if (!valid(job)) return;
      const transcript = typeof text === 'string' ? text.replace(/\s+/g,' ').trim() : '';
      if (!transcript) return end(job, 'No speech detected. Try again or type your question.');
      if (field.value !== job.before) return end(job, 'Kept your edits. Dictate again to add more.');
      const next = [job.before.trimEnd(), transcript].filter(Boolean).join(' ');
      if (field.maxLength >= 0 && next.length > field.maxLength)
        return end(job, 'That question is too long. Try a shorter one.');
      field.value = next;
      const direct = directButton && job.control === directButton;
      end(job, direct ? '' : reviewMessage);
      field.dispatchEvent(new Event('input', {bubbles:true}));
      field.focus();
      if (eligible() && !current && field.value === next) {
        if (direct) onVoiceQuestion?.(next);
        else onTranscript?.(next);
      }
    } catch {
      end(job, 'Local transcription failed. Check voice setup or type your question.');
    }
  }
  function finish(job) {
    if (!valid(job) || !job.recording) return;
    job.recording = false;
    if (job.recorder.state === 'recording') job.recorder.stop();
    // Do not keep the input open while the encoder queues the final chunk.
    releaseAudio(job);
    refresh();
  }
  async function start(control, retained = null) {
    if (!eligible() || (control === directButton && field.value.trim())) return;
    const job = current = {control, before:field.value, parts:[], controller:new AbortController()};
    status.textContent = 'Waiting for microphone access…';
    onBusy(true);
    refresh();
    if (!valid(job)) return;
    job.timeout = setTimeout(() => end(job, 'Microphone timed out. Try again.'), 60000);
    try {
      const {audio} = constraints?.() || {};
      const stream = retained?.stream || await navigator.mediaDevices.getUserMedia({
        audio:audio || {echoCancellation:true,noiseSuppression:true}, video:false
      });
      if (!valid(job)) { stream.getTracks().forEach(track => track.stop()); return; }
      job.stream = stream;
      job.retained = retained;
      const failed = () => end(job, 'Microphone disconnected. Try again or type your question.');
      stream.getAudioTracks()[0].onended = failed;
      if (onCapture) {
        await onCapture(true, !!retained);
        if (!valid(job)) return;
      }
      const context = job.context = new AudioContext();
      await context.resume();
      if (!valid(job)) return;
      const analyser = context.createAnalyser();
      analyser.fftSize = 1024;
      const samples = new Float32Array(analyser.fftSize);
      job.source = context.createMediaStreamSource(stream);
      job.source.connect(analyser);
      // The live meter times the endpoint. The delayed branch retains the
      // first syllable when a headphone interruption triggers recording.
      const recorder = job.recorder = new MediaRecorder(retained?.output.stream || stream);
      recorder.ondataavailable = e => { if (job === current && e.data.size) job.parts.push(e.data); };
      recorder.onerror = failed;
      recorder.onstop = () => job.recording ? failed() : void transcribe(job);
      const early = !retained && control === directButton;
      job.preview = new PauseTranscript(clip => recognize(job, clip));
      if (early) recorder.start(100);
      else recorder.start();
      job.recording = true;
      status.textContent = 'Listening locally. Pause to finish or press Esc to discard.';
      refresh();
      const turn = new VoiceTurn(performance.now(), {interrupted:!!retained});
      job.meter = setInterval(() => {
        if (!valid(job)) return;
        analyser.getFloatTimeDomainData(samples);
        let sum = 0;
        for (const value of samples) sum += value * value;
        const now = performance.now();
        const state = turn.observe(Math.sqrt(sum / samples.length), now);
        if (early) job.preview.observe(turn, now, job.parts, recorder.mimeType);
        if (state === 'complete') {
          job.automatic = true;
          finish(job);
        }
        if (state === 'timeout') end(job, 'No speech detected. Try again or type your question.');
      }, 40);
    } catch {
      end(job, 'Microphone unavailable. Check permissions or type your question.');
    }
  }
  // Only armed for an explicitly requested reply. No recorder runs until
  // sustained input interrupts it. Never analyse an incoming call stream.
  async function listen({signal, interrupt, report}) {
    if (!supported || disposed || document.hidden || signal.aborted) return;
    let stream, context, timer, output;
    // A disconnected or misbehaving peer might never send the quiet event.
    let expired = false;
    const limit = setTimeout(stop, 60000);
    function release() {
      clearInterval(timer);
      stream?.getTracks().forEach(track => track.stop());
      output?.stream.getTracks().forEach(track => track.stop());
      context?.close().catch(() => {});
    }
    function stop() {
      expired = true;
      clearTimeout(limit);
      signal.removeEventListener('abort', stop);
      release();
      report('');
    }
    signal.addEventListener('abort', stop, {once:true});
    try {
      report('Opening microphone…');
      const {audio} = constraints?.() || {};
      stream = await navigator.mediaDevices.getUserMedia({
        audio:audio || {echoCancellation:true,noiseSuppression:true}, video:false
      });
      if (signal.aborted || expired) return release();
      context = new AudioContext();
      await context.resume();
      if (signal.aborted || expired) return;
      const source = context.createMediaStreamSource(stream);
      const meter = context.createAnalyser();
      meter.fftSize = 1024;
      source.connect(meter);
      const delay = context.createDelay(.48);
      delay.delayTime.value = .48;
      output = context.createMediaStreamDestination();
      source.connect(delay).connect(output);
      const gate = new SpeechInterrupt({minSpeech:180});
      const samples = new Float32Array(meter.fftSize);
      report('Mic on · Speak to interrupt.');
      timer = setInterval(() => {
        if (signal.aborted || document.hidden || disposed || !stream.active) return stop();
        meter.getFloatTimeDomainData(samples);
        let sum = 0;
        for (const value of samples) sum += value * value;
        if (!gate.observe(Math.sqrt(sum / samples.length), performance.now())) return;
        clearInterval(timer);
        clearTimeout(limit);
        signal.removeEventListener('abort', stop);
        report('');
        if (!interrupt() || !eligible() || field.value.trim()) return release();
        void start(directButton, {stream, output, release});
      }, 40);
    } catch {
      stop();
      if (!signal.aborted) report('Mic unavailable. Use the interrupt button.');
    }
  }
  function toggle(event) {
    const control = event?.currentTarget || button;
    if (!current) void start(control);
    else if (current.control !== control) return;
    else if (current.recording) finish(current);
    else cancel();
  }
  function escape(event) {
    if (!current || event.key !== 'Escape') return;
    event.preventDefault();
    event.stopPropagation();
    cancel();
  }
  function dispose() {
    disposed = true;
    cancel();
    button.removeEventListener('click', toggle);
    directButton?.removeEventListener('click', toggle);
    if (directButton) field.removeEventListener('input', refresh);
    document.removeEventListener('keydown', escape, true);
    document.removeEventListener('visibilitychange', refresh);
    window.removeEventListener('pagehide', cancel);
    refresh();
  }
  button.addEventListener('click', toggle);
  directButton?.addEventListener('click', toggle);
  if (directButton) field.addEventListener('input', refresh);
  document.addEventListener('keydown', escape, true);
  document.addEventListener('visibilitychange', refresh);
  window.addEventListener('pagehide', cancel);
  refresh();
  return {get active() { return !!current; }, refresh, cancel, dispose, listen};
}
