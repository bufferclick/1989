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
/** Append to the first (unstyled) string pool. Keep all resource and attribute string indices stable. */
private fun poolString(src:ByteArray,old:String,fresh:String,utf8:Boolean):ByteArray {
    val b=le(src);val pool=b.getShort(2).toInt();val h=b.getShort(pool+2).toInt();val n=b.getInt(pool+8);val end=pool+b.getInt(pool+4);val first=pool+b.getInt(pool+20)
    val flags=b.getInt(pool+16);require(b.getShort(pool).toInt()==1 && h==28 && b.getInt(pool+12)==0 && ((flags and 256)!=0)==utf8 && b.getInt(pool+24)==0)
    val cs=if(utf8) Charsets.UTF_8 else Charsets.UTF_16LE;val expected=old.toByteArray(cs)
    val idx=(0 until n).single{ i->val p=first+b.getInt(pool+h+i*4)
        val match=if(utf8) src[p].toInt()==old.length && src[p+1].toInt()==expected.size else b.getShort(p).toInt()==old.length
        match && src.copyOfRange(p+2,p+2+expected.size).contentEquals(expected) }
    val text=fresh.toByteArray(cs);require(fresh.length in 1..96 && (!utf8 || text.size<=64));val extra=(2+text.size+(if(utf8)1 else 2)+3) and -4
    val dst=ByteArray(src.size+extra);src.copyInto(dst,0,0,end);src.copyInto(dst,end+extra,end);val out=le(dst)
    if(utf8){dst[end]=fresh.length.toByte();dst[end+1]=text.size.toByte()} else out.putShort(end,fresh.length.toShort())
    text.copyInto(dst,end+2);out.putInt(4,dst.size);out.putInt(pool+4,end-pool+extra);out.putInt(pool+16,flags and 1.inv());out.putInt(pool+h+idx*4,end-first);return dst
}
internal class StudioPlan(c:Context,private val stack:Stack):GameCopyPlan {
    private fun read(c:Context,n:String)=JSONObject(c.assets.open(n).bufferedReader().use{it.readText()})
    private val title=Scene(read(c,"profile.json"));private val spec=read(c,"wake.json").also{require(it.getString("stock")==STOCK_SHA && it.getInt("schema")==1)}
    override val packageId=stack.branding.id.also{require(studioPackage(it))}
    override val editBundle=stack.title!=null || stack.wake || stack.world.isNotEmpty()
    private val world=if(stack.world.isEmpty()) null else read(c,"world.json").also { require(it.getString("stock")==STOCK_SHA && it.getInt("schema")==1) }
    override val extraImages=if(stack.icon==null) emptySet() else spec.getJSONObject("icons").keys().asSequence().toSet()
    override fun resource(name:String,input:ByteArray):ByteArray {
        if(name in extraImages){
            val bytes=requireNotNull(stack.icon);val bmp=BitmapFactory.decodeByteArray(bytes,0,bytes.size);val dims=spec.getJSONObject("icons").getJSONArray(name)
            val scaled=Bitmap.createScaledBitmap(bmp,dims.getInt(0),dims.getInt(1),true)
            try{return ByteArrayOutputStream().also{check(scaled.compress(Bitmap.CompressFormat.PNG,100,it))}.toByteArray()}finally{if(scaled!==bmp)scaled.recycle();bmp.recycle()}
        }
        val b=title.renamed(name,input)
        if(name=="AndroidManifest.xml")return poolString(b,CUSTOM,packageId,false)
        require(name=="resources.arsc");val r=le(b);val pool=r.getShort(2).toInt();val pkg=pool+r.getInt(pool+4)
        require(r.getShort(pkg).toInt()==0x0200 && r.getShort(pkg+2)>=284);val at=pkg+12;val old=CUSTOM.toByteArray(Charsets.UTF_16LE)
        require(b.copyOfRange(at,at+old.size).contentEquals(old) && (at+old.size until at+256).all{b[it]==0.toByte()})
        b.fill(0,at,at+256);packageId.toByteArray(Charsets.UTF_16LE).copyInto(b,at)
        return poolString(b,"1989: Subtitle",stack.branding.name,true)
    }
    override fun bundle(input:InputStream,output:OutputStream){
        if(!stack.wake && world==null){title.write(input,output,requireNotNull(stack.title));return}
        val header = world?.getJSONObject("headers")?.getString(when {
            stack.title!=null && stack.wake -> "both"; stack.title!=null -> "title"; stack.wake -> "wake"; else -> "plain"
        }) ?: spec.getString(if(stack.title==null) "onlyWakeHeader" else "bothHeader")
        val src=DataInputStream(input.buffered());output.write(decode(header));src.readFully(ByteArray(title.skip));var pos=title.skip
        // Each operation consumes its own exact stock block. Title can come before OR after the world settings.
        val steps=sortedMapOf<Int,()->Int>()
        stack.title?.let { line -> steps[title.start]={title.titleWindow(src,output,line)} }
        val lz=LZ4Factory.safeInstance().safeDecompressor()
        fun blocks(bank:JSONObject, curves:Boolean){
            val blocks=bank.getJSONArray("blocks")
            for(i in 0 until blocks.length()){
                val r=blocks.getJSONObject(i);val start=r.getInt("sourceAt");require(start !in steps)
                steps[start]={
                    val l=r.getJSONArray("layout");val n=l.getInt(0);val used=l.getInt(1);val packed=ByteArray(used);src.readFully(packed)
                    val data=when(l.getInt(2) and 63){0->packed;2,3->lz.decompress(packed,n);else->error("Unsupported asset block")}
                    require(data.size==n && hash(data)==r.getString("before"));val b=le(data)
                    if(curves){
                        for(op in listOf("time","slope")){val list=le(decode(r.getString(op)));while(list.hasRemaining()){val off=(list.short.toInt() and 65535)*4;val v=b.getFloat(off);b.putFloat(off,if(op=="time") v/10f else v*10f)}}
                        require(hash(data)==r.getString("after")){"Wake curve validation failed."}
                    }else{
                        val edits=r.getJSONArray("edits");for(j in 0 until edits.length()){
                            val e=edits.getJSONObject(j);val off=e.getInt("at");val stock=e.getDouble("stock").toFloat();require(b.getFloat(off)==stock)
                            stack.world[e.getString("key")]?.let { b.putFloat(off,stock*it) }
                        }
                    }
                    output.write(data);used
                }
            }
        }
        if(stack.wake)blocks(spec,true);world?.let { blocks(it,false) }
        for((start,write) in steps){transfer(src,output,start-pos);pos=start+write()}
        transfer(src,output,title.sourceBytes-pos);require(src.read()==-1)
    }
}
