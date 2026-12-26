package app.buffer.readercheck;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import app.buffer.roto.RotoSubtitle;

/** Disposable API client. Not a game, not a Unity rendering test and not a release artifact. */
public final class Readout extends Activity {
    public void onCreate(Bundle state) { super.onCreate(state); display(); }
    public void onNewIntent(Intent intent) { super.onNewIntent(intent); setIntent(intent); display(); }
    private void display() {
        LinearLayout panel = new LinearLayout(this); panel.setOrientation(LinearLayout.VERTICAL); setContentView(panel);
        TextView heading = new TextView(this); heading.setText("ROTO reader check — not a game"); panel.addView(heading);
        final String id = RotoSubtitle.launchId(this), text = RotoSubtitle.read(this, id);
        TextView value = new TextView(this); value.setText(text == null ? "No subtitle" : text); panel.addView(value);
        if (text != null) {
            Button confirm = new Button(this); confirm.setAllCaps(false); confirm.setText("Confirm displayed text"); panel.addView(confirm);
            confirm.setOnClickListener(v -> confirm.setText(RotoSubtitle.confirm(this, id) ? "Confirmed" : "Rejected"));
        }
    }
}
