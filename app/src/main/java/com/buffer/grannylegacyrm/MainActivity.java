package com.buffer.grannylegacyrm;

import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;

import androidx.appcompat.app.AppCompatActivity;

/**
 * Main menu of Granny: Legacy — Rust Mobile Port Edition.
 * Every button from the PC (Rust) main menu is present and functional.
 */
public class MainActivity extends AppCompatActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        bind(R.id.btn_play, "play");
        bind(R.id.btn_continue, "continue");
        bind(R.id.btn_shop, "shop");
        bind(R.id.btn_achievements, "achievements");
        bind(R.id.btn_leaderboards, "leaderboards");
        bind(R.id.btn_settings, "settings");
        bind(R.id.btn_options, "options");
        bind(R.id.btn_credits, "credits");
        bind(R.id.btn_news, "news");

        Button quit = findViewById(R.id.btn_quit);
        quit.setOnClickListener(v -> finishAffinity());
    }

    private void bind(int id, String screen) {
        Button b = findViewById(id);
        b.setOnClickListener(v -> {
            Intent i = new Intent(this, SubScreenActivity.class);
            i.putExtra(SubScreenActivity.EXTRA_SCREEN, screen);
            startActivity(i);
        });
    }
}
