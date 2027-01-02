package app.buffer.n1989.studio

import android.content.Context
import java.security.MessageDigest
import java.nio.channels.FileChannel
import app.buffer.n1989.title.STOCK_SHA
import app.buffer.n1989.title.hex
import java.io.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.json.JSONObject

/** Files owns the shared-storage grant. Keep only a checked private copy; no URI
 * is reopened at sign time. A refused document cannot replace the selected file. */
internal object SkinProfile {
    private fun dir(c:Context,scope:String):File {require(BetterLayout.validScope(scope));return File(File(c.filesDir,"skin-profiles"),scope)}
    private fun store(c:Context)=c.getSharedPreferences("1989.skin.profiles",0)
    fun current(c:Context,scope:String)=store(c).getString(scope,null)?.also{require(it.matches(Regex("[0-9a-f]{64}")))}
    fun spec(c:Context)=c.assets.open("textures.json").bufferedReader().use{JSONObject(it.readText())}.also{require(it.getString("stock")==STOCK_SHA && it.getInt("schema")==1 && (!it.getBoolean("observer") || c.packageName=="app.buffer.n1989.player.rehearsal"))}
    private fun decode(file:File,spec:JSONObject)=file.inputStream().channel.use { channel ->
        require(channel.size() in 32L..Int.MAX_VALUE.toLong()){"This GLB exceeds Android's single-buffer address range"}
        SkinMesh.decode(channel.map(FileChannel.MapMode.READ_ONLY,0,channel.size()),spec.getJSONArray("bones"),::glbPixels)
    }
    private const val OLD_CACHE=0x534B4E32
    private const val POSED_CACHE=0x534B4E33
    private const val WRIST_CACHE=0x534B4E34
    private const val CACHE=0x534B4E35
    // 26.23 kept optimized streams, not the source GLB. Do not silently drop
    // a saved visual, or claim that its old fitted vertices have been upgraded.
    fun needsSource(c:Context,scope:String):Boolean {
        val id=current(c,scope)?:return false
        return runCatching { DataInputStream(File(dir(c,scope),id).inputStream()).use { it.readInt() in setOf(OLD_CACHE,POSED_CACHE,WRIST_CACHE) } }.getOrDefault(false)
    }
    private fun hash(file:File):String {
        val md=MessageDigest.getInstance("SHA-256");file.inputStream().use{src->val b=ByteArray(65536);while(true){val n=src.read(b);if(n<0)break;md.update(b,0,n)}};return hex(md.digest())
    }
    @Synchronized fun select(c:Context,scope:String,src:InputStream):SkinMesh = src.use { input ->
        val folder=dir(c,scope);check(folder.isDirectory||folder.mkdirs());val temp=File.createTempFile("import-",null,folder)
        try {
            val header=ByteArray(12);val stream=DataInputStream(input);stream.readFully(header)
            val h=ByteBuffer.wrap(header).order(ByteOrder.LITTLE_ENDIAN)
            require(h.int==0x46546c67 && h.int==2){"Expected a GLB 2.0 model"};val length=h.int.toLong() and 0xffffffffL
            require(length in 32L..Int.MAX_VALUE.toLong()){"This GLB exceeds Android's single-buffer address range"}
            require(folder.usableSpace>=length+24L+SkinMesh.NV*72L+SkinMesh.NI*2L+SurfaceAtlas.SIZE*SurfaceAtlas.SIZE*4L){"Not enough free space to optimize this model"}
            temp.outputStream().buffered().use { out->out.write(header);val b=ByteArray(65536);var left=length-header.size
                while(left>0){val n=stream.read(b,0,minOf(left,b.size.toLong()).toInt());require(n>0){"Incomplete GLB"};out.write(b,0,n);left-=n};require(stream.read()==-1){"Unexpected trailing GLB data"} }
            val mesh=decode(temp,spec(c));val cache=File.createTempFile("optimized-",null,folder)
            try {
                DataOutputStream(cache.outputStream().buffered()).use{out->for(i in intArrayOf(CACHE,mesh.count,mesh.triangles,mesh.inputVertices,mesh.inputTriangles,if(mesh.twoSidedPaint)1 else 0))out.writeInt(i);out.write(mesh.vertices);out.write(mesh.indices);mesh.albedo?.let(out::write)}
                val id=hash(cache);val dest=File(folder,id);check(cache.renameTo(dest));check(store(c).edit().putString(scope,id).commit())
                folder.listFiles()?.filter{it!=dest}?.forEach{it.delete()};mesh
            }finally{cache.delete()}
        } finally { temp.delete() }
    }
    @Synchronized fun restore(c:Context,scope:String){val folder=dir(c,scope);check(store(c).edit().remove(scope).commit());folder.listFiles()?.forEach{it.delete()}}
    @Synchronized fun selected(c:Context,scope:String,spec:JSONObject):SkinMesh? {
        val digest=current(c,scope)?:return null;val f=File(dir(c,scope),digest)
        check(hash(f)==digest){"Chosen visual changed; choose the file again"}
        // Old releases stored the original validated GLB. Never delete a user's
        // working selection during an app update. New picks need no second reduction.
        DataInputStream(f.inputStream().buffered()).use { src->val format=src.readInt();if(format in setOf(CACHE,WRIST_CACHE,POSED_CACHE,OLD_CACHE)){
            val n=src.readInt();val t=src.readInt();val ni=src.readInt();val ti=src.readInt()
            check(n in 1..SkinMesh.NV && t in 1..SkinMesh.NI/3 && ni>=n && ti>=t )
            val painted=if(format==CACHE)src.readInt().also{check(it==0 || it==1)}==1 else false
            val base=(if(format==CACHE)24L else 20L)+SkinMesh.NV*72+SkinMesh.NI*2;val colour=SurfaceAtlas.SIZE*SurfaceAtlas.SIZE*4;check((!painted && f.length()==base) || f.length()==base+colour)
            return SkinMesh(ByteArray(SkinMesh.NV*72).also(src::readFully),ByteArray(SkinMesh.NI*2).also(src::readFully),n,t,ni,ti,if(f.length()>base)ByteArray(colour).also(src::readFully) else null,painted)
        }};return decode(f,spec)
    }
    fun apply(block:JSONObject,data:ByteArray,mesh:SkinMesh?,id:Long,manager:String,profile:String){
        fun url(m:String,p:String)="roto1989://$m/textures?profile=$p&pad=".padEnd(190,'0').toByteArray(Charsets.US_ASCII)
        if(block.has("skinUri")){require(manager in setOf("app.buffer.n1989.player","app.buffer.n1989.player.rehearsal")&&BetterLayout.validScope(profile));val at=block.getInt("skinUri");val old=url("app.buffer.n1989.player","global");require(data.copyOfRange(at,at+old.size).contentEquals(old));val link=url(manager,profile);require(link.size==190);link.copyInto(data,at)}
        if(mesh==null)return // restoring the original includes every one of its attached parts
        block.optJSONArray("stockParts")?.let { parts->val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
            for(i in 0 until parts.length()){val row=parts.getJSONArray(i);val off=row.getInt(0);check(b.getInt(off)==row.getInt(1) && b.getLong(off+4)==row.getLong(2));b.putInt(off,0);b.putLong(off+4,0L)}
        }
        mesh.albedo?.let{rgba->if(block.has("albedoAt"))rgba.copyInto(data,block.getInt("albedoAt"));if(block.has("materialAt")){val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);val at=block.getInt("materialAt");check(b.getLong(at)==67L);b.putLong(at,id+(if(mesh.twoSidedPaint)3 else 2))}}
        if(block.has("verticesAt"))mesh.vertices.copyInto(data,block.getInt("verticesAt"));if(block.has("indicesAt"))mesh.indices.copyInto(data,block.getInt("indicesAt"))
        if(block.has("drawCountAt")){val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);val a=block.getInt("drawCountAt");require(b.getInt(a)==SkinMesh.NI);b.putInt(a,mesh.triangles*3)}
        if(block.has("meshAt")){val at=block.getInt("meshAt");val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);require(id>588 && b.getLong(at)==588L);b.putLong(at,id)}
    }
}
