import {HttpsError} from 'firebase-functions/v2/https';
const fail=(code,message)=>{throw new HttpsError(code,message)};

// Caller and target are already authorized by the callable. Use only the Auth hook’s
// trusted observation, never an address, forwarded header, or hash supplied by a browser.
export async function changeRegistrationBlock(db,{target,action,by,observedAt},verifyHook) {
  const block=db.ref(`private/registrationBlocks/${target}`);
  if(action==='remove'){await block.remove();return {blocked:false};}
  if(!['status','block'].includes(action))fail('invalid-argument','Unknown registration action.');
  const existing=(await block.get()).exists();
  if(existing) return {blocked:true,observedAt:0};
  const last=(await db.ref(`private/lastNetwork/${target}`).get()).val(),now=Date.now();
  const recent=Number.isSafeInteger(last?.at) && last.at<=now && last.at>=now-30*86400000 && /^[0-9a-f]{64}$/.test(last.key);
  const canBlock=Boolean(recent && await verifyHook());
  if(action==='status')return {blocked:false,canBlock,observedAt:recent ? last.at : 0};
  if(!canBlock || last.at!==observedAt)fail('failed-precondition','The network observation or registration hook could not be confirmed. Reopen the control.');
  await block.set({key:last.key,at:now,by}); // Never return a raw address or its keyed identifier.
  return {blocked:true};
}
