// A local model can echo the caller's greeting and address itself. Keep the
// transcript intact and only trim a repeated salutation from a fresh draft.
function trimEchoedGreeting(question, answer, name) {
  const greeting = /^(?:hey|hello|hi),?\s+([^,!?\n]+)[,!?]\s+(\S.*)$/is;
  const matches = [greeting.exec(question), greeting.exec(answer)];
  const companion = name.trim().toLowerCase();
  if (!companion || !matches.every(match => match?.[1].trim().toLowerCase() === companion)) return answer;
  return matches[1][2].replace(/^[a-z]/, letter => letter.toUpperCase());
}

// Shared call controller. The standalone guest has no application token or model access.
export function startDirectRoom(dialog, Peer, partner = null, createMic = partner?.createMic) {
  const host = Boolean(partner);
  const el = key => dialog.querySelector('#dr' + key);
  const show = (key, visible) => { el(key).hidden = !visible; };
  const say = text => { el('Notice').textContent = text; };
  const fail = message => { el('Error').textContent = message; show('Error', !!message); };
  const clean = value => typeof value === 'string' ? value.replace(/[\u0000-\u001f\u202a-\u202e\u2066-\u2069]/g,' ').trim() : '';
  let closed = false, connected = false, peer, ctx, mix, remoteGain, microphone, openingMic = false;
  let me, other, stage = 'absent', inviteID, agentName, lastQuestion, activeJob, avatar;
  let ownTurn = false, listener;
  let turn, awaitingRemoval, removalTimer, micNode;
  const article = host ? 'Create a call' : 'Join a call';
  dialog.querySelector('#directTitle').textContent = article;
  dialog.setAttribute('aria-label', article);
  el('NameLabel').textContent = host ? 'Your name as organizer' : 'Your name as guest';
  el('LocalRole').textContent = host ? 'Organizer' : 'Guest';
  el('RemoteRole').textContent = host ? 'Guest' : 'Organizer';
  // Keep each person's position and color consistent across both views.
  if (!host) el('Local').parentElement.before(el('Remote').parentElement);
  el('How').textContent = host
    ? 'Invite one person nearby. They can use OpenPresence or the offline guest page. You can invite your AI once you’re both here.'
    : 'Paste an invitation from someone you know. Send your reply code back to connect. The AI can only join with your permission.';
  el('Connect').textContent = host ? 'Create invitation' : 'Create reply';
  show('InputLabel', !host);
  const canvas = document.createElement('canvas');
  // Chromium starts pulling incoming WebRTC audio after it is attached to
  // a media element. Web Audio is the sole audible path and controls consent.
  const playback = document.createElement('audio');
  playback.autoplay = playback.muted = true;
  dialog.append(playback);
  canvas.width = 960;
  canvas.height = 540;
  const background = canvas.getContext('2d', {alpha:false});
  function clearFrame() {
    background.fillStyle = '#eae9e0';
    background.fillRect(0, 0, canvas.width, canvas.height);
  }
  clearFrame();
  function send(message) {
    if (!connected || closed) return false;
    try { peer.send(message); return true; }
    catch { shutdown('The call connection failed. Start a new call.'); return false; }
  }
  if (!host) {
    el('Question').rows = 2;
  }
  el('Question').onkeydown = event => {
    if (event.key !== 'Enter' || event.isComposing || event.shiftKey) return;
    event.preventDefault();
    if (!event.repeat && !el('Ask').disabled) el('AskForm').requestSubmit();
  };
  const dictation = createMic?.({
    directButton:el('VoiceAsk'),
    onVoiceQuestion() {
      if (el('Ask').disabled) return;
      el('AskForm').requestSubmit();
      if (host && turn && lastQuestion) el('Draft').click();
    },
    reviewMessage:host ? 'Review your question before asking.' : 'Review before sending. Only the text is shared.',
    button:el('Dictate'), field:el('Question'), status:el('DictationStatus'),
    allowed:() => connected && !closed && !!inviteID && stage === 'joined' &&
      !turn && !activeJob && !microphone && !openingMic,
    onBusy:controls,
    async onCapture(active, interrupted) {
      // Never route the incoming track to the recorder. Pause local playback
      // and let the speakers drain before the separate dictation clip starts.
      // Cancellation during withdrawal must not reopen the organizer's audio.
      remoteGain.gain.value = active || awaitingRemoval || closed ? 0 : 1;
      if (active && !interrupted) await new Promise(resolve => setTimeout(resolve, 150));
    }
  });
  function controls() {
    const joined = stage === 'joined';
    const dictating = !!dictation?.active;
    el('Mute').disabled = openingMic || dictating;
    const talking = el('Room').hasAttribute('data-speaking');
    const canAsk = !!dictation && !microphone && !openingMic && !el('Question').value.trim();
    show('Interrupt', joined && talking);
    el('Interrupt').textContent = canAsk ? 'Interrupt & ask' : 'Interrupt';
    show('Options', joined && (host || !!dictation?.listen));
    show('AutoOption', joined && host);
    show('ListenOption', joined && !!dictation?.listen);
    el('Listen').disabled = !el('Listen').checked && (!canAsk || !!turn || dictating);
    el('AutoDraft').disabled = !!activeJob;
    show('Dictation', joined && !!dictation);
    if (dictation) {
      const status = el('DictationStatus');
      if (!joined || turn) status.textContent = '';
      else if (microphone || openingMic) status.textContent = 'Mute your call microphone to dictate.';
      else if (status.dataset.mic === 'on') status.textContent = '';
      status.dataset.mic = microphone || openingMic ? 'on' : 'off';
      dictation.refresh();
    }
    show('Invite', host && ['absent','pending'].includes(stage));
    el('Invite').disabled = !other || stage !== 'absent';
    if (host) el('Invite').textContent = stage === 'pending' ? 'Waiting for consent' : 'Invite ' + partner.name;
    show('ConsentBox', !host && stage === 'pending');
    show('Remove', joined || stage === 'starting');
    show('Agent', joined);
    show('QA', joined);
    show('Private', host && joined);
    el('PanelTitle').textContent = host && joined ? 'Private controls' : 'In this call';
    show('DraftActions', host && joined && !!lastQuestion && activeJob?.kind !== 'speech');
    el('Draft').disabled = !lastQuestion || !!activeJob;
    show('Skip', host && joined && !!lastQuestion && activeJob?.kind !== 'speech');
    el('Speak').disabled = !el('Reply').value.trim() || !!activeJob || dictating;
    show('Stop', host && activeJob?.kind === 'speech');
    show('Speak', activeJob?.kind !== 'speech');
    for (const field of ['Reply','Context','Add','Tasks']) el(field).disabled = !!activeJob;
    el('Ask').disabled = !joined || !!turn || !!activeJob || dictating;
    el('Question').disabled = el('Ask').disabled;
    show('AskForm', !turn && !activeJob);
  }
  function micOff() {
    micNode?.disconnect();
    micNode = null;
    microphone?.getTracks().forEach(track => track.stop());
    microphone = null;
    el('Mute').textContent = 'Unmute call';
    el('Mute').setAttribute('aria-pressed','false');
    el('LocalMic').textContent = 'Call mic off';
    controls();
  }
  el('Mute').onclick = async () => {
    if (openingMic || !connected || dictation?.active) return;
    fail('');
    if (microphone) {
      micOff();
      send({type:'mic', enabled:false});
      return;
    }
    stopListening();
    openingMic = true;
    controls();
    try {
      await ctx.resume();
      if (closed || !connected) return;
      const audio = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true},video:false});
      if (closed) { audio.getTracks().forEach(t => t.stop()); return; }
      microphone = audio;
      micNode = ctx.createMediaStreamSource(audio);
      micNode.connect(mix);
      el('Mute').textContent = 'Mute call';
      el('Mute').setAttribute('aria-pressed','true');
      el('LocalMic').textContent = 'Call mic on';
      send({type:'mic', enabled:true});
      audio.getAudioTracks()[0].onended = () => {
        if (!closed && microphone === audio) { micOff(); send({type:'mic', enabled:false}); }
      };
    } catch { micOff(); fail('Microphone unavailable. Check browser permissions or use text.'); }
    finally { openingMic = false; controls(); }
  };
  function stopListening() {
    listener?.abort();
    listener = null;
    el('Listening').textContent = '';
  }
  function disarm() {
    stopListening();
    el('Listen').checked = false;
  }
  el('Listen').onchange = () => { if (!el('Listen').checked) stopListening(); };
  function onVisibility() { if (document.hidden) disarm(); }
  document.addEventListener('visibilitychange', onVisibility);
  function interrupt() {
    if (closed || stage !== 'joined' || !turn || !el('Room').hasAttribute('data-speaking')) return false;
    if (!host && !send({type:'interrupt',id:inviteID,turn})) return false;
    finishTurn(false);
    say('Reply interrupted.');
    return true;
  }
  el('Interrupt').onclick = () => {
    if (interrupt() && dictation && !el('VoiceAsk').disabled) el('VoiceAsk').click();
  };
  function speaking(on) {
    if (!on) stopListening();
    dialog.querySelector('#drRoom').toggleAttribute('data-speaking',on);
    el('Activity').textContent = on ? 'Speaking' : 'In the call';
  }
  let warm;
  function discard() {
    warm?.controller.abort();
    warm = null;
  }
  function cancelJob() {
    discard();
    const job = activeJob;
    activeJob = null;
    job?.output?.disconnect();
    job?.controller.abort();
    el('Draft').textContent = 'Draft privately';
    speaking(false);
    controls();
  }
  function resetPartner(message) {
    stage = 'absent';
    disarm();
    el('AutoDraft').checked = false;
    ownTurn = false;
    dictation?.cancel();
    inviteID = null;
    lastQuestion = turn = null;
    cancelJob();
    try { avatar?.dispose(); } catch {}
    avatar = null;
    clearFrame();
    el('Video').srcObject = null;
    for (const key of ['Reply','Context','Question']) el(key).value = '';
    for (const key of ['Asked','Asker','Spoken','Speaker','AIName']) el(key).textContent = '';
    el('Notes').open = false;
    el('Tasks').options.length = 1;
    el('Tasks').querySelector('optgroup')?.remove();
    show('Exchange',false);
    say(message);
    controls();
  }
  function shutdown(reason) {
    if (closed) return;
    closed = true;
    connected = false;
    clearTimeout(removalTimer);
    window.removeEventListener('pagehide', leave);
    document.removeEventListener('visibilitychange', onVisibility);
    dictation?.dispose();
    micOff();
    resetPartner('');
    playback.srcObject = null;
    playback.remove();
    mix?.stream.getTracks().forEach(t => t.stop());
    peer?.close();
    ctx?.close().catch(() => {});
    el('Status').textContent = 'Call ended';
    el('Code').value = el('Input').value = '';
    el('End').textContent = 'Close';
    show('Room',false);
    show('Lobby',false);
    if (reason) fail(reason);
  }
  function leave() {
    shutdown();
    dialog.close();
  }
  el('End').onclick = leave;
  dialog.addEventListener('cancel', e => { e.preventDefault(); leave(); });
  dialog.addEventListener('close', () => shutdown(), {once:true});
  window.addEventListener('pagehide',leave);
  function setIdentity(target, name) {
    el(target).textContent = name + (target === 'Local' ? ' (you)' : '');
    el(target + 'Initial').textContent = Array.from(name)[0].toUpperCase();
  }
  let remoteVideo;
  function trackReceived(track) {
    if (closed) return;
    if (track.kind === 'audio') {
      playback.srcObject = new MediaStream([track]);
      ctx.createMediaStreamSource(playback.srcObject).connect(remoteGain);
    } else if (!host) {
      remoteVideo = new MediaStream([track]);
      if (stage === 'joined') el('Video').srcObject = remoteVideo;
    }
  }
  function changed(state, reason) {
    if (closed) return;
    if (state === 'closed') return shutdown(reason || 'The other person left the call.');
    el('Status').textContent = {gathering:'Creating code…', waiting:'Waiting for the other person', connecting:'Connecting…',connected:'Direct call'}[state] || '';
    if (state !== 'connected' || connected) return;
    connected = true;
    remoteGain.gain.value = 1;
    el('Code').value = el('Input').value = '';
    show('Lobby',false);
    show('Room',true);
    el('End').textContent = 'Leave call';
    setIdentity('Local',me);
    send({type:'hello',name:me});
    controls();
  }
  el('Connect').onclick = async () => {
    me = clean(el('Name').value);
    if (!me) return fail('Enter a display name.');
    if ((!host || peer) && !el('Input').value.trim()) return fail('Paste the other person’s code.');
    el('Connect').disabled = true;
    el('Name').disabled = true;
    fail('');
    try {
      if (peer) {
        await peer.accept(el('Input').value.trim());
        return;
      }
      ctx = new AudioContext();
      await ctx.resume();
      if (closed) return;
      mix = ctx.createMediaStreamDestination();
      remoteGain = ctx.createGain();
      remoteGain.gain.value = 0;
      remoteGain.connect(ctx.destination);
      peer = new Peer({ role:host?'host':'guest', audio:mix.stream.getAudioTracks()[0],
        video:host ? canvas.captureStream(25).getVideoTracks()[0] : undefined,
        onState:changed,onMessage:receive,onTrack:trackReceived });
      const code = host ? await peer.invite() : await peer.answer(el('Input').value.trim());
      if (closed || connected) return;
      el('Code').value = code;
      show('CodeBox',true);
      el('CodeLabel').textContent = host ? 'Send this invitation to your guest' : 'Send this reply back to the organizer';
      el('How').textContent = host ? 'Share the invitation. Enter their reply below within five minutes.' : 'Send your reply code. The call starts when the organizer accepts it.';
      el('Input').value = '';
      if (host) {
        el('InputTitle').textContent = 'Guest’s reply code';
        el('Connect').textContent = 'Start call';
        el('Connect').disabled = false;
        el('InputLabel').before(el('CodeBox'));
        show('InputLabel',true);
      } else {
        show('InputLabel',false);
        show('Connect',false);
      }
    } catch {
      if (!closed) shutdown('Could not connect. Close this window and try fresh codes.');
    }
  };
  el('Copy').onclick = async () => {
    try {
      await navigator.clipboard.writeText(el('Code').value);
      el('Copy').textContent = 'Copied';
    } catch {
      el('Code').select();
      el('Copy').textContent = 'Selected. Copy with your keyboard';
    }
  };
  el('Invite').onclick = () => {
    if (!host || stage !== 'absent' || !other) return;
    inviteID = crypto.randomUUID();
    agentName = partner.name;
    stage = 'pending';
    if (!send({type:'invite',id:inviteID,name:agentName})) return;
    say('Waiting for ' + other + ' to allow ' + agentName + ' to join.');
    controls();
  };
  el('Allow').onclick = () => {
    if (host || stage !== 'pending') return;
    stage = 'starting';
    if (!send({type:'allow',id:inviteID})) return;
    say('Waiting for ' + agentName + ' to join…');
    controls();
  };
  function revoke() {
    if (!inviteID) return;
    const id = inviteID;
    if (!host) {
      // The host voice and AI share one stream. Mute it immediately until
      // the host confirms the old audio source has been disconnected.
      remoteGain.gain.value = 0;
      awaitingRemoval = id;
      removalTimer = setTimeout(() => shutdown('The host did not confirm AI removal.'), 5000);
    }
    resetPartner('AI permission withdrawn. Both people can stay in the call.');
    send({type:'remove',id});
  }
  el('Decline').onclick = el('Remove').onclick = revoke;
  function joined() {
    stage = 'joined';
    el('ListenHint').textContent = 'Interrupt replies to my questions by voice (headphones). ' +
      (host ? 'Mic opens during replies for private drafts.' : 'Mic opens during replies. Follow-up text goes to ' + other + '.');
    el('VoiceHint').textContent = host
      ? 'Call audio pauses. Ask by voice drafts a private reply.'
      : 'Call audio pauses. Ask by voice sends text to ' + other + ' when you pause.';
    el('AIName').textContent = agentName;
    el('AskLabel').textContent = host ? 'Ask ' + agentName + ' privately' : 'Question for ' + agentName + ' · shared with ' + other;
    el('Ask').textContent = host ? 'Ask' : 'Send';
    if (host) el('Audience').textContent = 'On approval, ' + other + ' hears ' + agentName + ' and sees the text.';
    if (!host && remoteVideo) el('Video').srcObject = remoteVideo;
    say(host ? other + ' can’t see your questions, notes or drafts.' :
      agentName + ' is here. The AI doesn’t listen to the call.');
    controls();
  }
  async function admit(id) {
    stage = 'starting';
    controls();
    try {
      const renderer = await partner.createAvatar();
      if (inviteID !== id || closed) { renderer.dispose(); return; }
      avatar = renderer;
      el('Video').hidden = true;
      el('Feed').append(canvas);
      avatar.start(canvas, () => {
        if (inviteID !== id || closed) return;
        revoke();
        fail('The character renderer stopped. The AI left the call.');
      });
      if (inviteID !== id || closed) return;
      joined();
      if (!send({type:'joined',id})) return;
      partner.memories?.().then(items => {
        if (inviteID !== id || closed || !items.length) return;
        const group = document.createElement('optgroup');
        group.label = 'Personal memories';
        for (const item of items) group.append(new Option(item.text,item.text));
        el('Tasks').append(group);
      }).catch(() => {});
      partner.tasks().then(items => {
        if (inviteID === id) for (const item of items) el('Tasks').add(new Option(item,item));
      }).catch(() => {});
    } catch {
      if (inviteID !== id) return;
      revoke();
      fail('The character renderer could not start. Choose a bundled character and try again.');
    }
  }
  function question(by, text, key) {
    turn = key;
    lastQuestion = text;
    el('Asker').textContent = by;
    el('Asked').textContent = text;
    el('Speaker').textContent = el('Spoken').textContent = '';
    el('Reply').value = '';
    show('Exchange', true);
    say(host ? 'Review the answer before sharing it.' : other + ' can review your question and approve a reply.');
    controls();
  }
  function caption(text) {
    el('Speaker').textContent = agentName + ' · AI';
    el('Spoken').textContent = text;
    show('Exchange', true);
    speaking(true);
    if (ownTurn && el('Listen').checked && !microphone && !openingMic && dictation?.listen) {
      listener = new AbortController();
      const {signal} = listener;
      void dictation.listen({signal, interrupt, report:message => {
        if (!signal.aborted) el('Listening').textContent = message;
      }});
    }
    say(host ? 'Sharing the approved reply with ' + other + '.' : other + ' approved this reply.');
    controls();
  }
  function finishTurn(skipped) {
    ownTurn = false;
    const key = turn;
    turn = lastQuestion = null;
    el('Reply').value = '';
    cancelJob();
    if (skipped) {
      show('Exchange',false);
      say('Question skipped. You can ask another question.');
    } else say('You can ask another question.');
    if (host && key) send({type:skipped?'skip':'quiet',id:inviteID,turn:key});
  }
  el('Skip').onclick = () => {
    if (host && stage === 'joined' && lastQuestion && activeJob?.kind !== 'speech') finishTurn(true);
  };
  function receive(msg) {
    if (!connected || closed || !msg || typeof msg !== 'object') return;
    if (msg.type === 'hello' && !other) {
      const name = clean(msg.name);
      if (!name || name.length > 36) return shutdown('Invalid participant name.');
      other = name;
      setIdentity('Remote',other);
      controls();
      return;
    }
    if (!other) return;
    if (msg.type === 'mic') { el('RemoteMic').textContent = msg.enabled === true ? 'Call mic on' : 'Call mic off'; return; }
    if (!host && awaitingRemoval && msg.id === awaitingRemoval && ['removed','remove'].includes(msg.type)) {
      clearTimeout(removalTimer);
      awaitingRemoval = null;
      remoteGain.gain.value = 1;
      return;
    }
    if (awaitingRemoval) return;
    if (!host && msg.type === 'invite' && stage === 'absent' && typeof msg.id === 'string' && /^[0-9a-f-]{36}$/.test(msg.id)) {
      agentName = clean(msg.name).slice(0,60);
      if (!agentName) return;
      inviteID = msg.id;
      stage = 'pending';
      el('ConsentTitle').textContent = 'Allow ' + agentName + ' (AI) to join?';
      say(other + ', the organizer, invited an AI companion.');
      controls();
      return;
    }
    if (!inviteID || msg.id !== inviteID) return;
    if (msg.type === 'remove') {
      resetPartner('The AI has left. Your call is still connected.');
      if (host) send({type:'removed',id:msg.id});
      return;
    }
    if (msg.type === 'allow' && host && stage === 'pending') return void admit(inviteID);
    if (msg.type === 'joined' && !host && stage === 'starting') return joined();
    if (stage !== 'joined') return;
    if (typeof msg.turn !== 'string' || !/^[0-9a-f-]{36}$/.test(msg.turn)) return;
    if (host && msg.type === 'interrupt' && turn === msg.turn && activeJob?.started) {
      interrupt();
      return;
    }
    if (host && msg.type === 'ask') {
      const text = clean(msg.text);
      // Do not interrupt the host's private question review or answer.
      const editing = dictation?.active || el('Question').value.trim() || el('Reply').value.trim();
      if (turn || activeJob || editing || !text || text.length > 1600) {
        send({type:'declined',id:inviteID,turn:msg.turn});
        return;
      }
      question(other, text, msg.turn);
      if (!send({type:'busy',id:inviteID,turn})) return;
      if (el('AutoDraft').checked) el('Draft').click();
      return;
    }
    if (host) return;
    if (msg.type === 'busy' && msg.turn !== turn) {
      dictation?.cancel();
      if (lastQuestion) el('Question').value = lastQuestion;
      lastQuestion = null;
      ownTurn = false;
      stopListening();
      turn = msg.turn;
      // No question accompanies an organizer's private turn. Do not pair a
      // new caption with the guest's previous question.
      el('Asked').textContent = el('Asker').textContent = '';
      show('Exchange',false);
      say(other + ' is preparing a private reply.');
      controls();
    }
    if (turn !== msg.turn) return;
    if (msg.type === 'declined') {
      if (lastQuestion) el('Question').value = lastQuestion;
      finishTurn(true);
      say(other + ' is busy. Send your question again when ready.');
    } else if (msg.type === 'answer' && !el('Room').hasAttribute('data-speaking') && clean(msg.text)) caption(clean(msg.text).slice(0,1200));
    else if (msg.type === 'quiet' || msg.type === 'skip') finishTurn(msg.type === 'skip');
  }
  el('AskForm').onsubmit = e => {
    e.preventDefault();
    const text = clean(el('Question').value);
    if (!text || stage !== 'joined' || el('Ask').disabled) return;
    el('Question').value = '';
    ownTurn = true;
    question(host ? me + ' · Private question' : me,text,crypto.randomUUID());
    // A host question stays private. Only a guest submits text over the wire.
    send(host ? {type:'busy',id:inviteID,turn} : {type:'ask',id:inviteID,turn,text});
  };
  el('Add').onclick = () => {
    const task = el('Tasks').value;
    if (!task) return;
    const field = el('Context');
    const updated = [field.value,task].filter(Boolean).join('\n');
    if (updated.length > field.maxLength) return fail('Shorten the context before adding this item.');
    field.value = updated;
    el('Tasks').selectedIndex = 0;
  };
  el('Reply').oninput = () => { discard(); controls(); };
  function startJob(kind) {
    fail('');
    activeJob = {kind, controller:new AbortController()};
    controls();
    return activeJob;
  }
  el('Draft').onclick = async () => {
    if (!host || stage !== 'joined' || !lastQuestion || activeJob) return;
    discard();
    const job = startJob('draft');
    el('Draft').textContent = 'Drafting on this device…';
    try {
      const answer = await partner.draft(lastQuestion,el('Context').value,job.controller.signal);
      if (activeJob !== job) return;
      el('Reply').value = trimEchoedGreeting(lastQuestion, answer, agentName);
      el('Notes').open = false;
      say('Review the details. Nothing has been spoken yet.');
      cancelJob();
      const text = el('Reply').value.trim();
      if (partner.prepare && text && text.length <= el('Reply').maxLength) {
        const controller = new AbortController();
        warm = {text, controller, promise:partner.prepare({ctx,text,signal:controller.signal}).catch(()=>null)};
      }
    } catch (e) { if (activeJob === job) fail(e.message); }
    finally { if (activeJob === job) cancelJob(); }
  };
  el('Speak').onclick = async () => {
    const text = el('Reply').value.trim();
    if (!host || stage !== 'joined' || !text || activeJob || dictation?.active) return;
    if (text.length > el('Reply').maxLength) return fail('Shorten the reply before speaking.');
    if (!turn) {
      turn = crypto.randomUUID();
      if (!send({type:'busy',id:inviteID,turn})) return;
    }
    const job = startJob('speech');
    say('Preparing the approved answer…');
    try {
      job.output = ctx.createGain();
      job.output.connect(mix);
      const prepared = warm?.text === text ? warm.promise : null;
      await partner.speak({ctx,mix:job.output,avatar,text,prepared,signal:job.controller.signal,started:()=>{
        if (activeJob !== job || job.controller.signal.aborted || stage !== 'joined' || el('Reply').value.trim() !== text ||
            !send({type:'answer',id:inviteID,turn,text})) throw Error('Call closed.');
        job.started = true;
        caption(text);
      }});
    } catch (e) { if (activeJob === job && !job.controller.signal.aborted) fail(e.message); }
    finally {
      if (activeJob === job) {
        if (job.started || !lastQuestion) finishTurn(false);
        else cancelJob();
      }
    }
  };
  el('Stop').onclick = () => {
    if (activeJob?.kind !== 'speech') return;
    if (activeJob.started || !lastQuestion) finishTurn(false);
    else cancelJob();
    say('Speech stopped.');
  };
  dialog.showModal();
}
