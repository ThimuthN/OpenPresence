const allowedCharacters=new Set(['nova','miso','orbit','aster']);
const allowedStates=new Set(['idle','thinking','speaking','recording','requesting','transcribing','preparing','meeting-speaking']);
export function presentationFrame({character,name,accent,state,mouth,reduced}){
  return {character:allowedCharacters.has(character)?character:'nova',name:String(name||'AI companion').slice(0,60),accent:/^#[0-9a-f]{6}$/i.test(accent)?accent:'#a9f5c2',state:allowedStates.has(state)?state:'idle',mouth:state==='speaking'&&Number.isFinite(mouth)?Math.max(0,Math.min(1,mouth)):0,reduced:!!reduced};
}
export function validFrame(f){return !!f&&allowedCharacters.has(f.character)&&allowedStates.has(f.state)&&typeof f.name==='string'&&f.name.length<=60&&/^#[0-9a-f]{6}$/i.test(f.accent)&&typeof f.mouth==='number'&&f.mouth>=0&&f.mouth<=1&&typeof f.reduced==='boolean'}
