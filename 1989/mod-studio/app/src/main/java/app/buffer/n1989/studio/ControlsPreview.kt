package app.buffer.n1989.studio

import android.graphics.*
import android.graphics.drawable.Drawable

// Original artwork for the editor, not Minecraft or Granny game assets. All painting
// is confined to this Activity; no drawing, hit interception or animation in gameplay.
internal class ControlTile(private val pad:Pad,private val selected:Boolean):Drawable(){
    private val p=Paint()
    private val icons=mapOf(
        "Joystick" to "0001000/0011100/0001000/1101011/0001000/0011100/0001000",
        "Settings" to "0110110/0110110/0110110/0110110/0110110/0110110/0110110",
        "Crouch" to "0000000/0011100/0011100/1111111/0111110/0011100/0001000",
        "Drop" to "0001000/0001000/0101010/0011100/0001000/1100011/1111111",
        "Main" to "0001000/0011010/1011110/1111111/1111111/0111110/0011100",
        "Use" to "0100010/0010100/0001000/0011100/0110110/1100011/0100010")
    override fun draw(c:Canvas){val b=bounds;if(b.isEmpty)return;c.save();c.translate(b.left.toFloat(),b.top.toFloat());c.scale(b.width()/32f,b.height()/32f)
        val alpha=pad.alpha/100f;fun box(x:Int,y:Int,r:Int,d:Int,color:Int,fade:Boolean=true){p.color=color;p.alpha=if(fade)(alpha*240).toInt() else 255;c.drawRect(x.toFloat(),y.toFloat(),r.toFloat(),d.toFloat(),p)}
        box(2,1,30,31,0xff111315.toInt());box(1,2,31,30,0xff111315.toInt());box(3,2,29,28,0xffbdc2bd.toInt());box(4,4,28,29,0xff585d59.toInt());box(4,4,27,26,0xff9fa49f.toInt());box(5,5,26,25,0xffa8ada8.toInt());
        (icons[pad.key] ?: "").split('/').forEachIndexed{y,row->row.forEachIndexed{x,k->if(k=='1')box(9+x*2,8+y*2,11+x*2,10+y*2,0xff18201c.toInt())}}
        if(selected || pad.alpha<15){val ink=if(selected)0xffa5eb7a.toInt() else 0xff8d9a8d.toInt();box(0,0,32,1,ink,false);box(0,31,32,32,ink,false);box(0,1,1,31,ink,false);box(31,1,32,31,ink,false)};c.restore()
    }
    override fun setAlpha(alpha:Int){};override fun setColorFilter(filter:ColorFilter?){};@Deprecated("Deprecated in Java")override fun getOpacity()=PixelFormat.TRANSLUCENT
}
