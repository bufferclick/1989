package app.buffer.n1989.game;

import android.content.Context;
import android.graphics.*;
import android.os.Handler;
import android.os.Looper;
import android.view.*;
import android.widget.*;

/** Progress follows actual producer milestones. The final edge comes from the signed
 * scene's active Play button, not screen brightness, a countdown or an Android timer. */
final class StartupScreen {
    private final FrameLayout root,page;private final View fill;
    private final Handler main=new Handler(Looper.getMainLooper());private final Runnable timeout=this::finish;
    private final TextureView texture;private final Bitmap pixel=Bitmap.createBitmap(1,1,Bitmap.Config.ARGB_8888);
    private final Runnable next=this::probe; private boolean done;private float fraction;
    StartupScreen(FrameLayout root,TextureView texture){
        this.root=root;this.texture=texture;Context c=root.getContext();float d=c.getResources().getDisplayMetrics().density;
        page=new FrameLayout(c);page.setBackgroundColor(0xfe000000);page.setFocusable(false);page.setClickable(false);
        LinearLayout box=new LinearLayout(c);box.setOrientation(1);box.setGravity(Gravity.CENTER);page.addView(box,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));
        TextView caption=new TextView(c);caption.setText("wait a sec :3");caption.setTextColor(0xffcccccc);caption.setTypeface(Typeface.MONOSPACE);caption.setTextSize(22);caption.setGravity(Gravity.CENTER);box.addView(caption);
        FrameLayout rail=new FrameLayout(c);rail.setBackgroundColor(0xff474747);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(Math.round(172*d),Math.max(3,Math.round(3*d)));lp.topMargin=Math.round(4*d);box.addView(rail,lp);
        fill=new View(c);fill.setBackgroundColor(Color.WHITE);fill.setPivotX(0);rail.addView(fill,-1,-1);progress(.14f);
        root.addView(page,-1,-1);main.post(next);main.postDelayed(timeout,30000); // fail open, never label a timeout as a ready title
    }
    private void progress(float value){if(!done && value>fraction){fraction=value;fill.setScaleX(value);}}
    private static SurfaceView surface(View v){if(v instanceof SurfaceView && ((SurfaceView)v).getHolder().getSurface().isValid())return (SurfaceView)v;
        if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++){SurfaceView s=surface(g.getChildAt(i));if(s!=null)return s;}}return null;}
    private void probe(){if(done)return;try{
        if(texture!=null && texture.isAvailable() && texture.isShown()){progress(.43f);if(texture.getBitmap(pixel)!=null){progress(.73f);return;}}
        SurfaceView s=surface(root);if(s!=null){progress(.43f);PixelCopy.request(s,pixel,r->{if(done)return;if(r==PixelCopy.SUCCESS)progress(.73f);else main.postDelayed(next,120);},main);return;}
    }catch(IllegalStateException|IllegalArgumentException ignored){}main.postDelayed(next,120);}
    void ready(){if(done)return;progress(1f);main.removeCallbacks(next);page.postOnAnimation(()->page.postOnAnimation(this::finish));}
    void finish(){if(done)return;done=true;main.removeCallbacks(next);main.removeCallbacks(timeout);root.removeView(page);}
}
