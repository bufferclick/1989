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
    private final TextureView texture;private final Bitmap pixel=Bitmap.createBitmap(1,1,Bitmap.Config.ARGB_8888);
    // Work indicator, NOT a time estimate or a claimed fraction of Unity assets.
    // On the SurfaceView path Android may hand us a valid *black* buffer for
    // several seconds. Show continuing process work, not a frozen first frame
    // or a wall-clock countdown. A sleeping process doesn't advance the strip.
    private final long cpuStart=android.os.Process.getElapsedCpuTime();
    private final Runnable work=new Runnable(){@Override public void run(){
        if(done || fraction>=1f)return;long cpu=Math.max(0,android.os.Process.getElapsedCpuTime()-cpuStart);
        progress(.12f+.74f*cpu/(cpu+2200f));main.postDelayed(this,140);
    }};
    private final Runnable next=this::probe; private boolean done;private float fraction;
    StartupScreen(FrameLayout root,TextureView texture,Runnable failed){
        timeout=()->{if(!done){debug("Fail open without Play signal");finish();failed.run();}};
        this.root=root;this.texture=texture;Context c=root.getContext();float d=c.getResources().getDisplayMetrics().density;
        page=new FrameLayout(c);page.setBackgroundColor(0xfe000000);page.setFocusable(false);page.setClickable(false);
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
        root.addView(page,-1,-1);debug("Loading strip attached");main.post(next);main.post(work);main.postDelayed(timeout,30000); // fail open, never label a timeout as a ready title
    }
    private void progress(float value){if(!done && value>fraction){fraction=value;rail.invalidate();}}
    private static SurfaceView surface(View v){if(v instanceof SurfaceView && ((SurfaceView)v).getHolder().getSurface().isValid())return (SurfaceView)v;
        if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++){SurfaceView s=surface(g.getChildAt(i));if(s!=null)return s;}}return null;}
    private void probe(){if(done)return;try{
        if(texture!=null && texture.isAvailable() && texture.isShown()){progress(.15f);if(texture.getBitmap(pixel)!=null){progress(.22f);return;}}
        SurfaceView s=surface(root);if(s!=null){progress(.15f);PixelCopy.request(s,pixel,r->{if(done)return;if(r==PixelCopy.SUCCESS)progress(.22f);else main.postDelayed(next,120);},main);return;}
    }catch(IllegalStateException|IllegalArgumentException ignored){}main.postDelayed(next,120);}
    void ready(){if(done)return;debug("Play branch signalled");progress(1f);main.removeCallbacks(next);}
    void finish(){if(done)return;done=true;main.removeCallbacks(work);main.removeCallbacks(next);main.removeCallbacks(timeout);root.removeView(page);}
}
