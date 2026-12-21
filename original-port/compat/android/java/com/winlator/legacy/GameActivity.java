package com.winlator.legacy;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.*;
import android.graphics.Typeface;
import android.os.Bundle;
import android.util.Log;
import android.view.*;
import android.widget.*;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;

/** This is a runtime launcher. Play, difficulty, options and saves belong to the real game. */
public final class GameActivity extends Activity {
    private static final ExecutorService WORKER = Executors.newSingleThreadExecutor();
    private Button start;
    private Spinner presets;
    private TextView status;
    private Intent ready;
    private boolean resumed;
    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }
    private TextView text(LinearLayout box, String value, int size) {
        TextView v = new TextView(this); v.setText(value); v.setTextSize(size);
        v.setPadding(0, dp(5), 0, dp(5)); box.addView(v); return v;
    }
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        SharedPreferences prefs = getSharedPreferences("game", MODE_PRIVATE);
        ScrollView scroll = new ScrollView(this); scroll.setFillViewport(true);
        LinearLayout box = new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(28), dp(24), dp(28), dp(24)); box.setGravity(Gravity.CENTER_VERTICAL);
        scroll.addView(box); setContentView(scroll);
        text(box, "Granny Legacy", 30).setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        text(box, "Windows release 1.0.3   ·   Galaxy A56", 16);
        text(box, "Display profile", 16);
        presets = new Spinner(this);
        ArrayAdapter<String> profiles = new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, GameSetup.PRESETS);
        presets.setAdapter(profiles); box.addView(presets);
        presets.setSelection(Math.max(0, Math.min(profiles.getCount()-1, prefs.getInt("preset", 0))));
        start = new Button(this); start.setText("Start game"); box.addView(start);
        status = text(box, "First start unpacks the game offline. Allow about 4 GB of internal space after installation.", 15);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        text(box, "Tap the original menus directly. In the house, tap Show pad for movement and actions; swipe empty space to look. Tap Menu touch to switch back.", 15);
        Button about = new Button(this); about.setText("Runtime credits"); box.addView(about);
        about.setOnClickListener(v -> new AlertDialog.Builder(this).setTitle("Compatibility runtime")
            .setMessage("Based on Winlator 11.3 by BrunoSX (LGPL 2.1), Wine, Box64, Mesa and DXVK. This is a compatibility build, not an official Winlator release. Runtime sources, changes and notices accompany the APK on its release page.").setPositiveButton("Close", null).show());
        if (prefs.contains("lastExit")) {
            status.setText(prefs.getString("lastExit", "")); prefs.edit().remove("lastExit").apply();
        }
        start.setOnClickListener(v -> {
            final int selected = presets.getSelectedItemPosition();
            prefs.edit().putInt("preset", selected).apply();
            start.setEnabled(false); presets.setEnabled(false);
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            WORKER.execute(() -> {
                try {
                    Intent intent = GameSetup.prepare(getApplicationContext(), selected,
                        msg -> runOnUiThread(() -> { if (!isDestroyed()) status.setText(msg); }));
                    runOnUiThread(() -> { ready = intent; launchWhenVisible(); });
                } catch (Exception | LinkageError failure) {
                    Log.e("LegacySetup", "Game setup failed", failure);
                    runOnUiThread(() -> {
                        if (isDestroyed() || isFinishing()) return;
                        status.setText("Could not start: " + failure.getMessage());
                        start.setText("Try again"); start.setEnabled(true); presets.setEnabled(true);
                        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                    });
                }
            });
        });
    }
    private void launchWhenVisible() {
        if (ready != null && resumed && !isFinishing() && !isDestroyed()) {
            Intent game = ready; ready = null; startActivity(game); finish();
        }
    }
    @Override protected void onResume() { super.onResume(); resumed = true; launchWhenVisible(); }
    @Override protected void onPause() { resumed = false; super.onPause(); }
}
