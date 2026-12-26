package app.buffer.n1989

import org.json.JSONArray
import org.json.JSONObject
import java.io.*
import java.security.MessageDigest
import java.util.zip.ZipFile

object PackageFormat {
    const val MAX_ARCHIVE = 17L * 1024 * 1024
    const val MAX_DATA = 16L * 1024 * 1024
    private const val FILE_LIMIT = 4L * 1024 * 1024
    private const val SEG = "[a-z0-9][a-z0-9_-]{0,47}"
    val path = Regex("overlay/(?:$SEG/){0,5}$SEG\\.(png|json|txt)")
    val id = Regex("[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}")
    private val png = byteArrayOf(-119,80,78,71,13,10,26,10)
    fun versionCode(v:String):Long {
        require(v.matches(Regex("[0-9]{1,4}(?:[.][0-9]{1,4}){1,2}")))
        val p=v.split('.').map(String::toLong);return p[0]*100_000_000L+p[1]*10_000L+p.getOrElse(2){0L}
    }
    fun transfer(input: InputStream, out: OutputStream, limit: Long): Long {
        val buf = ByteArray(32768); var sum = 0L
        while (true) { val n = input.read(buf); if (n < 0) return sum
            sum += n; require(sum <= limit) { "File exceeds the ROTO size limit." }; out.write(buf,0,n) }
    }
    fun digest(bytes: ByteArray) = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    private fun keys(o: JSONObject, vararg names: String) = require(o.keys().asSequence().toSet() == names.toSet()) { "Unexpected manifest fields." }
    private fun text(o: JSONObject,k:String):String { val v=o.get(k); require(v is String && v.isNotBlank() && v == v.trim() && v.toByteArray().size <= 96 && v.none { it.code < 32 || it.code == 127 }) { "Invalid $k." }; return v }
    private fun utf8(b:ByteArray) = Charsets.UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(b)).toString()
    // destination is an empty private staging directory; files become visible only on successful commit.
    fun unpack(archive:File,destination:File):JSONObject {
        require(archive.length() in 1..MAX_ARCHIVE && destination.isDirectory && destination.list()?.isEmpty()==true)
        ZipFile(archive).use { z ->
            require(z.size() in 2..65) { "Expected 1–64 overlay files." }
            val all=z.entries().asSequence().toList(); val names=all.map { it.name }.toSet()
            require("manifest.json" in names || names.none { it.endsWith(".roto",ignoreCase=true) }) { "Extract the download ZIP first, then choose the .roto files inside it." }
            require(names.size==all.size && all.none { it.isDirectory } && names.all { it=="manifest.json" || path.matches(it) }) { "Unknown, duplicate or unsafe entry." }
            fun read(name:String,max:Long):ByteArray { val e=z.getEntry(name) ?: error("Missing $name"); require(e.size in 1..max) { "Invalid length for $name" }; return z.getInputStream(e).use { src -> ByteArrayOutputStream().use { b -> transfer(src,b,max);b.toByteArray() } } }
            val m=JSONObject(utf8(read("manifest.json",65536))); keys(m,"schema","id","title","creator","version","target","files")
            require(m.get("schema")==1 && text(m,"target")=="granny-legacy-android") { "Incompatible overlay format or target." }
            require(text(m,"id").let { it.length<=64 && id.matches(it) } && Regex("[0-9]{1,4}(?:\\.[0-9]{1,4}){1,2}").matches(text(m,"version"))) { "Invalid overlay ID or version." }
            text(m,"title");text(m,"creator");val rows=m.getJSONArray("files"); val seen=mutableSetOf("manifest.json");var total=0L
            require(rows.length()==names.size-1)
            for (i in 0 until rows.length()) { val row=rows.getJSONObject(i);keys(row,"path","bytes","sha256");val name=row.getString("path")
                require(path.matches(name) && seen.add(name) && name in names); val size=row.get("bytes"); require(size is Int && size.toLong() in 1..FILE_LIMIT)
                total+=size;require(total<=MAX_DATA);val b=read(name,size.toLong());require(b.size==size && digest(b)==row.getString("sha256")) { "Integrity check failed for $name." }
                when(name.substringAfterLast('.')) { "png" -> require(b.take(8).toByteArray().contentEquals(png)); "txt" -> utf8(b); "json" -> { val s=utf8(b).trim(); if(s.startsWith("[")) JSONArray(s) else JSONObject(s) } }
                val dest=File(destination,name);dest.parentFile!!.mkdirs();dest.writeBytes(b)
            };require(seen==names);File(destination,"manifest.json").writeText(m.toString());return m
        }
    }
}
