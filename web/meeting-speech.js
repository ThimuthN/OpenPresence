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
