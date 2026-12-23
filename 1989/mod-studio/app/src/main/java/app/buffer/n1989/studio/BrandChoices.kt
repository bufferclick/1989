package app.buffer.n1989.studio

import android.content.Context
import android.content.Intent
import android.graphics.*
import android.net.Uri
import androidx.core.content.FileProvider
import app.buffer.n1989.PackageFormat
import java.io.*
import java.nio.file.Files
import java.nio.file.StandardCopyOption

class GameFiles : FileProvider() {
    companion object {
        fun apk(c:Context)=File(File(c.cacheDir,"game-install").apply { mkdirs() },"Game.apk")
        fun intent(c:Context):Intent {
            val f=apk(c);require(f.isFile);val uri=FileProvider.getUriForFile(c,"${c.packageName}.games",f)
            return Intent(Intent.ACTION_VIEW).setDataAndType(uri,"application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION).putExtra(Intent.EXTRA_RETURN_RESULT,true)
        }
    }
}
internal class BrandChoices(private val c:Context) {
    private val p=c.getSharedPreferences("player-identity",0)
    private val file=File(c.filesDir,"chosen-icon.png")
    val iconMode get()=p.getString("icon","mod") ?: "mod"
    val name get()=p.getString("name","").orEmpty()
    fun useName(v:String) {
        require(v.toByteArray().size<=64 && v.none{it.code<32 || it.code==127}) { "Use a single line up to 64 UTF-8 bytes." }
        p.edit().putString("name",v).apply()
    }
    fun useIcon(mode:String) {require(mode in setOf("mod","stock"));p.edit().putString("icon",mode).apply();file.delete()}
    fun readIcon(uri:Uri) {
        val b=ByteArrayOutputStream().use{ out->requireNotNull(c.contentResolver.openInputStream(uri)).use{PackageFormat.transfer(it,out,16L*1024*1024)};out.toByteArray() }
        val opt=BitmapFactory.Options().apply{inJustDecodeBounds=true};BitmapFactory.decodeByteArray(b,0,b.size,opt)
        val w=opt.outWidth;val h=opt.outHeight;require(opt.outMimeType in setOf("image/png","image/jpeg","image/webp") && w in 1..8192 && h in 1..8192 && w.toLong()*h<=16_777_216){"Choose a PNG, JPG or WebP up to 16 megapixels."}
        opt.inJustDecodeBounds=false;while(maxOf(w,h)/opt.inSampleSize.coerceAtLeast(1)>1024) opt.inSampleSize=opt.inSampleSize.coerceAtLeast(1)*2
        val src=requireNotNull(BitmapFactory.decodeByteArray(b,0,b.size,opt));val dst=Bitmap.createBitmap(256,256,Bitmap.Config.ARGB_8888)
        val tmp=File.createTempFile("chosen-",".png",c.filesDir)
        try {val scale=256f/maxOf(src.width,src.height);val x=(256-src.width*scale)/2;val y=(256-src.height*scale)/2
            Canvas(dst).drawBitmap(src,null,RectF(x,y,256-x,256-y),Paint(Paint.FILTER_BITMAP_FLAG));tmp.outputStream().use{check(dst.compress(Bitmap.CompressFormat.PNG,100,it))};require(tmp.length() in 1..327680)
            Files.move(tmp.toPath(),file.toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);p.edit().putString("icon","custom").apply()
        } finally {tmp.delete();src.recycle();dst.recycle()}
    }
    fun apply(s:Stack):Stack {
        val label=name;val icon=when(iconMode){"custom"->file.takeIf { it.isFile && it.length() in 1..327680 }?.readBytes() ?: s.icon;"stock"->null;else->s.icon}
        val win=s.winners.toMutableMap();if(iconMode!="mod")win.remove(ICON)
        if(label.isNotEmpty() && s.branding.id==STUDIO_GAME)win.remove(EXPORT) // Only the bundle ID survives the label override; no public filename on this path.
        return s.copy(branding=s.branding.copy(name=label.ifEmpty{s.branding.name}),icon=icon,winners=win)
    }
}
