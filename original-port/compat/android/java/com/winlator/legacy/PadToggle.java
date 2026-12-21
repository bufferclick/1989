package com.winlator.legacy;

import android.content.Context;
import android.view.Gravity;
import android.widget.Button;
import android.widget.FrameLayout;

/** A small Android control, deliberately outside the Windows player's menu logic. */
public final class PadToggle {
    public interface Listener { void set(boolean enabled); }
    public static void attach(Context context, FrameLayout view, Listener change) {
        Button b = new Button(context, null, android.R.attr.borderlessButtonStyle);
        b.setFocusable(false); b.setAllCaps(false); b.setTextSize(12); b.setTextColor(0xffffffff);
        b.setBackgroundColor(0x66000000); b.setText("Show pad");
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(-2,
                Math.round(40 * context.getResources().getDisplayMetrics().density), Gravity.TOP | Gravity.CENTER_HORIZONTAL);
        view.addView(b, lp);
        b.setOnClickListener(v -> {
            boolean enabled = !v.isSelected(); v.setSelected(enabled);
            change.set(enabled); b.setText(enabled ? "Menu touch" : "Show pad");
        });
    }
    private PadToggle() {}
}
