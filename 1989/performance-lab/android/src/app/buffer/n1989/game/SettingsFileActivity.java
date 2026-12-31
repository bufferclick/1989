package app.buffer.n1989.game;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import java.io.*;
import java.security.MessageDigest;
import java.util.Locale;
import java.util.Properties;

/** No intent filter or implicit source. Only the specific manager installation that signed this
 * global game may ask it to access the single SAF URI explicitly chosen by that user. */
public final class SettingsFileActivity extends Activity {
    @Override protected void onCreate(Bundle saved){
        super.onCreate(saved);setResult(RESULT_CANCELED);
        final Properties config=ownedConfig();if(config==null){finish();return;}
        if("app.buffer.n1989.RESET_RENDERER".equals(getIntent().getAction())){
            boolean reset=getSharedPreferences(PlayerPanel.STORE,0).edit().putString("renderer",RendererChoice.AUTO).remove("gfx.awaitingFrame").commit();
            if(reset)setResult(RESULT_OK);finish();return;
        }
        final Uri uri=getIntent().getData();final boolean save="app.buffer.n1989.EXPORT_GLOBAL".equals(getIntent().getAction());
        if(uri==null||!"content".equals(uri.getScheme())||(!save&&!"app.buffer.n1989.IMPORT_GLOBAL".equals(getIntent().getAction())) ){finish();return;}
        new Thread(()->{
            String message,imported=null;boolean ok=false;
            try{
                SharedPreferences p=GameSession.unityStore(this,false);
                if(p==null)throw new IOException("Open and close your global game once before transferring settings.");
                if(save){
                    String layout=getSharedPreferences(PlayerPanel.STORE,0).getString(LiveHud.STORE_KEY,getIntent().getStringExtra("betterControls"));byte[] json=GlobalSettings.encode(p,layout);try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new IOException();out.write(json);}
                    int excluded=GlobalSettings.excluded(p);message="Saved global.settings."+(layout==null?"":" Better Controls layout included.")+(excluded==0?"":" "+excluded+" unrecognized or runtime entries were not exported.");
                }else{
                    try(InputStream in=getContentResolver().openInputStream(uri)){if(in==null)throw new IOException();imported=GlobalSettings.stage(this,in,p,getIntent().getBooleanExtra("supportsBetterControls",false));}
                    message="Imported global.settings. Close and reopen the global game to apply it.";
                }
                ok=true;
            }catch(Exception ignored){message=save?"Could not save the global game settings. Your game was not changed.":"Not a compatible global.settings file, or the game has no saved settings yet. Nothing was imported.";}
            final String text=message,profile=imported;final boolean success=ok,withLayout=ok&&save&&(getIntent().hasExtra("betterControls")||getSharedPreferences(PlayerPanel.STORE,0).contains(LiveHud.STORE_KEY));runOnUiThread(()->{if(isDestroyed())return;setResult(success?RESULT_OK:RESULT_CANCELED,new Intent().putExtra("message",text).putExtra("betterControls",profile).putExtra("exportedBetterControls",withLayout).putExtra("liveLayout",Boolean.parseBoolean(config.getProperty("better","false"))));finish();});
        },"1989 settings document").start();
    }
    private Properties ownedConfig(){
        try(InputStream in=getAssets().open("1989-game.properties")){
            Properties c=new Properties();c.load(in);String caller=getCallingPackage();if(caller==null||!caller.equals(c.getProperty("settingsManager")))return null;
            android.content.pm.Signature[] signers=android.os.Build.VERSION.SDK_INT>=28
                ? getPackageManager().getPackageInfo(caller,PackageManager.GET_SIGNING_CERTIFICATES).signingInfo.getApkContentsSigners()
                : getPackageManager().getPackageInfo(caller,PackageManager.GET_SIGNATURES).signatures;
            if(signers==null || signers.length!=1)return null;StringBuilder hex=new StringBuilder();for(byte v:MessageDigest.getInstance("SHA-256").digest(signers[0].toByteArray()))hex.append(String.format(Locale.ROOT,"%02x",v&255));return hex.toString().equals(c.getProperty("settingsSigner"))?c:null;
        }catch(Exception invalid){return null;}
    }
}
