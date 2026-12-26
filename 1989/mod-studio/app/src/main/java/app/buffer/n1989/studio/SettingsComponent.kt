package app.buffer.n1989.studio

import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Add one explicit-only document activity to the user's global game. Preserve all old string
 * indices, Android resource IDs and components in its pinned AXML. No names come from a pack. */
internal const val SETTINGS_ACTIVITY = "app.buffer.n1989.game.SettingsFileActivity"
internal fun withSettingsComponent(src:ByteArray):ByteArray {
    fun bytes(a:ByteArray)=ByteBuffer.wrap(a).order(ByteOrder.LITTLE_ENDIAN)
    val b=bytes(src);val pool=8;require(b.getInt(0)==0x80003 && b.getInt(4)==src.size && b.getInt(pool)==0x1c0001)
    val count=b.getInt(pool+8);val start=b.getInt(pool+20);val end=pool+b.getInt(pool+4)
    require(count in 1..8192 && start==28+count*4 && b.getInt(pool+12)==0 && (b.getInt(pool+16) and 256)==0)
    fun text(i:Int):String{require(i in 0 until count);val at=pool+start+b.getInt(pool+28+i*4);val n=b.getShort(at).toInt();require(n>=0 && at+4+n*2<=end);return String(src,at+2,2*n,Charsets.UTF_16LE)}
    fun index(s:String)=(0 until count).first{ text(it)==s }
    require(b.getInt(end)==0x80180);val ids=(b.getInt(end+4)-8)/4
    fun attr(resource:Int)=(0 until ids).single{b.getInt(end+8+4*it)==resource}
    val ns=index("http://schemas.android.com/apk/res/android");val tag=index("activity");val app=index("application")
    var at=end;var insert=-1
    while(at<src.size){val n=b.getInt(at+4);require(n>=8 && n<=src.size-at);if(b.getInt(at)==0x100103 && b.getInt(at+20)==app){require(insert<0);insert=at};at+=n}
    require(insert>=0)
    val nodes=ByteArray(36+40+24);val w=bytes(nodes)
    fun node(kind:Int,size:Int){w.putInt(0x100000 or kind);w.putInt(size);w.putInt(0);w.putInt(-1);w.putInt(-1);w.putInt(tag)}
    node(0x102,76);w.putShort(20);w.putShort(20);w.putShort(2);repeat(3){w.putShort(0)}
    fun property(name:Int,type:Int,value:Int){w.putInt(ns);w.putInt(name);w.putInt(if(type==3)value else -1);w.putInt((type shl 24) or 8);w.putInt(value)}
    property(attr(android.R.attr.name),3,count);property(attr(android.R.attr.exported),18,-1);node(0x103,24)
    val value=SETTINGS_ACTIVITY.toByteArray(Charsets.UTF_16LE);val space=(value.size+7) and -4;val delta=4+space
    val out=ByteArray(src.size+delta+nodes.size);val u=bytes(out);val offsetsEnd=pool+start
    src.copyInto(out,0,0,offsetsEnd);u.putInt(offsetsEnd,end-offsetsEnd);src.copyInto(out,offsetsEnd+4,offsetsEnd,end)
    u.putShort(end+4,SETTINGS_ACTIVITY.length.toShort());value.copyInto(out,end+6)
    src.copyInto(out,end+delta,end,insert);nodes.copyInto(out,insert+delta);src.copyInto(out,insert+delta+nodes.size,insert)
    u.putInt(4,out.size);u.putInt(pool+4,end-pool+delta);u.putInt(pool+8,count+1);u.putInt(pool+16,b.getInt(pool+16) and 1.inv());u.putInt(pool+20,start+4)
    return out
}
