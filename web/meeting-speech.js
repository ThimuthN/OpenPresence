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
