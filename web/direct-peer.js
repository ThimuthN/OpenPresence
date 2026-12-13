// A single, manually paired browser connection. Keep this module self-contained
// so the same implementation can run in the offline guest document.
const directLifetime = 5 * 60 * 1000;
const directChannel = 'openpresence-v1';
const directInvites = new Map();
const directMessageLimit = 16384;

function localAddress(address) {
  // Chromium may conceal host addresses behind an ephemeral mDNS name. Do
  // not resolve ordinary DNS names or accept IPv4 aliases, mapped IPs or zones.
  if (/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}\.local$/i.test(address)) return true;
  if (address.includes(':')) {
    if (!/^[a-f0-9:]{2,39}$/i.test(address)) return false;
    try {
      const ip = new URL('http://[' + address + ']/').hostname;
      return ip === '[::1]' || /^\[(?:f[cd][0-9a-f]{2}|fe[89ab][0-9a-f]):/.test(ip);
    } catch { return false; }
  }
  const octets = address.split('.');
  if (octets.length !== 4 || octets.some(n => !/^(0|[1-9]\d{0,2})$/.test(n) || +n > 255)) return false;
  const [a,b] = octets.map(Number);
  return a === 10 || a === 127 || (a === 172 && b >= 16 && b <= 31)
    || (a === 192 && b === 168) || (a === 169 && b === 254);
}

function localCandidate(line) {
  const match = /^a=candidate:[A-Za-z0-9+/]{1,32} 1 udp \d{1,10} (\S+) (\d{1,5}) typ host(?: (?:generation|network-id|network-cost) \d{1,10}| ufrag [a-zA-Z0-9+/]{1,256})*$/.exec(line);
  return !!match && +match[2] > 0 && +match[2] <= 65535 && localAddress(match[1]);
}

function checkDescription(sdp, type) {
  const invalid = () => { throw Error('Invalid direct meeting code or unsupported network address.'); };
  if (typeof sdp !== 'string' || sdp.length > 24576 || !sdp.startsWith('v=0\r\n')) invalid();
  const media = ['audio', 'video', 'application'];
  const directions = ['sendrecv', type === 'offer' ? 'sendonly' : 'recvonly'];
  let index = -1, candidates = 0;
  const fingerprints = new Set();
  for (const line of sdp.trimEnd().split('\r\n')) {
    if (!/^[a-z]=[ -~]+$/.test(line)) invalid();
    if (line.startsWith('m=')) {
      const match = /^m=(audio|video|application) \d{1,5} (UDP\/TLS\/RTP\/SAVPF [\d ]+|UDP\/DTLS\/SCTP webrtc-datachannel)$/.exec(line);
      if (!match || match[1] !== media[++index] || (index === 2) !== match[2].includes('SCTP')) invalid();
    } else if (/^a=(sendonly|recvonly|sendrecv|inactive)$/.test(line)) {
      if (line.slice(2) !== directions[index]) invalid();
      directions[index] = null;
    } else if (/^a=candidate:/i.test(line)) {
      if (index < 0 || ++candidates > 32 || !localCandidate(line)) invalid();
    } else if (/^a=fingerprint:/i.test(line)) {
      if (index < 0 || fingerprints.has(index) || !/^a=fingerprint:sha-256 (?:[A-F0-9]{2}:){31}[A-F0-9]{2}$/i.test(line)) invalid();
      fingerprints.add(index);
    } else if (line.startsWith('c=') || /^a=rtcp:/i.test(line)) {
      const match = /^(?:c=|a=rtcp:\d{1,5} )IN IP[46] (\S+)$/.exec(line);
      if (!match || (!['0.0.0.0','::'].includes(match[1]) && !localAddress(match[1]))) invalid();
    } else if (line.startsWith('o=')) {
      if (!/^o=- \d+ \d+ IN IP4 127\.0\.0\.1$/.test(line)) invalid();
    } else if (/^a=(?:\s|candidate|remote-candidates|ice-options|ice-lite)/i.test(line)) invalid();
  }
  if (index !== 2 || directions.some(Boolean) || !candidates || fingerprints.size !== 3) invalid();
}

function directCode(description, id, expires) {
  // Exchange a complete description only. Never forward interface addresses
  // that fall outside the supported private host candidate set.
  const {type} = description;
  const sdp = description.sdp.split('\r\n').filter(line =>
    !line.startsWith('a=ice-options:') && (!line.startsWith('a=candidate:') || localCandidate(line))
  ).join('\r\n');
  checkDescription(sdp, type);
  return 'OP1.' + btoa(JSON.stringify({type, id, expires, sdp}));
}

function readDirectCode(code, expected) {
  if (typeof code !== 'string' || code.length > 40000) throw Error('Invalid direct meeting code.');
  code = code.trim();
  let data;
  try {
    if (/^OP1\.[a-zA-Z0-9+/]+=*$/.test(code)) data = JSON.parse(atob(code.slice(4)));
  } catch { /* Report invalid input without reflecting a private connection code. */ }
  if (!data || data.type !== expected || typeof data.id !== 'string' || !/^[a-f0-9]{32}$/.test(data.id)
      || !Number.isSafeInteger(data.expires)) throw Error('Use the matching direct meeting code.');
  const remaining = data.expires - Date.now();
  if (remaining <= 0 || remaining > directLifetime + 60000) throw Error('Invite expired. Create a new invite.');
  checkDescription(data.sdp, data.type);
  return data;
}

function directMessage(text) {
  if (typeof text !== 'string' || text.length > directMessageLimit ||
      new TextEncoder().encode(text).length > directMessageLimit) throw Error('Invalid meeting message size.');
  const value = JSON.parse(text);
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error('Expected a meeting message object.');
  return value;
}

function directFailure(error) {
  // Browser errors from setRemoteDescription can echo lines of private SDP.
  return error instanceof DOMException ? Error('The browser rejected this connection. Check your local network.') : error;
}

export class DirectPeer {
  #pc;
  #role;
  #local;
  #remote = new MediaStream();
  #channel;
  #id;
  #expires;
  #state = 'new';
  #timer;
  #cancelGather;
  #onState;
  #onTrack;
  #onMessage;

  constructor({role, audio, video, onState = () => {}, onTrack = () => {}, onMessage = () => {}}) {
    if (!['host','guest'].includes(role) || audio?.kind !== 'audio' || audio.readyState !== 'live' ||
        (role === 'host' ? video?.kind !== 'video' || video.readyState !== 'live' : !!video)) {
      throw Error('Provide one live audio track and host-only video.');
    }
    this.#role = role;
    this.#local = new MediaStream(video ? [audio,video] : [audio]);
    this.#onState = onState;
    this.#onTrack = onTrack;
    this.#onMessage = onMessage;
    try {
      this.#pc = new RTCPeerConnection({iceServers: [], bundlePolicy: 'max-bundle'});
    } catch {
      this.#local.getTracks().forEach(t => t.stop());
      throw Error('Direct calls are unavailable in this browser.');
    }
    const pc = this.#pc;
    pc.onconnectionstatechange = () => {
      if (['disconnected','failed','closed'].includes(pc.connectionState)) this.#end('Connection ended.');
    };
    pc.ontrack = ({track}) => {
      if (this.#state === 'closed') { track.stop(); return; }
      if ((track.kind !== 'audio' && !(role === 'guest' && track.kind === 'video')) ||
          this.#remote.getTracks().some(t => t.kind === track.kind)) {
        track.stop();
        this.#end('Unexpected meeting track.');
        return;
      }
      this.#remote.addTrack(track);
      track.onended = () => this.#end('Participant left.');
      try { this.#onTrack(track, this.#remote); }
      catch { this.#end('Could not start call media.'); }
    };
    pc.ondatachannel = ({channel}) => this.#attach(channel);
    for (const track of this.#local.getTracks()) track.addEventListener('ended', this.close, {once:true});
    globalThis.addEventListener('pagehide', this.close, {once:true});
  }

  get state() { return this.#state; }

  #transition(state, timeout) {
    if (this.#state === 'closed') throw Error('Meeting closed.');
    clearTimeout(this.#timer);
    this.#state = state;
    if (timeout !== undefined) {
      this.#timer = setTimeout(() => this.#end(state === 'waiting' ? 'Invite expired.' : 'Connection timed out.'), timeout);
    }
    this.#onState(state, '');
  }

  #attach(channel) {
    if (this.#channel || this.#state === 'closed' || channel.label !== directChannel || !channel.ordered) {
      channel.close();
      this.#end('Unexpected meeting channel.');
      return;
    }
    this.#channel = channel;
    channel.onclose = () => this.#end('Participant left.');
    channel.onerror = () => this.#end('Meeting channel failed.');
    channel.onmessage = ({data}) => {
      if (this.#state !== 'connected') return;
      if (data === '') { this.#end('Participant left.'); return; }
      let message;
      try { message = directMessage(data); }
      catch { this.#end('Invalid meeting message.'); return; }
      this.#onMessage(message);
    };
    channel.onopen = () => {
      if (this.#state !== 'closed') this.#transition('connected');
    };
  }

  async #gather(description) {
    const pc = this.#pc;
    await pc.setLocalDescription(description);
    if (this.#state === 'closed') throw Error('Meeting closed.');
    if (pc.iceGatheringState !== 'complete') {
      await new Promise((resolve, reject) => {
        this.#cancelGather = () => reject(Error('Meeting closed.'));
        pc.onicegatheringstatechange = () => { if (pc.iceGatheringState === 'complete') resolve(); };
      });
      pc.onicegatheringstatechange = null;
      this.#cancelGather = null;
    }
    const code = directCode(pc.localDescription, this.#id, this.#expires);
    this.#transition('waiting', this.#expires - Date.now());
    return code;
  }

  async invite() {
    if (this.#role !== 'host' || this.#state !== 'new') throw Error('Create a new host for each meeting.');
    try {
      this.#transition('gathering', 12000);
      this.#id = Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, '0')).join('');
      this.#expires = Date.now() + directLifetime;
      const pc = this.#pc;
      pc.addTransceiver(this.#local.getAudioTracks()[0], {direction:'sendrecv', streams:[this.#local]});
      pc.addTransceiver(this.#local.getVideoTracks()[0], {direction:'sendonly', streams:[this.#local]});
      this.#attach(pc.createDataChannel(directChannel));
      return await this.#gather(await pc.createOffer());
    } catch (error) {
      this.#end('Could not create a private network invite.');
      throw directFailure(error);
    }
  }

  async answer(invite) {
    if (this.#role !== 'guest' || this.#state !== 'new') throw Error('Create a new guest for each meeting.');
    try {
      this.#transition('gathering', 12000);
      const offer = readDirectCode(invite, 'offer');
      for (const [id, expires] of directInvites) if (expires <= Date.now()) directInvites.delete(id);
      if (directInvites.has(offer.id)) throw Error('This invite has already been used.');
      directInvites.set(offer.id, offer.expires);
      this.#id = offer.id;
      this.#expires = offer.expires;
      const pc = this.#pc;
      await pc.setRemoteDescription({type:'offer', sdp:offer.sdp});
      pc.addTrack(this.#local.getAudioTracks()[0], this.#local);
      return await this.#gather(await pc.createAnswer());
    } catch (error) {
      this.#end('Could not answer this invite.');
      throw directFailure(error);
    }
  }

  async accept(reply) {
    if (this.#role !== 'host' || this.#state !== 'waiting') throw Error('This host is not waiting for a reply.');
    try {
      this.#transition('connecting', 30000);
      const answer = readDirectCode(reply, 'answer');
      if (answer.id !== this.#id || answer.expires !== this.#expires) throw Error('Reply belongs to another invite.');
      await this.#pc.setRemoteDescription({type:'answer', sdp:answer.sdp});
    } catch (error) {
      this.#end('Could not accept this reply.');
      throw directFailure(error);
    }
  }

  send(message) {
    if (this.#state !== 'connected' || this.#channel.readyState !== 'open') throw Error('Meeting is not connected.');
    if (this.#channel.bufferedAmount > 65536) throw Error('Please wait for meeting messages to send.');
    const text = JSON.stringify(message);
    directMessage(text);
    this.#channel.send(text);
  }

  close = () => this.#end('Meeting closed.', true);

  #end(reason, notify = false) {
    if (this.#state === 'closed') return;
    this.#state = 'closed';
    clearTimeout(this.#timer);
    this.#cancelGather?.();
    globalThis.removeEventListener('pagehide', this.close);
    for (const track of [...this.#local.getTracks(), ...this.#remote.getTracks()]) {
      track.removeEventListener('ended', this.close);
      track.stop();
    }
    const pc = this.#pc, channel = this.#channel;
    pc.onconnectionstatechange = pc.ontrack = pc.ondatachannel = pc.onicegatheringstatechange = null;
    if (notify && channel?.readyState === 'open') {
      // Stop media immediately. Give the ordered channel a short window to
      // deliver the hangup before tearing down its underlying transport.
      try { channel.send(''); } catch {}
      channel.onclose = () => pc.close();
      setTimeout(() => pc.close(), 500);
    } else pc.close();
    channel?.close();
    this.#onState('closed', reason);
  }
}
