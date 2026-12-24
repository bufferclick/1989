// Serve the actual onCall HTTP wrapper to the real browser SDK in the demo Auth/RTDB test.
// Unlike calling handler.run(), this exercises the region path, CORS and session transport.
import assert from 'node:assert/strict';
import express from 'express';
import {deleteApp,getApp} from 'firebase-admin/app';
import {getAuth} from 'firebase-admin/auth';

export async function localAccountAdmin(){
  assert.equal(process.env.GCLOUD_PROJECT,'demo-1989');
  assert.match(process.env.FIREBASE_AUTH_EMULATOR_HOST||'',/^(localhost|127\.0\.0\.1):9099$/);
  assert.match(process.env.FIREBASE_DATABASE_EMULATOR_HOST||'',/^(localhost|127\.0\.0\.1):9000$/);
  process.env.FIREBASE_CONFIG=JSON.stringify({projectId:'demo-1989',databaseURL:'https://demo-1989.firebaseio.com'});
  const {listSiteAccounts,registrationBlock}=await import('../index.js');
  const app=express(); // No submission, review or likes function is served in this test.
  for(const [name,fn] of Object.entries({listSiteAccounts,registrationBlock}))app.all('/demo-1989/europe-west1/'+name,express.json(),fn);
  const server=await new Promise((resolve,reject)=>{const s=app.listen(0,'127.0.0.1',()=>resolve(s));s.once('error',reject)});
  return {
    port:server.address().port,
    async directoryFixtures(){
      const imported=await getAuth().importUsers([
        {uid:'wire-moderator',email:'moderator@example.test',providerData:[{providerId:'github.com',uid:'266074872',displayName:'Moderator',email:'moderator@example.test'}]},
        {uid:'wire-auth-only',providerData:[{providerId:'github.com',uid:'9090'}]}]);
      assert.equal(imported.successCount,2);
    },
    async close(){await getAuth().deleteUsers(['wire-moderator','wire-auth-only']);await new Promise(resolve=>server.close(resolve));await deleteApp(getApp());}
  };
}
