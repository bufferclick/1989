package app.buffer.n1989.studio

import android.graphics.*
import android.graphics.drawable.Drawable
import kotlin.math.*

/** Schematic of the six game controls for the *build preset*. The live Unity page
 * uses the actual stock sprites; no game sprite is distributed with the manager. */
internal class ControlTile(private val pad:Pad,private val selected:Boolean):Drawable(){
    private val p=Paint(Paint.ANTI_ALIAS_FLAG)
    override fun draw(c:Canvas){if(bounds.isEmpty)return;c.save();c.translate(bounds.left.toFloat(),bounds.top.toFloat());c.scale(bounds.width()/100f,bounds.height()/100f)
        p.style=Paint.Style.FILL;p.color=0xffe2dce5.toInt();p.alpha=(255*pad.alpha/100);p.strokeCap=Paint.Cap.ROUND
        when(pad.key){
            "Joystick"->{p.style=Paint.Style.STROKE;p.strokeWidth=4f;c.drawCircle(50f,50f,44f,p);p.style=Paint.Style.FILL;c.drawCircle(50f,50f,39f,p)}
            "Drop","Use"->{p.typeface=Typeface.create("serif",Typeface.BOLD_ITALIC);p.textAlign=Paint.Align.CENTER;p.textSize=if(pad.key=="Use")39f else 32f;c.drawText(pad.key.uppercase(),50f,61f,p)}
            "Crouch"->{c.drawCircle(50f,16f,9f,p);p.strokeWidth=11f;c.drawLine(50f,30f,50f,57f,p);for(s in listOf(-1,1)){c.drawLine(50f,31f,50f+s*12,36f,p);c.drawLine(50f+s*12,36f,50f+s*16,60f,p);c.drawLine(50f+s*5,56f,50f+s*10,88f,p)}}
            "Main"->{c.save();c.rotate(-14f,50f,56f);c.drawRoundRect(31f,39f,74f,85f,14f,14f,p);p.strokeWidth=8f;for(i in 0..3)c.drawLine(35f+11*i,46f,33f+12*i,19f-7*sin(i*1.25f),p);c.drawLine(34f,66f,18f,45f,p);c.restore()}
            "Settings"->{val path=Path();for(i in 0 until 40){val angle=i*Math.PI/20;val r=if(i%4 in 1..2)37 else 29;val x=(50+r*cos(angle)).toFloat();val y=(50+r*sin(angle)).toFloat();if(i==0)path.moveTo(x,y)else path.lineTo(x,y)};path.close();path.addCircle(50f,50f,12f,Path.Direction.CCW);path.fillType=Path.FillType.EVEN_ODD;c.drawPath(path,p)}
        };if(selected||pad.alpha<15){p.color=if(selected)0xffcfac72.toInt() else Color.GRAY;p.style=Paint.Style.STROKE;p.strokeWidth=2f;c.drawRoundRect(1.5f,1.5f,98.5f,98.5f,9f,9f,p)};c.restore()
    }
    override fun setAlpha(alpha:Int){};override fun setColorFilter(filter:ColorFilter?){};@Deprecated("Deprecated in Java")override fun getOpacity()=PixelFormat.TRANSLUCENT
}
