package app.buffer.n1989.title

import android.util.Base64
import net.jpountz.lz4.LZ4Factory
import org.json.JSONArray
import org.json.JSONObject
import java.io.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest

internal const val STOCK = "com.OmegaMegaGigalIntel.GrannyLegacy"
internal const val CUSTOM = "app.buffer.n1989.grannylegacy.custom"
internal const val STOCK_SHA = "1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c"
internal fun hex(b:ByteArray) = b.joinToString("") { "%02x".format(it) }
internal fun hash(b:ByteArray) = hex(MessageDigest.getInstance("SHA-256").digest(b))
internal fun decode(s:String):ByteArray = Base64.decode(s,Base64.NO_WRAP)
internal fun subtitle(s:String):String {
    val line = s.removeSuffix("\n").removeSuffix("\r")
    require(line.length in 1..32 && line == line.trim() && line.all { it.code in 32..126 && it != '<' && it != '>' }) {
        "Use one plain line of 1–32 printable ASCII characters, without TMP tags."
    }; return line
}
internal fun transfer(input:InputStream, out:OutputStream, n:Int) {
    require(n >= 0); val buf=ByteArray(65536);var left=n
    while(left>0){val k=input.read(buf,0,minOf(buf.size,left));if(k<=0)throw EOFException();out.write(buf,0,k);left-=k}
}

/** One reserved, bounded TMP string, never a mod-supplied byte address. The text
 * body and its object table row can live in different compressed source blocks. */
internal class ReservedSubtitle(slot:JSONObject, line:String) {
    private fun styled(s:String)=(slotPrefix+s+slotSuffix).toByteArray(Charsets.US_ASCII)
    private val slotPrefix=slot.getString("prefix")
    private val slotSuffix=slot.getString("suffix")
    private val original=styled("X".repeat(slot.getInt("max")))
    private val replacement=styled(subtitle(line))
    private fun pad(n:Int)=(n+3) and -4
    private val shrink=pad(original.size)-pad(replacement.size)
    init {require(shrink>=0)}
    fun writeBody(dst:ByteArray,at:Int,end:Int){
        val b=ByteBuffer.wrap(dst).order(ByteOrder.LITTLE_ENDIAN)
        require(at>=0 && at+4+pad(original.size)<=end && end<=dst.size && b.getInt(at)==original.size)
        require(dst.copyOfRange(at+4,at+4+original.size).contentEquals(original))
        System.arraycopy(dst,at+4+pad(original.size),dst,at+4+pad(replacement.size),end-at-4-pad(original.size))
        replacement.copyInto(dst,at+4);dst.fill(0,at+4+replacement.size,at+4+pad(replacement.size));dst.fill(0,end-shrink,end)
        b.putInt(at,replacement.size)
    }
    fun writeSize(dst:ByteArray,at:Int){
        val b=ByteBuffer.wrap(dst).order(ByteOrder.LITTLE_ENDIAN);require(at in 0..dst.size-4)
        val old=b.getInt(at);require(old>=4+pad(original.size));b.putInt(at,old-shrink)
    }
}

/** Recipe belongs to this app, never to an imported mod. All executable APK entries are copied as data. */
internal class Scene(private val spec:JSONObject) {
    init { require(spec.getInt("schema")==1 && spec.getString("stock")==STOCK_SHA) }
    val asset=spec.getString("asset")
    val skip=spec.getInt("skip")
    val start=skip+spec.getInt("keep")
    val sourceBytes=spec.getInt("sourceBytes")
    val header:ByteArray get()=decode(spec.getString("header"))
    fun renamed(name:String, bytes:ByteArray):ByteArray {
        val a=spec.getJSONObject("renames").getJSONArray(name)
        for(i in 0 until a.length()) {
            val op=a.getJSONArray(i);val at=op.getInt(0);val old=decode(op.getString(1));val fresh=decode(op.getString(2))
            require(old.size==fresh.size && bytes.copyOfRange(at,at+old.size).contentEquals(old)); fresh.copyInto(bytes,at)
        };return bytes
    }
    fun write(input:InputStream, out:OutputStream, line:String) {
        val src=DataInputStream(input.buffered());out.write(header);src.readFully(ByteArray(skip));transfer(src,out,start-skip)
        val consumed=titleWindow(src,out,line);transfer(src,out,sourceBytes-start-consumed);require(src.read()==-1)
    }
    fun label(line:String)=ReservedSubtitle(spec.getJSONObject("slot"),line)
    fun titleWindow(src:DataInputStream,out:OutputStream,line:String):Int {
        subtitle(line)
        val raw=ByteArray(spec.getInt("rawBytes").also { require(it in 1..32*1024*1024) });val blocks=spec.getJSONArray("blocks")
        var decoded=0;var used=0
        val lz=LZ4Factory.safeInstance().safeDecompressor()
        for(i in 0 until blocks.length()) {
            val b=blocks.getJSONArray(i);val n=b.getInt(0);val c=b.getInt(1);val flag=b.getInt(2) and 63
            when(flag){0->{require(c==n);src.readFully(raw,decoded,n)};2,3->{val packed=ByteArray(c);src.readFully(packed);require(lz.decompress(packed,0,c,raw,decoded,n)==n)};else->error("Unsupported scene encoding.")}
            decoded+=n;used+=c
        }
        require(decoded==raw.size && hash(raw)==spec.getString("rawSha256")) { "Source scene did not match." }
        val dst=ByteArray(spec.getInt("newBytes").also { require(it in 1..33*1024*1024) });val edits=spec.getJSONArray("edits");var r=0;var w=0
        for(i in 0 until edits.length()) {
            val e=edits.getJSONArray(i);val at=e.getInt(0);val bytes=decode(e.getString(2));require(at>=r)
            raw.copyInto(dst,w,r,at);w+=at-r;bytes.copyInto(dst,w);w+=bytes.size;r=at+e.getInt(1)
        }
        require(w+raw.size-r==dst.size);raw.copyInto(dst,w,r)
        val s=spec.getJSONObject("slot");val text=label(line)
        text.writeBody(dst,s.getInt("lengthAt"),s.getInt("objectEnd"));text.writeSize(dst,s.getInt("sizeAt"))
        out.write(dst);return used
    }
}
