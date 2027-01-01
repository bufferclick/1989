package app.buffer.n1989.game;

import android.content.Context;
import android.graphics.*;
import android.text.*;
import android.text.style.ReplacementSpan;
import android.util.SparseArray;
import java.io.*;
import java.nio.ByteBuffer;

/** Draw the same glyphs as the game's Visuals/Back button, within real Android
 * text so the current label, scroll bounds and click targets remain accessible. */
final class GameLettering {
    private final Bitmap atlas=Bitmap.createBitmap(512,512,Bitmap.Config.ALPHA_8);
    private static final class Glyph {Rect src;float left,top,advance;}
    private final SparseArray<Glyph> letters=new SparseArray<>();
    GameLettering(Context c)throws IOException {
        try(DataInputStream in=new DataInputStream(c.getAssets().open("1989-menu-face.bin"))){int n=in.readInt();if(n<=0 || n>65535)throw new IOException();
            for(int i=0;i<n;i++){int ch=in.readUnsignedShort(),x=in.readUnsignedShort(),y=in.readUnsignedShort(),w=in.readUnsignedShort(),h=in.readUnsignedShort();if(x+w>512||y+h>512)throw new IOException();Glyph g=new Glyph();g.src=new Rect(x,512-y-h,x+w,512-y);g.left=in.readFloat();g.top=in.readFloat();g.advance=in.readFloat();letters.put(ch,g);}
            byte[] source=new byte[512*512],mask=new byte[source.length];in.readFully(source);if(in.read()!=-1)throw new IOException();
            for(int y=0;y<512;y++)for(int x=0;x<512;x++){int sdf=source[(511-y)*512+x]&255;mask[y*512+x]=(byte)Math.max(0,Math.min(255,(sdf-99)*10));}atlas.copyPixelsFromBuffer(ByteBuffer.wrap(mask));
        }
    }
    // Let HWUI prepare the immutable alpha texture away from the first menu tap.
    void prepareTexture(){atlas.prepareToDraw();}
    CharSequence face(String text){SpannableString s=new SpannableString(text);int i=0;
        while(i<s.length()){while(i<s.length() && letters.get(s.charAt(i))==null)i++;int start=i;while(i<s.length() && letters.get(s.charAt(i))!=null)i++;if(i>start)s.setSpan(new Word(),start,i,Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);}
        return s;
    }
    private final Paint ink=new Paint();private final RectF dst=new RectF();
    private final class Word extends ReplacementSpan {
        private float scale(Paint paint){return paint.getTextSize()/62f;}
        @Override public int getSize(Paint paint,CharSequence s,int a,int b,Paint.FontMetricsInt metrics){
            // When a single ReplacementSpan covers an entire line (e.g. Settings
            // or Close), it must contribute line metrics. A space in "Mod Menu"
            // happened to supply them; single-word buttons could measure no ink.
            float k=scale(paint),w=0;
            if(metrics!=null)paint.getFontMetricsInt(metrics);
            for(int i=a;i<b;i++){
                Glyph g=letters.get(s.charAt(i));w+=g.advance;
                if(metrics!=null){
                    metrics.ascent=Math.min(metrics.ascent,(int)Math.floor(-g.top*k));
                    metrics.descent=Math.max(metrics.descent,(int)Math.ceil((g.src.height()-g.top)*k));
                }
            }
            if(metrics!=null){metrics.top=Math.min(metrics.top,metrics.ascent);metrics.bottom=Math.max(metrics.bottom,metrics.descent);}
            return (int)Math.ceil(w*k);
        }
        @Override public void draw(Canvas c,CharSequence s,int a,int b,float x,int top,int base,int bottom,Paint paint){float k=scale(paint),start=x;ink.set(paint);ink.setFilterBitmap(true);for(int i=a;i<b;i++){Glyph g=letters.get(s.charAt(i));float l=x+g.left*k,t=base-g.top*k;dst.set(l,t,l+g.src.width()*k,t+g.src.height()*k);c.drawBitmap(atlas,g.src,dst,ink);x+=g.advance*k;}if(paint.isUnderlineText())c.drawRect(start,base+2,x,base+3,ink);}
    }
}
