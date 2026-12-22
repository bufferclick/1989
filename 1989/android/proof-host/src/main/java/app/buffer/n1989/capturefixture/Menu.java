package app.buffer.n1989.capturefixture;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.ViewTreeObserver;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

/** Consumer contract fixture, not a copy, simulation or screenshot of the stock game. */
public final class Menu extends Activity {
    private static final Uri ROOT = Uri.parse("content://app.buffer.n1989.overlays");
    private static final String PATH = "overlay/menu/subtitle.txt";
    @Override public void onCreate(Bundle state) { super.onCreate(state); display(getIntent()); }
    @Override public void onNewIntent(Intent intent) { super.onNewIntent(intent); setIntent(intent); display(intent); }
    private TextView label(LinearLayout page, String text, int size) {
        TextView t = new TextView(this); t.setTextSize(size); t.setGravity(Gravity.CENTER);
        t.setTextColor(0xFFFFFFFF); t.setText(text); page.addView(t); return t;
    }
    private void display(Intent intent) {
        LinearLayout page = new LinearLayout(this); page.setOrientation(LinearLayout.VERTICAL); page.setGravity(Gravity.CENTER);
        page.setBackgroundColor(0xFF20282C); setContentView(page);
        TextView tag = label(page, "1989 TEST HOST • NOT THE STOCK GAME", 14); tag.setTextColor(0xFF83DCC7); tag.setPadding(0,0,0,52);
        label(page,"Granny Legacy",38);
        String id = intent.getStringExtra("app.buffer.n1989.LAUNCH_ID"); if (id == null) return;
        Uri file = ROOT.buildUpon().path("/v1/files/" + PATH).appendQueryParameter("launch", id).build();
        StringBuilder text = new StringBuilder();
        try (InputStream input = getContentResolver().openInputStream(file); InputStreamReader r = new InputStreamReader(input, StandardCharsets.UTF_8)) {
            int ch; while ((ch = r.read()) != -1 && text.length() <= 96) text.append((char)ch);
            if (text.length() == 0 || text.length() > 96) return;
        } catch (Exception unavailable) { return; }
        TextView subtitle = label(page,text.toString(),23);
        subtitle.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener() {
            public boolean onPreDraw() {
                subtitle.getViewTreeObserver().removeOnPreDrawListener(this);
                subtitle.post(() -> { if (!subtitle.isShown() || subtitle.getHeight() <= 0) return;
                    Bundle data = new Bundle(); data.putString("path", PATH);
                    try { getContentResolver().call(ROOT, "applied", id, data); } catch (RuntimeException inactive) { /* No longer current. */ }
                }); return true;
            }
        });
    }
}
