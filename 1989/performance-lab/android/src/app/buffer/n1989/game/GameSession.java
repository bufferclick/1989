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
    final int award;
    private final SharedPreferences player;

    GameSession(Context c) {
        Properties config = new Properties();
        try (InputStream in = c.getAssets().open("1989-game.properties")) { config.load(in); }
        catch (IOException e) { throw new IllegalStateException("Missing signed game configuration", e); }
        meter = "true".equals(config.getProperty("meter"));
        saturation = Float.parseFloat(config.getProperty("saturation"));
        award = Integer.parseInt(config.getProperty("award"));
        if (!(saturation >= 0 && saturation <= 3 && award >= 0 && award <= 1000))
            throw new IllegalStateException("Invalid signed game configuration");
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

    boolean awardGold() {
        if (award == 0) return false;
        try {
            int current = player.getInt("Coins", 0);
            return current >= 0 && player.edit().putInt("Coins", Math.addExact(current, award)).commit();
        } catch (ArithmeticException | ClassCastException incompatible) { return false; }
    }
}
