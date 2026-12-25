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

internal class PracticeField:Drawable(){
    private val p=Paint();private val path=Path()
    override fun draw(c:Canvas){val b=bounds;if(b.isEmpty)return;c.save();c.translate(b.left.toFloat(),b.top.toFloat());c.scale(b.width()/320f,b.height()/160f)
        fun poly(col:Int,vararg xy:Int){p.color=col;path.rewind();path.moveTo(xy[0].toFloat(),xy[1].toFloat());for(i in 2 until xy.size step 2)path.lineTo(xy[i].toFloat(),xy[i+1].toFloat());path.close();c.drawPath(path,p)}
        fun rect(x:Int,y:Int,r:Int,d:Int,col:Int){p.color=col;c.drawRect(x.toFloat(),y.toFloat(),r.toFloat(),d.toFloat(),p)}
        rect(0,0,320,160,0xff829798.toInt());rect(0,60,320,88,0xff94a6a2.toInt());poly(0xff677d72.toInt(),0,82,24,70,54,79,93,61,125,77,161,70,188,78,235,60,260,73,292,62,320,70,320,93,0,93);rect(0,86,320,160,0xff7a865f.toInt());
        poly(0xff616951.toInt(),136,86,151,86,233,160,61,160);for(k in 0 until 3)rect(214+16*k,72,216+16*k,91,0xff495444.toInt());rect(212,77,252,79,0xff59624b.toInt());rect(212,82,252,84,0xff59624b.toInt());
        rect(101,61,146,87,0xff686d62.toInt());rect(111,55,135,65,0xff686d62.toInt());poly(0xff444f4b.toInt(),96,64,121,44,151,64);rect(129,71,138,87,0xff3b4540.toInt());rect(107,69,116,76,0xffafafa0.toInt());rect(111,69,112,76,0xff626c65.toInt());
        for(i in 0 until 62){val x=(47*i+7)%320;val y=89+(29*i)%71;val w=1+(y-89)/20;rect(x,y,x+w,y+1,if(i%2==0)0xff75805b.toInt() else 0xff827f65.toInt())};rect(158,80,163,81,0xff51574f.toInt());rect(160,78,161,83,0xff51574f.toInt());c.restore()
    }
    override fun setAlpha(alpha:Int){};override fun setColorFilter(filter:ColorFilter?){};@Deprecated("Deprecated in Java")override fun getOpacity()=PixelFormat.OPAQUE
}
