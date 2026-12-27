package app.buffer.n1989.studio

import app.buffer.n1989.title.hash
import net.jpountz.lz4.LZ4Factory
import org.json.JSONObject
import java.io.*
import java.util.zip.ZipFile

/** Reuse the installed game's own lettering. Only the user's generated copy
 * gets this asset. The manager contains offsets/metrics, not the font texture. */
internal fun menuLettering(stock:ZipFile,spec:JSONObject):ByteArray {
    val pixels=ByteArrayOutputStream(262144);val blocks=spec.getJSONArray("blocks")
    DataInputStream(stock.getInputStream(stock.getEntry("assets/bin/Data/data.unity3d")).buffered()).use{src->var pos=0L
        for(i in 0 until blocks.length()){val b=blocks.getJSONArray(i);val at=b.getLong(0);require(at>=pos);while(pos<at){val n=src.skip(at-pos);if(n>0)pos+=n else{src.readByte();pos++}}
            val n=b.getInt(1);val c=b.getInt(2);require(n in 1..262144 && c in 1..270000);val encoded=ByteArray(c);src.readFully(encoded);pos+=c
            val raw=when(b.getInt(3)){0->encoded;2,3->LZ4Factory.safeInstance().safeDecompressor().decompress(encoded,n);else->error("Unsupported font block")};val first=b.getInt(4);pixels.write(raw,first,b.getInt(5)-first)
        }
    };val data=pixels.toByteArray();check(data.size==262144 && hash(data)==spec.getString("sha256"));return ByteArrayOutputStream().also{buf->DataOutputStream(buf).use{out->
        val glyphs=spec.getJSONArray("glyphs");out.writeInt(glyphs.length());for(i in 0 until glyphs.length()){val g=glyphs.getJSONArray(i);for(k in 0..4)out.writeShort(g.getInt(k));for(k in 5..7)out.writeFloat(g.getDouble(k).toFloat())};out.write(data)
    }}.toByteArray()
}
