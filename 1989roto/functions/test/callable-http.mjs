// Serve the actual onCall HTTP wrapper to the real browser SDK in the demo Auth/RTDB test.
// Unlike calling handler.run(), this exercises the region path, CORS and session transport.
import assert from 'node:assert/strict';
import express from 'express';
import {deleteApp,getApp} from 'firebase-admin/app';
import {getAuth} from 'firebase-admin/auth';

export async function localSubmissionService(){
  assert.equal(process.env.GCLOUD_PROJECT,'demo-1989');
  assert.match(process.env.FIREBASE_AUTH_EMULATOR_HOST||'',/^(localhost|127\.0\.0\.1):9099$/);
  assert.match(process.env.FIREBASE_DATABASE_EMULATOR_HOST||'',/^(localhost|127\.0\.0\.1):9000$/);
  process.env.FIREBASE_CONFIG=JSON.stringify({projectId:'demo-1989',databaseURL:'https://demo-1989.firebaseio.com'});
  const {submitOverlayV2}=await import('../index.js');
  const path='/demo-1989/europe-west1/submitOverlayV2',app=express();
  app.all(path,express.json(),submitOverlayV2);
  const server=await new Promise((resolve,reject)=>{const s=app.listen(0,'127.0.0.1',()=>resolve(s));s.once('error',reject)});
  return {
    port:server.address().port,
    async seedDisplayClaim(uid,githubId,login){
      // The production handler requires a verified GitHub login. Set only this display
      // claim in demo Auth rather than contacting GitHub for a simulated provider ID.
      const auth=getAuth(),user=await auth.getUser(uid);
      assert.equal(user.providerData.find(p=>p.providerId==='github.com')?.uid,githubId);
      await auth.setCustomUserClaims(uid,{...user.customClaims,rotoGithubId:githubId,rotoGithubLogin:login});
    },
    async close(){await new Promise(resolve=>server.close(resolve));await deleteApp(getApp());}
  };
}
