package app.buffer.n1989.game;

import android.graphics.PixelFormat;
import android.util.Log;
import android.view.View;
import android.view.ViewTreeObserver;
import android.view.WindowManager;
import android.widget.FrameLayout;

/** Draw above the native producer without changing its window's transparent
 * region. This panel belongs to the Activity token; it is not a system overlay.
 * It cannot receive focus or touch and does not dim or replace the game. */
final class LoadingPanel implements View.OnAttachStateChangeListener, ViewTreeObserver.OnDrawListener,
        ViewTreeObserver.OnWindowFocusChangeListener {
    private final FrameLayout root, page;
    private final WindowManager windows;
    private final Runnable mount=this::mount;
    private ViewTreeObserver observing;
    private boolean posted, added, closed;

    LoadingPanel(FrameLayout root, FrameLayout page){
        this.root=root;this.page=page;
        windows=root.getContext().getSystemService(WindowManager.class);
        root.addOnAttachStateChangeListener(this);
        if(root.isAttachedToWindow())watchRoot();
    }
    @Override public void onViewAttachedToWindow(View v){watchRoot();}
    // Attachment is too early: the game may not yet own focus or have drawn
    // its primary window. Let that traversal finish before adding a second
    // WindowManager root. This is not evidence of a rendered Unity title.
    private void watchRoot(){
        if(closed || observing!=null)return;
        observing=root.getViewTreeObserver();
        observing.addOnDrawListener(this);observing.addOnWindowFocusChangeListener(this);
        root.postInvalidateOnAnimation();
    }
    @Override public void onWindowFocusChanged(boolean focused){
        if(focused)root.postInvalidateOnAnimation();
    }
    @Override public void onDraw(){
        if(!closed && !posted && root.hasWindowFocus())posted=root.post(mount);
    }
    private void unwatchRoot(){
        if(observing!=null && observing.isAlive()){
            observing.removeOnDrawListener(this);observing.removeOnWindowFocusChangeListener(this);
        }
        observing=null;
    }
    @Override public void onViewDetachedFromWindow(View v){close();}

    private void mount(){
        posted=false;
        if(closed || added || root.getWindowToken()==null || !root.hasWindowFocus())return;
        unwatchRoot();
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
        closed=true;root.removeCallbacks(mount);unwatchRoot();root.removeOnAttachStateChangeListener(this);
        if(added && page.getParent()!=null)windows.removeViewImmediate(page);
        added=false;
    }
}
