/** Keep whole recent turns inside both the chat and saved-memory contracts.
 * This is a character budget, not a model token-window estimate.
 */
export function recentContext(messages, pending=false){
  const budget=pending?32000:24000, maxPairs=11;
  if(!Array.isArray(messages)||messages.length%2!==Number(pending))throw Error('Invalid conversation sequence.');
  const end=messages.length-Number(pending);
  let start=end, used=0;
  const valid=(m,role)=>m?.role===role&&typeof m.content==='string'&&m.content.length>0&&Array.from(m.content).length<=12000;
  if(pending){const m=messages[end];if(!valid(m,'user'))throw Error('Enter a message of up to 12,000 characters.');used=Array.from(m.content).length;}
  for(let pairs=0;start>=2&&pairs<maxPairs;pairs++){
    const user=messages[start-2], assistant=messages[start-1];
    if(!valid(user,'user')||!valid(assistant,'assistant'))throw Error('Invalid conversation turn.');
    const length=Array.from(user.content).length+Array.from(assistant.content).length;
    if(used+length>budget)break;
    used+=length;start-=2;
  }
  return {messages:messages.slice(start),omitted:start/2};
}
