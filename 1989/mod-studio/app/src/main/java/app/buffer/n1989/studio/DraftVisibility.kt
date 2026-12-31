package app.buffer.n1989.studio

import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Add exactly one Android package-visibility declaration for the game owner's
 * background settings provider. Never grant broader app enumeration to a game. */
internal fun withDraftVisibility(src:ByteArray,manager:String):ByteArray {
    require(manager in setOf("app.buffer.n1989.player","app.buffer.n1989.player.rehearsal"));val p=8
    fun le(data:ByteArray)=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
    val b=le(src);val n=b.getInt(p+8);val off=b.getInt(p+20);val end=p+b.getInt(p+4)
    require(b.getInt(0)==0x80003 && b.getInt(4)==src.size && b.getInt(p)==0x1c0001 && off==28+4*n && b.getInt(p+12)==0 && b.getInt(p+16) and 256==0 && b.getInt(end)==0x80180)
    val names=(0 until n).map{val x=p+off+b.getInt(p+28+4*it);val chars=b.getShort(x).toInt();require(chars>=0 && x+4+2*chars<=end);String(src,x+2,2*chars,Charsets.UTF_16LE)}
    val extra=listOf("queries","package",manager).filter{it !in names};val strings=names+extra
    val resource=(0 until (b.getInt(end+4)-8)/4).single{b.getInt(end+8+4*it)==android.R.attr.name};val ns=names.indexOf("http://schemas.android.com/apk/res/android");val root=names.indexOf("manifest");val queries=strings.indexOf("queries");val pkg=strings.indexOf("package");require(ns>=0 && root>=0)
    // The original is API 22; a copy containing our DEX must declare the host's actual floor.
    val sdkTag=names.indexOf("uses-sdk");val minSdk=(0 until (b.getInt(end+4)-8)/4).single{b.getInt(end+8+4*it)==android.R.attr.minSdkVersion}
    var minAt=-1;var at=end;var rootEnd=-1;var queryEnd=-1
    while(at<src.size){val size=b.getInt(at+4);require(size>=8 && size<=src.size-at);if(b.getInt(at)==0x100102 && b.getInt(at+20)==sdkTag){
            val first=at+16+b.getShort(at+24);val stride=b.getShort(at+26).toInt();val count=b.getShort(at+28).toInt()
            require(stride>=20 && count>0 && first>=at+36 && first+count*stride<=at+size)
            val a=(0 until count).map{first+it*stride}.single{b.getInt(it)==ns && b.getInt(it+4)==minSdk}
            require(minAt<0 && b.getInt(a+12)==0x10000008 && b.getInt(a+16)==22);minAt=a
        };if(b.getInt(at)==0x100103){when(b.getInt(at+20)){root->{require(rootEnd<0);rootEnd=at};queries->{require(queryEnd<0);queryEnd=at}}};at+=size};require(rootEnd>=0 && minAt>=0)
    val nodes=ByteBuffer.allocate(if(queryEnd<0)140 else 80).order(ByteOrder.LITTLE_ENDIAN)
    fun tag(type:Int,length:Int,index:Int){nodes.putInt(0x100000 or type);nodes.putInt(length);nodes.putInt(0);nodes.putInt(-1);nodes.putInt(-1);nodes.putInt(index)}
    fun open(index:Int,attrs:Int){tag(0x102,36+attrs*20,index);nodes.putShort(20);nodes.putShort(20);nodes.putShort(attrs.toShort());repeat(3){nodes.putShort(0)}}
    if(queryEnd<0)open(queries,0);open(pkg,1);val value=strings.indexOf(manager);nodes.putInt(ns);nodes.putInt(resource);nodes.putInt(value);nodes.putInt(0x3000008);nodes.putInt(value);tag(0x103,24,pkg);if(queryEnd<0)tag(0x103,24,queries);require(!nodes.hasRemaining())
    val added=extra.map{it.toByteArray(Charsets.UTF_16LE)};val shift=4*extra.size;val delta=shift+added.sumOf{(it.size+7) and -4};val out=ByteArray(src.size+nodes.capacity()+delta);val w=le(out);val table=p+off
    src.copyInto(out,0,0,table);src.copyInto(out,table+shift,table,end);var cursor=end+shift
    for((i,str) in added.withIndex()){w.putInt(table+4*i,cursor-table-shift);w.putShort(cursor,(str.size/2).toShort());str.copyInto(out,cursor+2);cursor+=(str.size+7) and -4};require(cursor==end+delta)
    val insert=if(queryEnd>=0)queryEnd else rootEnd;src.copyInto(out,cursor,end,insert);nodes.array().copyInto(out,insert+delta);src.copyInto(out,insert+delta+nodes.capacity(),insert)
    val sdk=minAt+delta+(if(minAt>=insert)nodes.capacity() else 0)
    w.putInt(sdk+8,-1);w.putInt(sdk+16,26)
    w.putInt(4,out.size);w.putInt(p+4,end-p+delta);w.putInt(p+8,strings.size);w.putInt(p+16,b.getInt(p+16) and 1.inv());w.putInt(p+20,off+shift);return out
}
