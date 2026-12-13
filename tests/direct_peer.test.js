// Signaling boundary tests. tests/direct_peer_ui.py exercises the actual media transport.
import test from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';
import {DirectPeer} from '../web/direct-peer.js';

const events = new EventTarget();
globalThis.addEventListener = events.addEventListener.bind(events);
globalThis.removeEventListener = events.removeEventListener.bind(events);
globalThis.crypto ??= webcrypto;
class Track extends EventTarget {
  readyState = 'live';
  constructor(kind) { super(); this.kind = kind; }
  stop() { this.readyState = 'ended'; }
}
globalThis.MediaStream = class {
  constructor(tracks=[]) { this.tracks = tracks; }
  getTracks() { return this.tracks; }
  getAudioTracks() { return this.tracks.filter(t => t.kind === 'audio'); }
  getVideoTracks() { return this.tracks.filter(t => t.kind === 'video'); }
};
const fingerprint = 'a=fingerprint:sha-256 ' + Array(32).fill('FE').join(':');
const sdp = ['v=0','o=- 123 2 IN IP4 127.0.0.1','s=-','t=0 0',
  'm=audio 9 UDP/TLS/RTP/SAVPF 111','c=IN IP4 0.0.0.0','a=sendrecv',fingerprint,
  'a=candidate:1 1 udp 2113937151 192.168.1.2 50000 typ host generation 0 network-cost 999',
  'm=video 9 UDP/TLS/RTP/SAVPF 96','a=sendonly',fingerprint,
  'm=application 9 UDP/DTLS/SCTP webrtc-datachannel',fingerprint,''].join('\r\n');
let last;
globalThis.RTCPeerConnection = class {
  iceGatheringState = 'complete';
  constructor(options) {
    assert.deepEqual(options.iceServers, []);
    last = this;
  }
  addTrack() {}
  addTransceiver() {}
  createDataChannel(label) { return this.channel = {label,ordered:true,close(){}}; }
  async createOffer() { return {type:'offer',sdp:sdp+'a=ice-options:trickle\r\n'}; }
  async createAnswer() { return {type:'answer',sdp:sdp.replace('sendonly','recvonly')}; }
  async setRemoteDescription(value) { this.received = value; }
  async setLocalDescription(value) { this.localDescription = value; }
  close() { this.closed = true; }
};
function create(role='guest') {
  const audio = new Track('audio'), video = role==='host'?new Track('video'):undefined;
  const peer = new DirectPeer({role,audio,video});
  return {peer,audio,video,pc:last};
}
function invite(changes={}) {
  return 'OP1.' + btoa(JSON.stringify({type:'offer', sdp, expires:Date.now()+200000,
    id:webcrypto.randomUUID().replaceAll('-',''), ...changes}));
}
const decode = code => JSON.parse(atob(code.slice(4)));

test('accepts private host addresses and browser mDNS but never a trickle exchange', async()=>{
  for (const addr of ['10.0.0.1','172.16.1.2','172.31.255.254','127.0.0.1','169.254.1.1',
    '::1','fc00::1','fd01::1','fe80::1',webcrypto.randomUUID()+'.local']) {
    const {peer} = create();
    await peer.answer(invite({sdp:sdp.replace('192.168.1.2',addr)}));
    assert.equal(peer.state,'waiting');
    peer.close();
  }
  const {peer} = create('host');
  assert.ok(!decode(await peer.invite()).sdp.includes('trickle'));
  peer.close();
});

test('rejects public, related, relay, malformed or additional candidates before applying SDP',async()=>{
  const invalid = [
    ...['8.8.8.8','172.32.0.1','192.0.2.1','192.168.1.256','192.168.1.01','example.com',
      'printer.local','2001:db8::2','::ffff:192.168.1.1','fe80::1%zone','10.0.0.2 9'].map(
        a=>sdp.replace('192.168.1.2',a)),
    sdp.replace('0.0.0.0','8.8.8.8'), sdp.replace('typ host','typ srflx'),
    sdp.replace('typ host','typ host raddr 8.8.8.8 rport 4321'), sdp.replace('typ host','typ relay'),
    sdp.replace('50000','65536'), sdp.replace('sendonly','sendrecv'), sdp.replace(fingerprint,''),
    sdp+'a=candidate:1 1 udp 123 8.8.8.8 9000 typ host\r\n',sdp+'a=ice-options:trickle\r\n',
    sdp+'a=remote-candidates:1 8.8.8.8 50000\r\n',sdp+'a=rtcp:123 IN IP4 8.8.8.8\r\n',
  ];
  for (const description of invalid) {
    const {peer,pc,audio} = create();
    await assert.rejects(peer.answer(invite({sdp:description})));
    assert.ok(!pc.received && pc.closed);
    assert.equal(audio.readyState,'ended');
  }
});

test('handshakes cannot be replayed or mixed between hosts',async()=>{
  const a=create('host'), b=create('host'), g=create(), replay=create();
  const code=await a.peer.invite(), reply=await g.peer.answer(code);
  await assert.rejects(replay.peer.answer(code),/already been used/);
  await b.peer.invite();
  await assert.rejects(b.peer.accept(reply),/another invite/);
  assert.ok(b.pc.closed && !b.pc.received);
  await a.peer.accept(reply);
  await assert.rejects(a.peer.accept(reply));
  a.peer.close();g.peer.close();
});

test('expired codes, malformed input and unfinished gathering all clean up',async()=>{
  for (const code of ['','OP1.abc','x'.repeat(40001),invite({expires:Date.now()-1}),invite({expires:Date.now()+999999})]) {
    const {peer,pc}=create();
    await assert.rejects(peer.answer(code));
    assert.ok(pc.closed && !pc.received);
  }
  const {peer,audio,video,pc}=create('host');
  pc.iceGatheringState='gathering';
  const pending=peer.invite();
  await new Promise(resolve=>setImmediate(resolve));
  peer.close();
  await assert.rejects(pending);
  assert.ok(pc.closed && [audio,video].every(t=>t.readyState==='ended'));
});

test('short-lived invite expires and data channel rejects oversize or invalid messages',async()=>{
  const g=create();
  await g.peer.answer(invite({expires:Date.now()+60}));
  await new Promise(resolve=>setTimeout(resolve,100));
  assert.equal(g.peer.state,'closed');
  const {peer,pc}=create('host');
  await peer.invite();
  assert.throws(()=>peer.send({text:'too early'}));
  pc.channel.readyState='open';
  pc.channel.onopen();
  assert.throws(()=>peer.send({text:'é'.repeat(9000)}));
  assert.throws(()=>peer.send('not an object'));
  pc.channel.onmessage({data:new Uint8Array(32)});
  assert.equal(peer.state,'closed');
});
