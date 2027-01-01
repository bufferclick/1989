package app.buffer.n1989.game;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.os.Handler;
import android.view.PixelCopy;
import android.view.SurfaceView;
import android.view.View;

/** Compatibility path when the driver cannot route Unity into a TextureView.
 * Read ONLY the game's own surface, never the window (which contains this
 * view). At most one outstanding copy; cap bandwidth, not the game's FPS.
 * Neither copies nor draws are counted as game frames. */
final class NativeColour extends View {
    private final StatsActivity host;private final Handler queue;private final Rect bounds=new Rect();private Paint paint;private Bitmap front,back;private int generation,failures;private boolean enabled,pending;
    NativeColour(StatsActivity host,Handler queue){super(host);this.host=host;this.queue=queue;setAlpha(.996f);setClickable(false);setFocusable(false);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);setVisibility(INVISIBLE);}
    void use(Paint p){paint=p;enabled=p!=null;generation++;failures=0;queue.removeCallbacks(take);front=back=null;setVisibility(INVISIBLE);invalidate();if(enabled&&!pending)queue.post(take);}
    private final Runnable take=this::copy;
    private void copy(){if(!enabled||pending||!isAttachedToWindow())return;SurfaceView s=host.gameSurface();int w=s==null?0:s.getWidth(),h=s==null?0:s.getHeight();
        if(w<2||h<2||!s.getHolder().getSurface().isValid()){queue.postDelayed(take,180);return;}
        float k=Math.min(1f,(float)Math.sqrt(921600.0/((long)w*h)));int x=Math.max(1,Math.round(w*k)),y=Math.max(1,Math.round(h*k));
        if(back==null||back.getWidth()!=x||back.getHeight()!=y)back=Bitmap.createBitmap(x,y,Bitmap.Config.ARGB_8888);
        Bitmap dest=back;int epoch=generation;pending=true;
        try{PixelCopy.request(s,dest,result->{pending=false;if(epoch==generation && enabled){if(result==PixelCopy.SUCCESS){failures=0;back=front;front=dest;setVisibility(VISIBLE);invalidate();}else if(++failures>=3){setVisibility(INVISIBLE);front=null;}}
            if(enabled)queue.postDelayed(take,failures>0?180:32);},queue);
        }catch(IllegalArgumentException|IllegalStateException lost){pending=false;setVisibility(INVISIBLE);if(enabled)queue.postDelayed(take,200);}
    }
    @Override protected void onDraw(Canvas c){if(front!=null && paint!=null){bounds.set(0,0,getWidth(),getHeight());c.drawBitmap(front,null,bounds,paint);}}
}
