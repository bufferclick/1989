package app.buffer.n1989

import android.content.Context
import android.os.ParcelFileDescriptor
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.nio.file.Files

class Library(private val c:Context) {
    companion object { val lock=Any() }
    private val root=File(c.filesDir,"library").also { it.mkdirs() }
    private val prefs=c.getSharedPreferences("1989.stack",0)
    data class Item(val id:String,val on:Boolean,val manifest:JSONObject)
    fun items():MutableList<Item> = synchronized(lock) {
        val array=JSONArray(prefs.getString("ordered","[]"));(0 until array.length()).map { i -> val row=array.getJSONObject(i); val id=row.getString("id");require(PackageFormat.id.matches(id)); Item(id,row.getBoolean("on"),JSONObject(File(root,"$id/manifest.json").readText())) }.toMutableList()
    }
    private fun save(items:List<Item>) { val a=JSONArray();items.forEach { a.put(JSONObject().put("id",it.id).put("on",it.on)) };check(prefs.edit().putString("ordered",a.toString()).commit()) { "Could not save the stack." } }
    fun install(file:File, validate:(File,JSONObject)->Unit={_,_->}):String = synchronized(lock) {
        val items=items();require(items.size<32) { "Stack limit is 32 mods." };val stage=Files.createTempDirectory(root.toPath(),".stage-").toFile()
        try { val m=PackageFormat.unpack(file,stage);validate(stage,m);val id=m.getString("id");require(items.none { it.id==id }) { "Already imported: $id. Remove the previous copy before replacing it." }
            val dir=File(root,id);if(dir.exists()) check(dir.deleteRecursively()); check(stage.renameTo(dir));items.add(0,Item(id,true,m));try { save(items) } catch(e:Exception){dir.deleteRecursively();throw e}; m.getString("title")
        } finally { stage.deleteRecursively() }
    }
    fun edit(id:String,op:String) = synchronized(lock) { val rows=items();val i=rows.indexOfFirst { it.id==id };require(i>=0);val r=rows[i];when(op){"toggle"-> rows[i]=r.copy(on=!r.on);"up"-> if(i>0){rows.removeAt(i);rows.add(i-1,r)};"down"-> if(i<rows.lastIndex){rows.removeAt(i);rows.add(i+1,r)};"remove"->rows.removeAt(i);else->error("Unknown stack operation")};save(rows);if(op=="remove")File(root,id).deleteRecursively();Unit }
    /** Same first-enabled-file rule for diagnostics and delivery. A lookup is not a read or an ACK. */
    internal fun winningId(path: String): String? = synchronized(lock) {
        require(PackageFormat.path.matches(path))
        items().firstOrNull { it.on && File(root, "${it.id}/$path").isFile }?.id
    }
    fun openWithOwner(path: String): Pair<String, ParcelFileDescriptor> = synchronized(lock) {
        val id = winningId(path) ?: throw java.io.FileNotFoundException(path)
        id to ParcelFileDescriptor.open(File(root, "$id/$path"), ParcelFileDescriptor.MODE_READ_ONLY)
    }
}
