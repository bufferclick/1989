package app.buffer.n1989.game;

import android.graphics.PixelFormat;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;

/** Draw above the native producer without changing its window's transparent
 * region. This panel belongs to the Activity token; it is not a system overlay.
 * It cannot receive focus or touch and does not dim or replace the game. */
final class LoadingPanel implements View.OnAttachStateChangeListener {
    private final FrameLayout root, page;
    private final WindowManager windows;
    private final Runnable mount=this::mount;
    private boolean added, closed;

    LoadingPanel(FrameLayout root, FrameLayout page){
        this.root=root;this.page=page;
        windows=root.getContext().getSystemService(WindowManager.class);
        root.addOnAttachStateChangeListener(this);
        if(root.isAttachedToWindow())root.post(mount);
    }
    @Override public void onViewAttachedToWindow(View v){root.post(mount);}
    @Override public void onViewDetachedFromWindow(View v){close();}

    private void mount(){
        if(closed || added || root.getWindowToken()==null)return;
        WindowManager.LayoutParams p=new WindowManager.LayoutParams(-1,-1,
            WindowManager.LayoutParams.TYPE_APPLICATION_PANEL,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE|WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE,
            PixelFormat.TRANSLUCENT);
        p.token=root.getWindowToken();p.alpha=254f/255f;p.setTitle("1989 loading");
        page.setSystemUiVisibility(root.getRootView().getSystemUiVisibility());
        try {
            windows.addView(page,p);added=true;
            if(Log.isLoggable("RotoStartup",Log.DEBUG))Log.d("RotoStartup","Loading panel attached to game");
        } catch(WindowManager.BadTokenException | WindowManager.InvalidDisplayException gone){
            // The activity/display went away. Never report a painted handoff,
            // request focus or fall back to drawing over Unity's surface hole.
            close();Log.w("RotoStartup","Loading panel unavailable");
        }
    }
    void close(){
        if(closed)return;
        closed=true;root.removeCallbacks(mount);root.removeOnAttachStateChangeListener(this);
        if(added && page.getParent()!=null)windows.removeViewImmediate(page);
        added=false;
    }
}
