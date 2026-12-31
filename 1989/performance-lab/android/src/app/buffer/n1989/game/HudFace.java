package app.buffer.n1989.game;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.view.View;

/** A small editor face has much less room than the original sprite or glyph atlas.
 * Filter the covered pixels when shrinking instead of point-sampling fine letters.
 * The cached projection changes only when the face changes size, never on a drag.
 * Opacity is a drawing property; it never removes the editable hit rectangle. */
final class HudFace extends View {
    private final Bitmap source; private final boolean word;
    private final Paint paint=new Paint(Paint.FILTER_BITMAP_FLAG);
    private final Rect dest=new Rect();
    private Bitmap picture;
    HudFace(Context c,Bitmap source,boolean word){super(c);this.source=source;this.word=word;setWillNotDraw(false);}
    void opacity(int alpha){if(paint.getAlpha()!=alpha){paint.setAlpha(alpha);invalidate();}}
    @Override protected void onSizeChanged(int w,int h,int oldW,int oldH){
        super.onSizeChanged(w,h,oldW,oldH);
        if(source==null || w<1 || h<1){picture=null;return;}
        float k=Math.min((float)w/source.getWidth(),(float)h/source.getHeight());
        int px=word?Math.max(1,Math.round(source.getWidth()*k)):w,py=word?Math.max(1,Math.round(source.getHeight()*k)):h;
        int x=(w-px)/2,y=(h-py)/2;dest.set(x,y,x+px,y+py);
        picture=k<1f?shrink(source,px,py):source;
    }
    @Override protected void onDraw(Canvas c){super.onDraw(c);if(picture!=null)c.drawBitmap(picture,null,dest,paint);}
    private static Bitmap shrink(Bitmap source,int w,int h){
        int sw=source.getWidth(),sh=source.getHeight();int[] src=new int[sw*sh],out=new int[w*h];
        source.getPixels(src,0,sw,0,0,sw,sh);float sx=(float)sw/w,sy=(float)sh/h;
        for(int y=0;y<h;y++){
            float cy=(y+.5f)*sy-.5f;int top=Math.max(0,(int)Math.ceil(cy-sy)),bottom=Math.min(sh-1,(int)(cy+sy));
            for(int x=0;x<w;x++){
                float cx=(x+.5f)*sx-.5f;int left=Math.max(0,(int)Math.ceil(cx-sx)),right=Math.min(sw-1,(int)(cx+sx));
                float all=0,alpha=0,r=0,g=0,b=0;
                for(int j=top;j<=bottom;j++){
                    float v=Math.max(0,1-Math.abs(j-cy)/sy);
                    for(int i=left;i<=right;i++){
                        int color=src[j*sw+i];float weight=v*Math.max(0,1-Math.abs(i-cx)/sx),ink=weight*(color>>>24);
                        all+=weight;alpha+=ink;r+=ink*((color>>16)&255);g+=ink*((color>>8)&255);b+=ink*(color&255);
                    }
                }
                if(alpha>0)out[y*w+x]=Math.round(alpha/all)<<24|Math.round(r/alpha)<<16|Math.round(g/alpha)<<8|Math.round(b/alpha);
            }
        }
        return Bitmap.createBitmap(out,w,h,Bitmap.Config.ARGB_8888);
    }
}
