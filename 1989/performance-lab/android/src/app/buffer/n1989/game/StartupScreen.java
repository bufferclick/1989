package app.buffer.n1989.game;

import android.os.Handler;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.TextView;

/** A short caption, not a loading gate. No access to the display, input stream,
 * Unity, or renderer handshake. In particular a silent GPU cannot keep it up. */
final class StartupScreen {
    static final long MAX_VISIBLE_MS=4500;
    interface Closed {void closed(String reason,long visibleMs);}
    private final FrameLayout root;
    private final TextView label;
    private final Handler main;
    private final Closed closed;
    private final long since=SystemClock.elapsedRealtime();
    private final Runnable expiry=()->hide("deadline");
    private boolean attached=true;

    StartupScreen(FrameLayout root, Handler main, Closed closed){
        this.root=root;this.main=main;this.closed=closed;
        label=new TextView(root.getContext());label.setFocusable(false);label.setClickable(false);
        label.setTextColor(0xffcccccc);label.setGravity(Gravity.CENTER);
        label.setTypeface(android.graphics.Typeface.MONOSPACE);label.setTextSize(22);label.setText("wait a sec :3");
        // Don't put an opaque full-window child in front of a SurfaceView during
        // initialization. The label has no listener and never owns a gesture.
        label.setBackgroundColor(0xee000000);
        int pad=Math.round(8*root.getResources().getDisplayMetrics().density);label.setPadding(2*pad,pad,2*pad,pad);
        root.addView(label,new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,ViewGroup.LayoutParams.WRAP_CONTENT,Gravity.CENTER));
        main.postDelayed(expiry,MAX_VISIBLE_MS);
    }
    void resumed(){if(SystemClock.elapsedRealtime()-since>=MAX_VISIBLE_MS)hide("deadline");}
    void hide(String reason){if(!attached)return;attached=false;main.removeCallbacks(expiry);root.removeView(label);
        if(reason!=null)closed.closed(reason,SystemClock.elapsedRealtime()-since);
    }
}
