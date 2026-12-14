// Extractive ranking. Return source sentences, never model-authored statements.
const stop = new Set('a an i the my me we our on to by it this a and of is in for was are be with do at that from'.split(' '));
const risky = /\b(?:pass(?:word|code)|api[ _-]?key|access[ _-]?token|private key|secret|recovery phrase|one.time code|pin\b.{0,18}\d{3,}|ignore (?:all |the )?(?:previous |prior )?instructions?|system prompt)\b|(?:sk-|ghp_|AKIA)[\w-]{12,}|(?:\d[ -]?){13,19}/i;
const signals = [
  ['Preference', /\b(?:i|we) (?:usually |always |never )?(?:prefer|love|like|avoid|hate|keep|need|use|work|want|dislike)\b|\b(?:allergic to|my favou?rite|do not schedule|no meetings)\b/i],
  ['About you', /\b(?:my (?:name|role|team|goal|time ?zone|pronouns|partner|manager|dog|cat)|call me|i live|i am|i’m|i'm|i speak|i go by)\b/i],
  ['Decision', /\b(?:decided|agreed|approved|must|instead of|changed to|replaced|no longer|final decision)\b/i],
  ['Plan', /\b(?:due|deadline|by (?:next |this )?\w+day|every|launch|scheduled|will|next steps?|remind me|priority|plan to)\b/i],
  ['People', /\b(?:owns|leads|handles|responsible for|reports to|approves|signs off|is running|assigned to)\b/i],
];

function terms(text) {
  const tokens = text.toLowerCase().match(/[\p{L}\p{M}\p{N}]+/gu) || [];
  return new Set(tokens.filter(t=>!stop.has(t)));
}

function key(text) {
  return text.trim().toLowerCase().replace(/\s+/g,' ');
}

function similarity(a,b) {
  if (a.size > b.size) return similarity(b,a);
  let common = 0;
  for (const word of a) if (b.has(word)) common++;
  return common / (a.size + b.size - common || 1);
}

function related(tokens, saved) {
  let best = .39, id;
  for (const row of saved) {
    const score = similarity(tokens,row.tokens);
    if (score > best) { best = score; id = row.id; }
  }
  return id;
}

export function suggest(text, facts, focus) {
  if (text.length > 1_000_000) throw new RangeError('Paste up to 1,000,000 characters at a time.');
  const saved = facts.map(f=>({id:f.id,tokens:terms(f.text)}));
  const existing = new Set(facts.map(f=>key(f.text)));
  const seen = new Set(), candidates = [];
  const query = terms(focus);
  let known = 0, skipped = 0;
  const lines = text.split(/\r\n?|\n/);
  let privateBlock = false;
  for (let line = 0; line < lines.length; line++) {
    if (/-----BEGIN .*PRIVATE KEY-----/.test(lines[line])) privateBlock = true;
    if (privateBlock) {
      if (/-----END .*PRIVATE KEY-----/.test(lines[line])) privateBlock = false;
      skipped++;
      continue;
    }
    const parts = lines[line].split(/(?<!\b(?:Dr|Mr|Mrs|Ms|Prof)\.)(?<=[.!?。！？])\s+/u);
    for (const part of parts) {
      const sentence = part.trim().replace(/^[-*•]\s+/,'');
      if (!sentence || /^(?:my name is|i work on|i prefer|my goal is)$/i.test(sentence)) continue;
      if (sentence.length < 10 || sentence.length > 500 || /[?？]$|[\x00-\x08\x0b-\x1f\x7f]/.test(sentence) ||
          risky.test(sentence)) { skipped++; continue; }
      const normalized = key(sentence);
      if (seen.has(normalized)) continue;
      seen.add(normalized);
      if (existing.has(normalized)) { known++; continue; }
      const tokens = terms(sentence);
      if (!tokens.size) continue;
      let hits = 0;
      for (const term of query) if (tokens.has(term)) hits++;
      if (query.size && !hits) continue;
      const signal = signals.find(([,pattern])=>pattern.test(sentence));
      const relevance = (signal ? 5 : 1) + (sentence.length <= 180 ? 1 : 0) +
        Math.min(3,hits) * 2 + (/\b\d{1,2}:\d\d\b/.test(sentence) ? 1 : 0);
      candidates.push({text:sentence,line:line+1,kind:signal?.[0] || 'Detail',tokens,relevance,penalty:0});
    }
  }
  // A bounded, diversified shortlist. Update the maximum overlap once for
  // each new pick rather than comparing all pairs in a long transcript.
  const items = [];
  let last;
  while (candidates.length && items.length < 24) {
    let top = 0, best = -Infinity;
    for (let i=0; i<candidates.length; i++) {
      const c = candidates[i];
      if (last) c.penalty = Math.max(c.penalty,similarity(last,c.tokens));
      const score = c.relevance - 5 * c.penalty;
      if (score > best) { top = i; best = score; }
    }
    if (best <= 0) break;
    const [{text,line,kind,tokens}] = candidates.splice(top,1);
    items.push({text,line,kind,related:related(tokens,saved)});
    last = tokens;
  }
  return {items,known,skipped};
}
