package app.buffer.n1989.studio

/** ETC2 RGBA8, base mip only. Decode the small UI textures off the UI thread;
 * no GL context, window, native library or renderer switch is needed. */
internal object EtcFaces {
    private val modifiers=arrayOf(intArrayOf(2,8),intArrayOf(5,17),intArrayOf(9,29),intArrayOf(13,42),intArrayOf(18,60),intArrayOf(24,80),intArrayOf(33,106),intArrayOf(47,183))
    private val distance=intArrayOf(3,6,11,16,23,32,41,64)
    private val negative=arrayOf(intArrayOf(3,6,9,15),intArrayOf(3,7,10,13),intArrayOf(2,5,8,13),intArrayOf(2,4,6,13),intArrayOf(3,6,8,12),intArrayOf(3,7,9,11),intArrayOf(4,7,8,11),intArrayOf(3,5,8,11),intArrayOf(2,6,8,10),intArrayOf(2,5,8,10),intArrayOf(2,4,8,10),intArrayOf(2,5,7,10),intArrayOf(3,4,7,10),intArrayOf(1,2,3,10),intArrayOf(4,6,8,9),intArrayOf(3,5,7,9))
    private fun delta(n:Int)=(n and 3)-(n and 4)
    private fun rgb(r:Int,g:Int,b:Int)=(r.coerceIn(0,255) shl 16) or (g.coerceIn(0,255) shl 8) or b.coerceIn(0,255)
    private fun rgb4(r:Int,g:Int,b:Int)=rgb((r and 15)*17,(g and 15)*17,(b and 15)*17)
    private fun five(n:Int)=(n shl 3) or (n ushr 2)
    private fun six(n:Int)=(n shl 2) or (n ushr 4)
    private fun seven(n:Int)=(n shl 1) or (n ushr 6)
    private fun ch(rgb:Int,k:Int)=(rgb ushr k) and 255
    private fun shift(c:Int,d:Int)=rgb(ch(c,16)+d,ch(c,8)+d,ch(c,0)+d)
    fun decode(src:ByteArray,w:Int,h:Int):IntArray {
        require(w in 4..512 && h in 4..512 && w%4==0 && h%4==0 && src.size==w*h)
        val out=IntArray(w*h);val colors=IntArray(4);var at=0
        for(by in 0 until h step 4)for(bx in 0 until w step 4){
            fun u(k:Int)=src[at+k].toInt() and 255
            val alpha=u(0);val mul=u(1) ushr 4;val table=negative[u(1) and 15];var bits=0L
            for(i in 2..7)bits=(bits shl 8) or u(i).toLong()
            val a=u(8);val b=u(9);val c=u(10);val d=u(11);val lo=u(14)*256+u(15);val hi=u(12)*256+u(13)
            val dif=d and 2!=0;val r2=(a ushr 3)+delta(a);val g2=(b ushr 3)+delta(b);val b2=(c ushr 3)+delta(c)
            val mode=when{!dif->0;r2 !in 0..31->2;g2 !in 0..31->3;b2 !in 0..31->4;else->1}
            when(mode){
                0->{colors[0]=rgb4(a ushr 4,b ushr 4,c ushr 4);colors[1]=rgb4(a,b,c)}
                1->{colors[0]=rgb(five(a ushr 3),five(b ushr 3),five(c ushr 3));colors[1]=rgb(five(r2),five(g2),five(b2))}
                2->{val n=distance[((d ushr 1) and 6) or (d and 1)];colors[0]=rgb4(((a ushr 1) and 12) or (a and 3),b ushr 4,b);colors[2]=rgb4(c ushr 4,c,d ushr 4);colors[1]=shift(colors[2],n);colors[3]=shift(colors[2],-n)}
                3->{val first=rgb4(a ushr 3,((a and 7) shl 1) or ((b ushr 4) and 1),(b and 8) or ((b and 3) shl 1) or (c ushr 7));val second=rgb4(c ushr 3,((c and 7) shl 1) or (d ushr 7),d ushr 3);val n=distance[(d and 4) or ((d and 1) shl 1) or (if(first>=second)1 else 0)];colors[0]=shift(first,n);colors[1]=shift(first,-n);colors[2]=shift(second,n);colors[3]=shift(second,-n)}
                4->{val e=u(12);val f=u(13);val g=u(14);val last=u(15)
                    colors[0]=rgb(six((a ushr 1) and 63),seven(((a and 1) shl 6) or ((b ushr 1) and 63)),six(((b and 1) shl 5) or (c and 24) or ((c and 3) shl 1) or (d ushr 7)))
                    colors[1]=rgb(six(((d ushr 1) and 62) or (d and 1)),seven(e ushr 1),six(((e and 1) shl 5) or (f ushr 3)))
                    colors[2]=rgb(six(((f and 7) shl 3) or (g ushr 5)),seven(((g and 31) shl 2) or (last ushr 6)),six(last and 63))}
            }
            for(x in 0..3)for(y in 0..3){val i=x*4+y;val idx=(((hi ushr i) and 1) shl 1) or ((lo ushr i) and 1)
                val pixel=when(mode){0,1->{val group=(if(d and 1==0)x else y) /2;val m=modifiers[if(group==0)d ushr 5 else (d ushr 2) and 7][idx and 1];shift(colors[group],if(idx>=2)-m else m)}
                    4->{fun plane(k:Int):Int {val o=ch(colors[0],k);return (4*o+2+x*(ch(colors[1],k)-o)+y*(ch(colors[2],k)-o)) shr 2};rgb(plane(16),plane(8),plane(0))}
                    else->colors[idx]}
                val ai=((bits ushr (45-3*i)) and 7).toInt();val v=table[ai and 3];val opacity=(alpha+mul*(if(ai>=4)v-1 else -v)).coerceIn(0,255)
                out[(h-1-by-y)*w+bx+x]=(opacity shl 24) or pixel
            };at+=16
        };return out
    }
}
