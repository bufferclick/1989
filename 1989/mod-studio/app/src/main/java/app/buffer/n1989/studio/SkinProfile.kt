package app.buffer.n1989.studio

import android.content.Context
import android.util.AtomicFile
import app.buffer.n1989.title.STOCK_SHA
import app.buffer.n1989.title.hash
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
    fun read(src:InputStream):ByteArray=src.use{val bytes=java.io.ByteArrayOutputStream();val b=ByteArray(8192);while(true){val n=it.read(b);if(n==-1)break;require(n>0 && bytes.size()+n<=SkinMesh.MAX_BYTES){"Use a GLB up to 1 MiB"};bytes.write(b,0,n)};bytes.toByteArray()}
    @Synchronized fun select(c:Context,scope:String,src:InputStream):SkinMesh {
        val b=read(src);val mesh=SkinMesh.decode(b,spec(c).getJSONArray("bones"));val digest=hash(b);val folder=dir(c,scope);check(folder.isDirectory||folder.mkdirs());val f=AtomicFile(File(folder,digest))
        val out=f.startWrite();try{out.write(b);f.finishWrite(out)}catch(e:Exception){f.failWrite(out);throw e}
        check(store(c).edit().putString(scope,digest).commit());folder.listFiles()?.filter{it.name!=digest}?.forEach{it.delete()};return mesh
    }
    @Synchronized fun restore(c:Context,scope:String){val folder=dir(c,scope);check(store(c).edit().remove(scope).commit());folder.listFiles()?.forEach{it.delete()}}
    @Synchronized fun selected(c:Context,scope:String,spec:JSONObject):SkinMesh? {val h=current(c,scope)?:return null;val bytes=read(AtomicFile(File(dir(c,scope),h)).openRead());check(hash(bytes)==h){"Chosen visual changed; choose the file again"};return SkinMesh.decode(bytes,spec.getJSONArray("bones"))}
    fun apply(block:JSONObject,data:ByteArray,mesh:SkinMesh?,id:Long,manager:String,profile:String){
        fun url(m:String,p:String)="roto1989://$m/textures?profile=$p&pad=".padEnd(190,'0').toByteArray(Charsets.US_ASCII)
        if(block.has("skinUri")){require(manager in setOf("app.buffer.n1989.player","app.buffer.n1989.player.rehearsal")&&BetterLayout.validScope(profile));val at=block.getInt("skinUri");val old=url("app.buffer.n1989.player","global");require(data.copyOfRange(at,at+old.size).contentEquals(old));val link=url(manager,profile);require(link.size==190);link.copyInto(data,at)}
        if(mesh==null)return
        if(block.has("verticesAt"))mesh.vertices.copyInto(data,block.getInt("verticesAt"));if(block.has("indicesAt"))mesh.indices.copyInto(data,block.getInt("indicesAt"))
        if(block.has("meshAt")){val at=block.getInt("meshAt");val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);require(id>588 && b.getLong(at)==588L);b.putLong(at,id)}
    }
}
