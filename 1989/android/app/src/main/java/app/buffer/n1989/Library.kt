package app.buffer.n1989

import android.content.Context
import android.os.ParcelFileDescriptor
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.UUID
import java.util.zip.ZipFile

class Library(private val c:Context) {
    companion object {
        val lock=Any()
        val uuid=Regex("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
        private const val PREFIX="1989.bundle/1:"
        // Pre-UUID installs retained the validated manifest, not the source ZIP. The
        // catalogue may adopt only these exact historical contents, never a title/slug.
        fun legacyKey(m:JSONObject):String {
            val a=m.getJSONArray("files")
            val parts=listOf("id","version","title","creator","target").map(m::getString)+
                (0 until a.length()).map(a::getJSONObject).sortedBy { it.getString("path") }.map {
                    listOf(it.getString("path"),it.getInt("bytes"),it.getString("sha256")).joinToString("\t") }
            return PackageFormat.digest(parts.joinToString("\n").toByteArray(Charsets.UTF_8))
        }
    }
    private val root=File(c.filesDir,"library").also { it.mkdirs() }
    private val prefs=c.getSharedPreferences("1989.stack",0)
    data class Item(val id:String,val on:Boolean,val manifest:JSONObject,val bundle:String?=null,val dir:String=id)
    fun items():MutableList<Item> = synchronized(lock) {
        val array=JSONArray(prefs.getString("ordered","[]"));(0 until array.length()).map { i ->
            val row=array.getJSONObject(i);val id=row.getString("id");require(PackageFormat.id.matches(id))
            val dir=row.optString("dir",id);require(dir==id || (dir.startsWith(".rev-") && uuid.matches(dir.removePrefix(".rev-"))))
            val bundle=if(row.has("bundle"))row.getString("bundle").also { require(uuid.matches(it)) } else null
            Item(id,row.getBoolean("on"),JSONObject(File(root,"$dir/manifest.json").readText()),bundle,dir)
        }.toMutableList()
    }
    private fun save(items:List<Item>) {
        val a=JSONArray();items.forEach { a.put(JSONObject().put("id",it.id).put("on",it.on).put("dir",it.dir).put("bundle",it.bundle)) }
        check(prefs.edit().putString("ordered",a.toString()).commit()) { "Could not save the stack." }
    }
    data class Imported(val title:String,val version:String,val from:String?) {
        val description get()=if(from==null) "$title v$version" else "$title: v$from → v$version"
    }
    data class FileOffer(val current:Item?, val title:String, val version:String, val bundle:String?)
    private fun bundleOf(file:File)=ZipFile(file).use { z -> z.comment?.takeIf(String::isNotEmpty)?.let { comment ->
        require(comment.startsWith(PREFIX) && uuid.matches(comment.removePrefix(PREFIX))){"Invalid mod bundle ID."};comment.removePrefix(PREFIX)
    } }
    /** A document selection is not permission to replace an installed revision. Inspect
     * exactly the private bytes to be offered; never change the stack during review. */
    fun review(file:File, validate:(File,JSONObject)->Unit):FileOffer {
        val dir=java.nio.file.Files.createTempDirectory(c.cacheDir.toPath(),"review-").toFile()
        try {
            val m=PackageFormat.unpack(file,dir);validate(dir,m);val id=m.getString("id");val family=bundleOf(file);val version=m.getString("version")
            val row=items().firstOrNull{it.id==id || (family!=null && it.bundle==family)}
            if(row!=null){
                require(family!=null && row.bundle==family && row.id==id){"A different mod with that ID is installed."}
                require(PackageFormat.versionCode(version)>PackageFormat.versionCode(row.manifest.getString("version"))){"$id is already installed at this or a newer version."}
            }
            return FileOffer(row,m.getString("title"),version,family)
        }finally{dir.deleteRecursively()}
    }
    fun install(file:File, validate:(File,JSONObject)->Unit={_,_->}):String = put(file,null,null,validate).title
    /** The caller has verified the archive against the reviewed catalogue. Recheck the
     * installed row under lock; a stale offer can never insert, reorder or enable a mod. */
    fun update(file:File, current:Item, bundle:String, version:String, validate:(File,JSONObject)->Unit):String =
        put(file,current,bundle to version,validate).title
    /** First install from the website: an archive must actually declare the reviewed identity.
     * Never replace a row that appeared while a download was in flight. */
    fun installReviewed(file:File,id:String,bundle:String,version:String,validate:(File,JSONObject)->Unit):Imported =
        put(file,null,bundle to version,validate,expectedId=id)
    private fun put(file:File, old:Item?, expected:Pair<String,String>?, validate:(File,JSONObject)->Unit, expectedId:String?=null):Imported = synchronized(lock) {
        val rows=items()
        val bundle=bundleOf(file)
        // A durable preference points at one immutable revision directory. Until commit
        // readers see the old directory, including after process death during extraction.
        val stage=File(root,".rev-"+UUID.randomUUID()).also { check(it.mkdir()) };var committed=false
        try {
            val m=PackageFormat.unpack(file,stage);validate(stage,m);val id=m.getString("id")
            val version=m.getString("version")
            if(expected!=null)require(bundle==expected.first && version==expected.second && id==(old?.id ?: expectedId)){"Not the selected catalogue release."}
            val i=when {
                old!=null -> rows.indexOfFirst { it.id==old.id && it.dir==old.dir }.also { require(it>=0){"The installed mod changed. Check again."} }
                else -> -1
            }
            val previous=rows.getOrNull(i)
            if(previous==null)require(rows.size<32){"Stack limit is 32 mods."}
            require(rows.withIndex().none { (n,r)-> n!=i && (r.id==id || (bundle!=null && r.bundle==bundle)) }){"This mod ID or bundle ID is already in your library."}
            if(i>=0){
                if(old!=null)require(PackageFormat.versionCode(version)>PackageFormat.versionCode(old.manifest.getString("version")) && (old.bundle==null || old.bundle==bundle)){"Not the selected mod release."}
                rows[i]=Item(id,rows[i].on,m,bundle,stage.name)
            } else rows.add(0,Item(id,true,m,bundle,stage.name))
            save(rows);committed=true
            val used=rows.map { it.dir }.toSet();root.listFiles()?.filter { it.name !in used && (it.name.startsWith(".rev-") || it.name==previous?.dir) }?.forEach { it.deleteRecursively() }
            Imported(m.getString("title"),version,previous?.manifest?.getString("version"))
        } finally {if(!committed)stage.deleteRecursively()}
    }
    fun edit(id:String,op:String) = synchronized(lock) { val rows=items();val i=rows.indexOfFirst { it.id==id };require(i>=0);val r=rows[i];when(op){"toggle"-> rows[i]=r.copy(on=!r.on);"up"-> if(i>0){rows.removeAt(i);rows.add(i-1,r)};"down"-> if(i<rows.lastIndex){rows.removeAt(i);rows.add(i+1,r)};"remove"->rows.removeAt(i);else->error("Unknown stack operation")};save(rows);if(op=="remove")File(root,r.dir).deleteRecursively();Unit }
    /** Read one row's own imported artwork, including disabled and shadowed rows.
     * Do not use the stack winner for a library thumbnail. Revision directories are immutable. */
    internal fun artwork(row: Item, path: String) = synchronized(lock) {
        require(path == "overlay/library/icon.png" || path == "overlay/app/icon.png")
        File(root, "${row.dir}/$path").takeIf { it.isFile && it.length() in 1..320L*1024 }?.readBytes()
    }
    internal fun winningId(path: String): String? = synchronized(lock) {
        require(PackageFormat.path.matches(path));items().firstOrNull { it.on && File(root, "${it.dir}/$path").isFile }?.id
    }
    fun openWithOwner(path: String, accepts:(Item)->Boolean={true}): Pair<String, ParcelFileDescriptor> = synchronized(lock) {
        require(PackageFormat.path.matches(path));val item=items().firstOrNull { it.on && accepts(it) && File(root,"${it.dir}/$path").isFile } ?: throw java.io.FileNotFoundException(path)
        item.id to ParcelFileDescriptor.open(File(root,"${item.dir}/$path"),ParcelFileDescriptor.MODE_READ_ONLY)
    }
}
