// A discarded preview can still occupy the single native synthesis worker.
// Only a 409 guarantees that no synthesis started for this request.
function pause(ms, signal) {
  return new Promise((resolve, reject) => {
    signal.throwIfAborted();
    const timer = setTimeout(() => {
      signal.removeEventListener('abort', cancel);
      resolve();
    }, ms);
    function cancel() {
      clearTimeout(timer);
      reject(signal.reason);
    }
    signal.addEventListener('abort', cancel, {once: true});
  });
}

export async function fetchMeetingSpeech({voice, text, headers, signal}) {
  const body = JSON.stringify({...voice, text, timing: true});
  const deadline = performance.now() + 10000;
  for (let delay = 120; ; delay = Math.min(delay * 2, 800)) {
    signal.throwIfAborted();
    const response = await fetch('/api/speech', {
      method: 'POST', headers: headers(), body, signal, redirect: 'error'
    });
    if (response.status !== 409 || performance.now() + delay > deadline) return response;
    await pause(delay, signal);
  }
}

// Keep prosody within a clause. Split only when the next phrase is short
// enough to be prepared during the first, even on a CPU voice engine.
export function studioPhrases(text) {
  if (text.length < 48 || text.length > 180) return [text];
  // Keep three complete sentences separate when each can cover most of
  // the synthesis time of the next. Avoid splitting titles or initials.
  const sentences = text.split(/(?<=[.!?])\s+/);
  if (sentences.length === 3 && sentences.every((s,i) =>
      s.length >= 22 && s.length <= 85 && (!i || s.length <= 1.5 * sentences[i-1].length) &&
      !/\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|[A-Z])\.$/i.test(s))) {
    return sentences;
  }
  for (const match of text.matchAll(/(?:[!?;]|,(?=\s+(?:and|but|so|then)\b)|\.)\s+/gi)) {
    const first = text.slice(0, match.index + 1);
    const rest = text.slice(match.index + match[0].length);
    if (first.length < 26 || first.length > 100 || rest.length < 15 || rest.length > first.length) continue;
    if (/\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|[A-Z])\.$/i.test(first)) continue;
    return [first, rest];
  }
  return [text];
}

// Estimate when the last phrase can start without starving playback. Use
// the first synthesis as a local speed sample and credit time spent in review.
export function speechLeadMs(phrases, elapsed, duration, reviewed) {
  if (phrases.length < 2 || elapsed <= 0 || duration <= 0) return 0;
  let produced = 0, played = 0, deficit = 0;
  for (let i = 1; i < phrases.length; i++) {
    produced += elapsed * phrases[i].length / phrases[0].length;
    played += duration * phrases[i-1].length / phrases[0].length;
    deficit = Math.max(deficit, produced - played);
  }
  return Math.max(0, Math.min(2500, deficit - reviewed));
}

export async function bufferReply(first, signal) {
  if (!first.next) return;
  const lead = speechLeadMs(first.phrases, first.elapsed, first.audio.duration * 1000,
    performance.now() - first.readyAt);
  if (!lead) return;
  // No wait once the following clip is available. Always stop promptly,
  // including when the request belongs to a separately prepared draft.
  const timer = new AbortController();
  const cancel = () => timer.abort(signal.reason);
  signal.throwIfAborted();
  signal.addEventListener('abort', cancel, {once:true});
  try {
    await Promise.race([first.next, pause(lead, timer.signal)]);
  } finally {
    signal.removeEventListener('abort', cancel);
    timer.abort();
  }
}

// Some Kitten clips start and end with low-level generated noise. Limit
// trimming to their edges, preserving soft attacks, releases and breaths.
export function startLocalClip(source, kitten) {
  const buffer = source.buffer;
  if (!kitten || buffer.numberOfChannels !== 1) return source.start();
  const samples = buffer.getChannelData(0);
  const hz = buffer.sampleRate;
  const edge = Math.min(Math.floor(hz * .4), Math.floor(samples.length / 2));
  let left = 0, right = 0;
  while (left < edge && Math.abs(samples[left]) < .003) left++;
  while (right < edge && Math.abs(samples[samples.length-1-right]) < .003) right++;
  // Do not shorten an entire quiet utterance.
  if (left === edge && right === edge) return source.start();
  const offset = Math.max(0, left / hz - .09);
  const release = Math.max(0, right / hz - .12);
  source.start(0, offset, buffer.duration - offset - release);
}
