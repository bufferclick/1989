package app.buffer.n1989.game;

import android.graphics.Bitmap;
import android.graphics.Color;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.PixelCopy;
import android.view.SurfaceView;
import android.view.TextureView;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.TextView;

/** Built-in local game's loading UI. Do NOT change the engine, licensing, system
 * launch screen or timeScale. Sample only our own Unity output (never the display)
 * while loading; remove both this view and the sampler before gameplay. */
final class StartupScreen {
    private final FrameLayout root;
    private final TextView page;
    private final TextureView routed;
    private final Handler main=new Handler(Looper.getMainLooper());
    private final Bitmap sample=Bitmap.createBitmap(64,32,Bitmap.Config.ARGB_8888);
    private final Runnable timeout=this::finish;
    private final Runnable next=this::sample;
    private boolean finished;
    private final Runnable onScene;
    private final java.util.function.BooleanSupplier inputReady;
    StartupScreen(FrameLayout root, TextureView routed,java.util.function.BooleanSupplier inputReady,Runnable onScene){
        this.onScene=onScene;this.inputReady=inputReady;
        this.root=root;this.routed=routed;page=new TextView(root.getContext());
        // SurfaceView lives in a different compositor layer. An opaque window-
        // filling child can occlude the producer we are waiting for. Leave one
        // alpha step, keep input focus with Unity, and stay tap-dismissible.
        page.setBackgroundColor(0xfe000000);page.setFocusable(false);page.setTextColor(0xffcccccc);page.setGravity(Gravity.CENTER);
        page.setTypeface(android.graphics.Typeface.MONOSPACE);page.setTextSize(22);page.setText("wait a sec :3");page.setContentDescription("wait a sec :3. Tap to show game.");
        // An unsupported driver or an unusual scene must never lock the user out.
        page.setOnClickListener(v->finish());root.addView(page,new FrameLayout.LayoutParams(-1,-1));
        main.postDelayed(timeout,30_000);main.post(next);
    }
    private static SurfaceView surface(View v){
        if(v instanceof SurfaceView && ((SurfaceView)v).getHolder().getSurface().isValid())return (SurfaceView)v;
        if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++){SurfaceView found=surface(g.getChildAt(i));if(found!=null)return found;}}
        return null;
    }
    // The pinned menu shows coloured scenery across all quadrants. A dark frame or
    // the small centred splash wordmark is not a loaded scene. No stored game art.
    static boolean scene(Bitmap b){
        int[] regions=new int[4];int w=b.getWidth(),h=b.getHeight();
        for(int y=h/10;y<h*9/10;y+=2)for(int x=w/12;x<w*11/12;x+=2){
            if(x>w/3 && x<w*2/3)continue;
            int c=b.getPixel(x,y),r=Color.red(c),g=Color.green(c),bl=Color.blue(c);
            int max=Math.max(r,Math.max(g,bl)),min=Math.min(r,Math.min(g,bl));
            if(max>14 && max-min>=5)regions[(x<w/2?0:1)+(y<h/2?0:2)]++;
        }
        for(int n:regions)if(n<4)return false;return true;
    }
    private void checked(boolean valid){if(finished)return;if(valid && inputReady.getAsBoolean() && scene(sample)){onScene.run();finish();}else main.postDelayed(next,160);}
    private void sample(){
        if(finished)return;
        try{
            if(routed!=null && routed.isAvailable() && routed.isShown()){checked(routed.getBitmap(sample)!=null);return;}
            SurfaceView v=surface(root);if(v!=null){PixelCopy.request(v,sample,result->checked(result==PixelCopy.SUCCESS),main);return;}
        }catch(IllegalArgumentException|IllegalStateException unavailable){/* surface being replaced */}
        checked(false);
    }
    void finish(){if(finished)return;finished=true;main.removeCallbacks(next);main.removeCallbacks(timeout);root.removeView(page);}
}
