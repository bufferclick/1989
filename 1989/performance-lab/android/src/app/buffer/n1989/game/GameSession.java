package app.buffer.n1989.game;

import android.content.Context;
import android.content.SharedPreferences;
import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/** Only in the locally signed 1.3.3 game. No external storage, other app, account,
 * purchase flag, achievement or user-selected preference name is accessed here. */
final class GameSession {
    final boolean meter;
    final float saturation;
    final org.json.JSONObject menu;
    final boolean needsImage;
    private final SharedPreferences player;

    GameSession(Context c) {
        Properties config = new Properties();
        try (InputStream in = c.getAssets().open("1989-game.properties")) { config.load(in); }
        catch (IOException e) { throw new IllegalStateException("Missing signed game configuration", e); }
        meter = "true".equals(config.getProperty("meter"));
        saturation = Float.parseFloat(config.getProperty("saturation"));
        String encoded=config.getProperty("menu", "");
        try {
            menu=encoded.isEmpty()?null:new org.json.JSONObject(new String(android.util.Base64.decode(encoded,android.util.Base64.NO_WRAP),java.nio.charset.StandardCharsets.UTF_8));
            boolean image=meter || saturation!=1f;
            if(menu!=null){org.json.JSONArray buttons=menu.getJSONArray("buttons");for(int i=0;i<buttons.length();i++)image |= !"addGold".equals(buttons.getJSONObject(i).getString("action"));}
            needsImage=image;
        }catch(org.json.JSONException bad){throw new IllegalStateException("Invalid signed menu",bad);}
        if (!(saturation>=0 && saturation<=3))throw new IllegalStateException("Invalid colour setting");
        player = c.getSharedPreferences(c.getPackageName()+".v2.playerprefs", Context.MODE_PRIVATE);
        // Run before Unity creates its cached PlayerPrefs. Reset exactly the six controls,
        // once per new sign, NOT each time Android resumes or recreates the activity.
        String generation = config.getProperty("layoutGeneration", "");
        SharedPreferences bookkeeping = c.getSharedPreferences("1989-build", Context.MODE_PRIVATE);
        if (!generation.isEmpty() && !generation.equals(bookkeeping.getString("layoutGeneration", null))) {
            SharedPreferences.Editor edit = player.edit();
            for (String key : new String[]{"Crouch", "Drop", "Use", "Settings", "Joystick", "Main"})
                edit.remove(key+"X").remove(key+"Y");
            if (edit.commit()) bookkeeping.edit().putString("layoutGeneration", generation).apply();
        }
    }

    boolean awardGold(int award) {
        if (award<1 || award>1000) return false;
        try {
            int current = player.getInt("Coins", 0);
            return current >= 0 && player.edit().putInt("Coins", Math.addExact(current, award)).commit();
        } catch (ArithmeticException | ClassCastException incompatible) { return false; }
    }
}
