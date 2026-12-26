package app.buffer.n1989.studio

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.Handler
import android.os.Looper
import android.util.LruCache
import android.widget.ImageView
import app.buffer.n1989.PackageFormat
import java.io.ByteArrayOutputStream
import java.net.URI
import java.net.URL
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.ThreadPoolExecutor
import java.util.concurrent.TimeUnit
import javax.net.ssl.HttpsURLConnection

/** Community cards can show public raster thumbnails. Artwork is optional and
 * never authorizes a .roto. No redirects to private hosts, cookies, WebViews,
 * external storage, or arbitrary per-card work queues. */
internal class CatalogueThumbnails {
    companion object {
        private val hosts=setOf("avatars.githubusercontent.com","raw.githubusercontent.com","user-images.githubusercontent.com",
            "images.unsplash.com","i.imgur.com","cdn.discordapp.com","media.discordapp.net")
        fun address(raw:String?):String? {
            if(raw.isNullOrEmpty() || raw.length>2048)return null
            return runCatching { val uri=URI(raw);raw.takeIf { uri.scheme=="https" && uri.host in hosts &&
                uri.port==-1 && uri.rawUserInfo==null && uri.fragment==null && uri.rawPath.startsWith('/') } }.getOrNull()
        }
    }
    private val cache=LruCache<String,Bitmap>(32)
    private val main=Handler(Looper.getMainLooper())
    private val workers=ThreadPoolExecutor(2,2,0,TimeUnit.SECONDS,ArrayBlockingQueue(24),ThreadPoolExecutor.DiscardPolicy())
    private fun read(address:String):Bitmap? {
        val conn=URL(address).openConnection() as HttpsURLConnection
        try { conn.instanceFollowRedirects=false;conn.useCaches=false;conn.connectTimeout=3000;conn.readTimeout=4000
            if(conn.responseCode!=200 || conn.contentLengthLong>262144)return null
            val data=ByteArrayOutputStream();conn.inputStream.use { PackageFormat.transfer(it,data,262144) };val b=data.toByteArray()
            val opt=BitmapFactory.Options().apply { inJustDecodeBounds=true };BitmapFactory.decodeByteArray(b,0,b.size,opt)
            if(opt.outWidth !in 1..2048 || opt.outHeight !in 1..2048 || opt.outMimeType !in setOf("image/png","image/jpeg","image/webp"))return null
            opt.inJustDecodeBounds=false;while(maxOf(opt.outWidth,opt.outHeight)/opt.inSampleSize.coerceAtLeast(1)>256)opt.inSampleSize=2*opt.inSampleSize.coerceAtLeast(1)
            return BitmapFactory.decodeByteArray(b,0,b.size,opt)
        } finally { conn.disconnect() }
    }
    fun show(view:ImageView,address:String){
        cache.get(address)?.let { view.setImageBitmap(it);return }
        workers.execute {
            val image=cache.get(address) ?: runCatching { read(address) }.getOrNull() ?: return@execute
            cache.put(address,image);main.post { if(!workers.isShutdown && view.isAttachedToWindow)view.setImageBitmap(image) }
        }
    }
    fun close(){workers.shutdownNow();main.removeCallbacksAndMessages(null);cache.evictAll()}
}
