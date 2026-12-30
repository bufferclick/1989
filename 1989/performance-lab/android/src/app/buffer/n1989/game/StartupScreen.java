package app.buffer.n1989.game;

import android.content.Context;
import android.graphics.*;
import android.os.Handler;
import android.os.Looper;
import android.view.*;
import android.widget.*;

/** The final edge requires the scene's active Play branch. When routing a Stats
 * texture, the owner also waits for its scene reply and a following game buffer. */
final class StartupScreen {
    private final FrameLayout root,page;private final View rail;
    private final Handler main=new Handler(Looper.getMainLooper());
    private final Runnable timeout;
    private static void debug(String s){if(android.util.Log.isLoggable("RotoStartup",android.util.Log.DEBUG))android.util.Log.d("RotoStartup",s);}
    private final Runnable query;
    private final View.OnLayoutChangeListener layout=(v,l,t,r,b,ol,ot,or,ob)->sizePage();
    // Drawing the loading UI must not read from Unity's buffer queue. In
    // particular PixelCopy/getBitmap can synchronize with a producer that is
    // still creating its display. No pixel or timer ever proves readiness.
    // Work indicator, NOT a time estimate or a claimed fraction of Unity assets.
    // On the SurfaceView path Android may hand us a valid *black* buffer for
    // several seconds. Show continuing process work, not a frozen first frame
    // or a wall-clock countdown. A sleeping process doesn't advance the strip.
    private final long cpuStart=android.os.Process.getElapsedCpuTime();
    private final Runnable work=new Runnable(){@Override public void run(){
        if(done || fraction>=1f)return;long cpu=Math.max(0,android.os.Process.getElapsedCpuTime()-cpuStart);
        progress(.12f+.74f*cpu/(cpu+2200f));if(query!=null)query.run();if(!done && fraction<1f)main.postDelayed(this,140);
    }};
    private boolean done;private float fraction;
    StartupScreen(FrameLayout root,Runnable query,Runnable failed){
        timeout=()->{if(!done){debug("Fail open without Play signal");finish();failed.run();}};
        this.root=root;this.query=query;Context c=root.getContext();float d=c.getResources().getDisplayMetrics().density;
        page=new FrameLayout(c);page.setBackgroundColor(0xfe000000);page.setFocusable(false);page.setClickable(false);page.setDescendantFocusability(ViewGroup.FOCUS_BLOCK_DESCENDANTS);
        LinearLayout box=new LinearLayout(c);box.setOrientation(1);box.setGravity(Gravity.CENTER);page.addView(box,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));
        TextView caption=new TextView(c);caption.setText("wait a sec :3");caption.setTextColor(0xffcccccc);caption.setTypeface(Typeface.MONOSPACE);caption.setTextSize(22);caption.setGravity(Gravity.CENTER);box.addView(caption);
        // Draw both colours in one view. A transform-only update to a cached
        // background child need not re-enter View.draw on every renderer.
        rail=new View(c){private final Paint paint=new Paint();private boolean sent;
            @Override protected void onDraw(Canvas canvas){
                paint.setColor(0xff474747);canvas.drawRect(0,0,getWidth(),getHeight(),paint);paint.setColor(Color.WHITE);canvas.drawRect(0,0,getWidth()*fraction,getHeight(),paint);
                if(fraction==1f && !done && !sent){sent=true;post(()->{if(!done){finish();debug("Play branch ready");}});}
            }
        };rail.setWillNotDraw(false);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(Math.round(172*d),Math.max(3,Math.round(3*d)));lp.topMargin=Math.round(4*d);box.addView(rail,lp);progress(.08f);
        // A ViewGroupOverlay is draw-only. It cannot become the game's touch
        // target or take focus when the original SurfaceView is first attached.
        if(query!=null){root.getOverlay().add(page);root.addOnLayoutChangeListener(layout);sizePage();}
        else root.addView(page,-1,-1); // Keep the Stats display stack and its routed-buffer handoff.
        debug("Loading strip attached");main.post(work);main.postDelayed(timeout,30000);
    }
    private void progress(float value){if(!done && value>fraction){fraction=value;rail.invalidate();}}
    private void sizePage(){int w=root.getWidth(),h=root.getHeight();if(w<=0 || h<=0)return;
        page.measure(View.MeasureSpec.makeMeasureSpec(w,View.MeasureSpec.EXACTLY),View.MeasureSpec.makeMeasureSpec(h,View.MeasureSpec.EXACTLY));page.layout(0,0,w,h);}
    boolean pending(){return !done && fraction<1f;}
    void ready(){if(!pending())return;debug("Play branch signalled");progress(1f);}
    void finish(){if(done)return;done=true;main.removeCallbacks(work);main.removeCallbacks(timeout);
        if(query!=null){root.removeOnLayoutChangeListener(layout);root.getOverlay().remove(page);}else root.removeView(page);}

}
