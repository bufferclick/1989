package app.buffer.n1989.game;

import android.content.Context;
import android.content.SharedPreferences;
import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/** Only in the locally signed 1.3.3 game. No external storage, other app, account,
 * purchase flag, achievement or user-selected preference name is accessed here. */
final class GameSession {
    final boolean meter,better,buttonDrag,dynamicStick,rooms;
    final org.json.JSONArray catalogue;
    final String manager,profile,layout;final HudGeometry geometry;
    final float saturation;
    final org.json.JSONObject menu;
    final boolean needsImage;
    private static final String UNITY_STORE = ".v2.playerprefs";
    private final Context context;

    // A rebranded installation can still use the original Unity application identifier
    // for its store name. Resolve only Unity’s ordinary preferences INSIDE this game.
    static SharedPreferences unityStore(Context context, boolean allowNew) {
        java.io.File dir=new java.io.File(context.getDataDir(), "shared_prefs");
        String[] stores=dir.list((d,n)->n.endsWith(UNITY_STORE+".xml"));
        if(stores!=null && stores.length>1){
            // Prefer playing with no adapter write over guessing a store or crashing on
            // launch. Never combine, rename or delete an older game's preferences.
            android.util.Log.w("RotoLocalGame", "Multiple Unity stores; leaving game preferences unchanged");
            return null;
        }
        if(!allowNew && (stores==null || stores.length!=1))return null;
        String name=stores!=null && stores.length==1 ? stores[0].substring(0,stores[0].length()-4) : context.getPackageName()+UNITY_STORE;
        return context.getSharedPreferences(name,Context.MODE_PRIVATE);
    }

    GameSession(Context c) {
        Properties config = new Properties();
        try (InputStream in = c.getAssets().open("1989-game.properties")) { config.load(in); }
        catch (IOException e) { throw new IllegalStateException("Missing signed game configuration", e); }
        manager=config.getProperty("manager", "");profile=config.getProperty("profile", "global");
        layout=config.getProperty("hudSeed","");better=Boolean.parseBoolean(config.getProperty("better","false"));
        rooms=Boolean.parseBoolean(config.getProperty("rooms","false"));
        buttonDrag="true".equals(config.getProperty("buttonDrag"));dynamicStick="true".equals(config.getProperty("dynamicStick"));
        meter = "true".equals(config.getProperty("meter"));
        saturation = Float.parseFloat(config.getProperty("saturation"));
        String encoded=config.getProperty("menu", "");
        try {
            geometry=better||buttonDrag||dynamicStick?new HudGeometry(new org.json.JSONObject(new String(android.util.Base64.decode(config.getProperty("geometry",""),0),java.nio.charset.StandardCharsets.UTF_8))):null;
            catalogue=new org.json.JSONArray(new String(android.util.Base64.decode(config.getProperty("catalogue","W10="),android.util.Base64.NO_WRAP),java.nio.charset.StandardCharsets.UTF_8));
            menu=encoded.isEmpty()?null:new org.json.JSONObject(new String(android.util.Base64.decode(encoded,android.util.Base64.NO_WRAP),java.nio.charset.StandardCharsets.UTF_8));
            boolean image=meter || saturation!=1f;
            if(menu!=null){org.json.JSONArray buttons=menu.getJSONArray("buttons");for(int i=0;i<buttons.length();i++)image |= !"addGold".equals(buttons.getJSONObject(i).getString("action"));}
            needsImage=image;
        }catch(org.json.JSONException bad){throw new IllegalStateException("Invalid signed menu",bad);}
        if (!(saturation>=0 && saturation<=3))throw new IllegalStateException("Invalid colour setting");
        context=c.getApplicationContext();
        // The in-place Android update keeps Unity's own data, including the six
        // custom-anchor selectors, their coordinates and the sensitivity slider.
        // Never write preferences just because a new copy was signed. Only an
        // explicit document import can replace them, before Unity caches PlayerPrefs.
        if(config.containsKey("settingsManager"))GlobalSettings.applyPending(context,unityStore(context,false));
    }

    boolean awardGold(int award) {
        if (award<1 || award>1000) return false;
        try {
            SharedPreferences player=unityStore(context,true);
            if(player==null)return false;
            // Stock Shop prices and the displayed balance are floats, although the button
            // grants a whole amount. A Java integer entry is not a Unity float preference.
            float current;
            try { current=player.getFloat("Coins",0f); }
            catch(ClassCastException oldInt){current=player.getInt("Coins",0);}
            float next=current+award;
            if(!Float.isFinite(current) || current<0 || next-current!=award)return false;
            boolean saved=player.edit().putFloat("Coins",next).commit();
            android.util.Log.i("RotoLocalGame", "Local float credit committed="+saved);
            return saved;
        } catch (ClassCastException | IllegalStateException incompatible) {return false;}
    }
}
