package com.buffer.grannylegacyrm;

import android.content.SharedPreferences;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

/**
 * One activity that renders every secondary screen of the main menu:
 * play, continue, shop, achievements, leaderboards, settings, options, credits, news.
 */
public class SubScreenActivity extends AppCompatActivity {

    public static final String EXTRA_SCREEN = "screen";

    private SharedPreferences prefs;
    private LinearLayout content;

    // ---- data ported from the Rust edition ------------------------------
    private static final String[] ACHIEVEMENTS = {
            "First Escape — Escape the house for the first time",
            "Silent Steps — Finish a night without being heard",
            "Trap Master — Kill Granny with a trap",
            "Speedrunner — Escape in under 2 minutes",
            "Collector — Find all hidden items in one run",
            "Lava Survivor — Escape on Lava Mode",
            "Night Owl — Clear all 5 difficulty levels",
            "Untouchable — Never get caught in a full game",
            "Coin Hoarder — Save up 10,000 coins",
            "Skin Deep — Unlock every Granny skin",
    };

    private static final String[][] SHOP_ITEMS = {
            {"Extra Traps", "500", "Unlocks bear traps and crossbow bolts"},
            {"Lava Mode", "1500", "The floor is lava... good luck"},
            {"Granny Skins", "800", "Classic, Mummy, Skeleton, Demon"},
            {"Coin Doubler", "2000", "Earn 2x coins on every escape"},
    };

    private static final String[] LEADERBOARD_NAMES = {
            "Buffer", "xX_GrannySlayer_Xx", "NightEscape", "TrapKing",
            "SilentFoot", "RustLover", "CookieMonster", "NoSleep77",
    };
    private static final int[] LEADERBOARD_TIMES = {73, 88, 95, 101, 114, 129, 142, 160};

    private static final String[] LANGUAGES = {"English", "Español", "Français", "Deutsch", "Português"};
    private static final String[] DIFFICULTIES = {"Easy", "Normal", "Hard", "Extreme", "Impossible", "Hollow"};

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_subscreen);

        prefs = getSharedPreferences("granny_lrmp", MODE_PRIVATE);
        content = findViewById(R.id.sub_content);
        TextView title = findViewById(R.id.sub_title);
        Button back = findViewById(R.id.btn_back);
        back.setOnClickListener(v -> finish());

        String screen = getIntent().getStringExtra(EXTRA_SCREEN);
        if (screen == null) screen = "play";

        switch (screen) {
            case "play":         renderPlay(title); break;
            case "continue":     renderContinue(title); break;
            case "shop":         renderShop(title); break;
            case "achievements": renderAchievements(title); break;
            case "leaderboards": renderLeaderboards(title); break;
            case "settings":     renderSettings(title); break;
            case "options":      renderOptions(title); break;
            case "credits":      renderCredits(title); break;
            case "news":         renderNews(title); break;
            default:             renderPlay(title); break;
        }
    }

    private void setTitle(TextView t, String s) { t.setText(s); }

    private TextView addText(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTextColor(getColor(R.color.bone_white));
        tv.setTextSize(15);
        int p = dp(14);
        tv.setPadding(p, p / 2, p, p / 2);
        content.addView(tv);
        return tv;
    }

    private Button addButton(String label, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(label);
        b.setBackgroundResource(R.drawable.menu_button_selector);
        b.setTextColor(getColor(R.color.bone_white));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(8);
        b.setLayoutParams(lp);
        b.setOnClickListener(l);
        content.addView(b);
        return b;
    }

    private int dp(int v) { return Math.round(getResources().getDisplayMetrics().density * v); }

    // ---- screens ---------------------------------------------------------

    private void renderPlay(TextView title) {
        setTitle(title, getString(R.string.btn_play));
        addText(getString(R.string.play_notready_title));
        addText(getString(R.string.play_notready_body));
        addButton(getString(R.string.back), v -> finish());
    }

    private void renderContinue(TextView title) {
        setTitle(title, getString(R.string.btn_continue));
        int best = prefs.getInt("best_time", -1);
        if (best < 0) {
            addText("No saved game yet.\nPress PLAY to start your first night.");
        } else {
            addText("Saved run found:\nBest escape time: " + best + "s\nCoins: " + prefs.getInt("coins", 0));
        }
        addText("(Gameplay arrives in a future update.)");
    }

    private void renderShop(TextView title) {
        setTitle(title, getString(R.string.btn_shop));
        int coins = prefs.getInt("coins", 0);
        addText("Coins: " + coins);
        for (String[] item : SHOP_ITEMS) {
            addButton(item[0] + "  —  " + item[1] + " coins", v -> {
                Toast.makeText(this, "Purchase locked until gameplay update", Toast.LENGTH_SHORT).show();
            });
            addText(item[2]);
        }
    }

    private void renderAchievements(TextView title) {
        setTitle(title, getString(R.string.btn_achievements));
        int unlocked = prefs.getInt("trophy_count", 0);
        addText("Trophies: " + unlocked + " / " + ACHIEVEMENTS.length);
        for (String a : ACHIEVEMENTS) {
            addText("\u25A0  " + a);
        }
    }

    private void renderLeaderboards(TextView title) {
        setTitle(title, getString(R.string.btn_leaderboards));
        addText("Fastest Escapes (all difficulties)");
        for (int i = 0; i < LEADERBOARD_NAMES.length; i++) {
            addText("#" + (i + 1) + "  " + LEADERBOARD_NAMES[i] + "  —  " + LEADERBOARD_TIMES[i] + "s");
        }
    }

    private void renderSettings(TextView title) {
        setTitle(title, getString(R.string.btn_settings));

        addText(getString(R.string.set_difficulty));
        final TextView diffLabel = addText(DIFFICULTIES[prefs.getInt("difficulty_idx", 1)]);
        addButton("Change Difficulty", v -> {
            int next = (prefs.getInt("difficulty_idx", 1) + 1) % DIFFICULTIES.length;
            prefs.edit().putInt("difficulty_idx", next).apply();
            diffLabel.setText(DIFFICULTIES[next]);
        });

        final boolean lava = prefs.getBoolean("lava_mode", false);
        addButton("Lava Mode : " + (lava ? "On" : "Off"), v -> {
            boolean nv = !prefs.getBoolean("lava_mode", false);
            prefs.edit().putBoolean("lava_mode", nv).apply();
            recreate();
        });

        final boolean cb = prefs.getBoolean("colorblind", false);
        addButton("Colorblind Assist : " + (cb ? "On" : "Off"), v -> {
            prefs.edit().putBoolean("colorblind", !cb).apply();
            recreate();
        });

        final boolean skip = prefs.getBoolean("shop_skip", false);
        addButton("Shop Skip Animations : " + (skip ? "On" : "Off"), v -> {
            prefs.edit().putBoolean("shop_skip", !skip).apply();
            recreate();
        });
    }

    private void renderOptions(TextView title) {
        setTitle(title, getString(R.string.btn_options));

        addVolumeRow(getString(R.string.set_volume_master), "vol_master");
        addVolumeRow(getString(R.string.set_volume_music), "vol_music");
        addVolumeRow(getString(R.string.set_volume_sfx), "vol_sfx");

        addText(getString(R.string.set_language));
        final TextView langLabel = addText(LANGUAGES[prefs.getInt("language_idx", 0)]);
        addButton("Change Language", v -> {
            int next = (prefs.getInt("language_idx", 0) + 1) % LANGUAGES.length;
            prefs.edit().putInt("language_idx", next).apply();
            langLabel.setText(LANGUAGES[next]);
        });

        final boolean cache = prefs.getBoolean("trophy_cache", true);
        addButton(getString(R.string.set_trophycache) + " : " + (cache ? "On" : "Off"), v -> {
            prefs.edit().putBoolean("trophy_cache", !cache).apply();
            recreate();
        });
    }

    private void addVolumeRow(String label, final String key) {
        addText(label);
        SeekBar sb = new SeekBar(this);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.leftMargin = lp.rightMargin = dp(14);
        sb.setLayoutParams(lp);
        sb.setMax(100);
        sb.setProgress(prefs.getInt(key, 80));
        sb.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean u) {
                prefs.edit().putInt(key, p).apply();
            }
            @Override public void onStartTrackingTouch(SeekBar s) {}
            @Override public void onStopTrackingTouch(SeekBar s) {}
        });
        content.addView(sb);
    }

    private void renderCredits(TextView title) {
        setTitle(title, getString(R.string.btn_credits));
        addText("Granny: Legacy — Rust Mobile Port Edition");
        addText("Developed by Buffer");
        addText("Original PC game: Granny Legacy (Rust Edition) v1.0.3");
        addText("Mobile port engine: Android / Java UI layer");
        addText("Special thanks to the players of the Rust edition.");
    }

    private void renderNews(TextView title) {
        setTitle(title, getString(R.string.btn_news));
        addText("Update 1.0.0 — Rust Mobile Port");
        addText("+ Full main menu ported from the Rust edition");
        addText("+ Shop, Achievements, Leaderboards, Settings, Options, Credits screens");
        addText("+ Splash screen: \"developed by Buffer\"");
        addText("~ Gameplay coming in the next update");
    }
}
