package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.title.hash
import org.json.JSONObject
import java.io.*
import java.util.Base64
import java.util.zip.ZipFile

/** Reframe the original, retained packets on-device. The recipe contains Ogg page
 * headers and codec setup only. Custom audio is appended, never overwrites these bytes. */
internal object OriginalPreview {
    @Synchronized fun file(c:Context,key:String,installed:String?):File {
        require(key in setOf("title","background","chase"));val spec=c.assets.open("song-previews.json").bufferedReader().use { JSONObject(it.readText()).getJSONObject(key) }
        val out=File(c.cacheDir,"preview-$key.ogg");if(out.isFile && hash(out.readBytes())==spec.getString("ogg"))return out
        fun source(z:ZipFile):ByteArray {val count=spec.getInt("bytes");require(count in 1..2097152);val member=spec.getString("member");return DataInputStream(z.getInputStream(requireNotNull(z.getEntry(member)))).use { f->var left=spec.getLong("offset");while(left>0){val skipped=f.skip(left);if(skipped>0)left-=skipped else {f.readByte();left--}};ByteArray(count).also(f::readFully) }}
        val raw=if(installed!=null)ZipFile(installed).use(::source) else ControlFaces.original(c,::source);require(hash(raw)==spec.getString("sha256"))
        val pages=spec.getJSONArray("pages");val buf=ByteArrayOutputStream();var pos=spec.getInt("start")
        for(i in 0 until pages.length()){val head=Base64.getDecoder().decode(pages.getString(i));buf.write(head);if(i<2)continue
            var n=0;for(j in 27 until head.size){val v=head[j].toInt() and 255;n+=v;if(v==255)continue
                require(pos+2+n<=raw.size && (raw[pos].toInt() and 255)+(raw[pos+1].toInt() and 255)*256==n);buf.write(raw,pos+2,n);pos+=2+n;n=0};require(n==0)}
        val bytes=buf.toByteArray();require(hash(bytes)==spec.getString("ogg"));val temp=File.createTempFile("preview",null,c.cacheDir);try{temp.writeBytes(bytes);check(temp.renameTo(out))}finally{temp.delete()};return out
    }
}
