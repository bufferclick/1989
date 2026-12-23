package app.buffer.n1989.studio

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import app.buffer.n1989.title.*
import net.jpountz.lz4.LZ4Factory
import org.json.JSONObject
import java.io.*
import java.nio.ByteBuffer
import java.nio.ByteOrder

private fun le(bytes:ByteArray)=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
/** Replace a string by index in the pinned resources table's global UTF-8 pool. No resource ID changes. */
internal fun launcherLabel(src:ByteArray,name:String):ByteArray {
    val b=le(src);val pool=b.getShort(2).toInt();val h=b.getShort(pool+2).toInt();val n=b.getInt(pool+8);val end=pool+b.getInt(pool+4);val first=pool+b.getInt(pool+20)
    require(b.getShort(0).toInt()==2 && b.getShort(pool).toInt()==1 && h==28 && b.getInt(pool+12)==0 && b.getInt(pool+16) and 256 != 0 && b.getInt(pool+24)==0)
    val old="1989: Subtitle".toByteArray();val idx=(0 until n).single{ i->val p=first+b.getInt(pool+h+i*4);src[p].toInt()==old.size && src[p+1].toInt()==old.size && src.copyOfRange(p+2,p+2+old.size).contentEquals(old) }
    val text=name.toByteArray();require(text.size in 1..64);val extra=(3+text.size+3) and -4
    val dst=ByteArray(src.size+extra);src.copyInto(dst,0,0,end);src.copyInto(dst,end+extra,end);dst[end]=name.length.toByte();dst[end+1]=text.size.toByte();text.copyInto(dst,end+2)
    val out=le(dst);out.putInt(4,dst.size);out.putInt(pool+4,end-pool+extra);out.putInt(pool+16,b.getInt(pool+16) and 1.inv());out.putInt(pool+h+idx*4,end-first);return dst
}
internal class StudioPlan(c:Context,private val stack:Stack):GameCopyPlan {
    private fun read(c:Context,n:String)=JSONObject(c.assets.open(n).bufferedReader().use{it.readText()})
    private val title=Scene(read(c,"profile.json"));private val spec=read(c,"wake.json").also{require(it.getString("stock")==STOCK_SHA && it.getInt("schema")==1)}
    override val packageId=STUDIO_GAME
    override val editBundle=stack.title!=null || stack.wake
    override val extraImages=if(stack.icon==null) emptySet() else spec.getJSONObject("icons").keys().asSequence().toSet()
    override fun resource(name:String,input:ByteArray):ByteArray {
        if(name in extraImages){
            val bytes=requireNotNull(stack.icon);val bmp=BitmapFactory.decodeByteArray(bytes,0,bytes.size);val dims=spec.getJSONObject("icons").getJSONArray(name)
            val scaled=Bitmap.createScaledBitmap(bmp,dims.getInt(0),dims.getInt(1),true)
            try{return ByteArrayOutputStream().also{check(scaled.compress(Bitmap.CompressFormat.PNG,100,it))}.toByteArray()}finally{if(scaled!==bmp)scaled.recycle();bmp.recycle()}
        }
        val b=title.renamed(name,input);val from=CUSTOM.toByteArray(Charsets.UTF_16LE);val to=packageId.toByteArray(Charsets.UTF_16LE);require(from.size==to.size)
        // Only within these two tiny verified identity resources; never rewrite DEX or game libraries.
        val at=(0..b.size-from.size).single{i->b[i]==from[0] && from.indices.all{b[i+it]==from[it]}};to.copyInto(b,at)
        return if(name=="resources.arsc")launcherLabel(b,stack.branding.name) else b
    }
    override fun bundle(input:InputStream,output:OutputStream){
        if(!stack.wake){title.write(input,output,requireNotNull(stack.title));return}
        val src=DataInputStream(input.buffered());output.write(decode(spec.getString(if(stack.title==null)"onlyWakeHeader" else "bothHeader")));src.readFully(ByteArray(title.skip));var pos=title.skip
        stack.title?.let{s->transfer(src,output,title.start-pos);pos=title.start+title.titleWindow(src,output,s)}
        val blocks=spec.getJSONArray("blocks");val lz=LZ4Factory.safeInstance().safeDecompressor()
        for(i in 0 until blocks.length()){
            val r=blocks.getJSONObject(i);val at=r.getInt("sourceAt");transfer(src,output,at-pos);val l=r.getJSONArray("layout");val n=l.getInt(0);val used=l.getInt(1);val packed=ByteArray(used);src.readFully(packed)
            val data=when(l.getInt(2) and 63){0->packed;2,3->lz.decompress(packed,n);else->error("Unknown curve block")};require(data.size==n && hash(data)==r.getString("before"));val b=le(data)
            for(op in listOf("time","slope")){val list=le(decode(r.getString(op)));while(list.hasRemaining()){val off=(list.short.toInt() and 65535)*4;val v=b.getFloat(off);b.putFloat(off,if(op=="time") v/10f else v*10f)}}
            require(hash(data)==r.getString("after")){"Wake curve validation failed."};output.write(data);pos=at+used
        };transfer(src,output,title.sourceBytes-pos);require(src.read()==-1)
    }
}
