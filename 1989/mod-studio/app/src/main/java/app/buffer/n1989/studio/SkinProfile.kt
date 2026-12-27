package app.buffer.n1989.studio

import android.content.Context
import java.security.MessageDigest
import java.nio.channels.FileChannel
import app.buffer.n1989.title.STOCK_SHA
import app.buffer.n1989.title.hex
import java.io.File
import java.io.InputStream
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
        require(channel.size() in 32L..SkinMesh.MAX_BYTES.toLong()){"Use an embedded GLB up to 64 MiB"}
        SkinMesh.decode(channel.map(FileChannel.MapMode.READ_ONLY,0,channel.size()),spec.getJSONArray("bones"))
    }
    @Synchronized fun select(c:Context,scope:String,src:InputStream):SkinMesh = src.use { input ->
        val folder=dir(c,scope);check(folder.isDirectory||folder.mkdirs());val temp=File.createTempFile("import-",null,folder)
        try {
            val md=MessageDigest.getInstance("SHA-256");val chunk=ByteArray(64*1024);var total=0L
            temp.outputStream().use { out->while(true){val n=input.read(chunk);if(n<0)break;total+=n;require(n>0 && total<=SkinMesh.MAX_BYTES){"Use a GLB up to 64 MiB"};md.update(chunk,0,n);out.write(chunk,0,n)} }
            val mesh=decode(temp,spec(c));val digest=hex(md.digest());check(temp.renameTo(File(folder,digest)))
            check(store(c).edit().putString(scope,digest).commit());folder.listFiles()?.filter{it.name!=digest}?.forEach{it.delete()};mesh
        } finally { temp.delete() }
    }
    @Synchronized fun restore(c:Context,scope:String){val folder=dir(c,scope);check(store(c).edit().remove(scope).commit());folder.listFiles()?.forEach{it.delete()}}
    @Synchronized fun selected(c:Context,scope:String,spec:JSONObject):SkinMesh? {
        val digest=current(c,scope)?:return null;val f=File(dir(c,scope),digest)
        require(f.length() in 32L..SkinMesh.MAX_BYTES.toLong());val md=MessageDigest.getInstance("SHA-256")
        f.inputStream().use { input->val chunk=ByteArray(64*1024);while(true){val n=input.read(chunk);if(n<0)break;md.update(chunk,0,n)} }
        check(hex(md.digest())==digest){"Chosen visual changed; choose the file again"};return decode(f,spec)
    }
    fun apply(block:JSONObject,data:ByteArray,mesh:SkinMesh?,id:Long,manager:String,profile:String){
        fun url(m:String,p:String)="roto1989://$m/textures?profile=$p&pad=".padEnd(190,'0').toByteArray(Charsets.US_ASCII)
        if(block.has("skinUri")){require(manager in setOf("app.buffer.n1989.player","app.buffer.n1989.player.rehearsal")&&BetterLayout.validScope(profile));val at=block.getInt("skinUri");val old=url("app.buffer.n1989.player","global");require(data.copyOfRange(at,at+old.size).contentEquals(old));val link=url(manager,profile);require(link.size==190);link.copyInto(data,at)}
        if(mesh==null)return
        if(block.has("verticesAt"))mesh.vertices.copyInto(data,block.getInt("verticesAt"));if(block.has("indicesAt"))mesh.indices.copyInto(data,block.getInt("indicesAt"))
        if(block.has("drawCountAt")){val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);val a=block.getInt("drawCountAt");require(b.getInt(a)==SkinMesh.NI);b.putInt(a,mesh.triangles*3)}
        if(block.has("meshAt")){val at=block.getInt("meshAt");val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);require(id>588 && b.getLong(at)==588L);b.putLong(at,id)}
    }
}
