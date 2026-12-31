package app.buffer.n1989.studio

import android.graphics.*
import android.graphics.drawable.Drawable

/** Keep the touch rectangle independent of alpha, including at 0%. */
internal class ControlTile(private val image:Bitmap?,private val pad:Pad,private val selected:Boolean):Drawable(){
    private val paint=Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    override fun draw(c:Canvas){if(bounds.isEmpty)return
        image?.let{val scale=minOf(bounds.width().toFloat()/it.width,bounds.height().toFloat()/it.height);val word=pad.key in setOf("Drop","Use");val w=if(word)it.width*scale else bounds.width().toFloat();val h=if(word)it.height*scale else bounds.height().toFloat();val l=bounds.exactCenterX()-w/2;val t=bounds.exactCenterY()-h/2
            paint.style=Paint.Style.FILL;paint.color=Color.WHITE;paint.alpha=255*pad.alpha/100;c.drawBitmap(it,null,RectF(l,t,l+w,t+h),paint)}
        if(selected||pad.alpha<15){val r=RectF(bounds);val line=maxOf(1f,bounds.width()/65f);r.inset(line,line);paint.color=if(selected)Color.WHITE else Color.GRAY;paint.style=Paint.Style.STROKE;paint.strokeWidth=line;c.drawRect(r,paint)}
    }
    override fun setAlpha(alpha:Int){};override fun setColorFilter(filter:ColorFilter?){};@Deprecated("Deprecated in Java")override fun getOpacity()=PixelFormat.TRANSLUCENT
}
