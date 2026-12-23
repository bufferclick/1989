package app.buffer.n1989.studio

import android.content.Context
import android.graphics.BitmapFactory
import android.graphics.drawable.BitmapDrawable
import android.graphics.drawable.Drawable
import android.net.Uri
import app.buffer.n1989.PackageFormat
import app.buffer.n1989.title.STOCK
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.zip.ZipFile
import java.security.MessageDigest
import java.security.DigestOutputStream
import app.buffer.n1989.title.STOCK_SHA
import app.buffer.n1989.title.hex
import org.json.JSONObject

/** Display-only thumbnail from the player's own copy. No stock game artwork ships in 1989. */
internal class OriginalIcon(private val c: Context) {
    private val saved get() = File(c.cacheDir, "selected-source-icon.png")
    fun clear() { saved.delete() }
    fun fromDocument(uri:Uri) {
        val icons=JSONObject(c.assets.open("wake.json").bufferedReader().use { it.readText() }).getJSONObject("icons")
        val path=icons.keys().asSequence().minByOrNull { kotlin.math.abs(icons.getJSONArray(it).getInt(0)-96) } ?: return
        val tmp=File.createTempFile("icon-source-",".apk",c.cacheDir)
        try {
            val digest=MessageDigest.getInstance("SHA-256")
            requireNotNull(c.contentResolver.openInputStream(uri)).use { input -> DigestOutputStream(tmp.outputStream().buffered(),digest).use { output ->
                require(PackageFormat.transfer(input,output,301250979L)==301250979L)
            } }; require(hex(digest.digest())==STOCK_SHA) { "Select the original Mobile 1.3.3 APK." }
            ZipFile(tmp).use { z ->
                val entry=requireNotNull(z.getEntry(path));val bytes=ByteArrayOutputStream().use { out -> z.getInputStream(entry).use { PackageFormat.transfer(it,out,256*1024L) };out.toByteArray() };val dims=icons.getJSONArray(path)
                val opts=BitmapFactory.Options().apply{inJustDecodeBounds=true};BitmapFactory.decodeByteArray(bytes,0,bytes.size,opts)
                require(opts.outMimeType=="image/png" && opts.outWidth==dims.getInt(0) && opts.outHeight==dims.getInt(1));saved.writeBytes(bytes)
            }
        } finally { tmp.delete() }
    }

    fun drawable(override:ByteArray?,selected:Boolean):Drawable? {
        if(override!=null)return BitmapFactory.decodeByteArray(override,0,override.size)?.let { BitmapDrawable(c.resources,it) }
        return runCatching { c.packageManager.getApplicationIcon(STOCK) }.getOrNull()
            ?: if(selected && saved.isFile) BitmapFactory.decodeFile(saved.path)?.let { BitmapDrawable(c.resources,it) } else null
    }
}
