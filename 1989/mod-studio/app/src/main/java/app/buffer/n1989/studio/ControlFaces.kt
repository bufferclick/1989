package app.buffer.n1989.studio

import android.content.Context
import android.graphics.*
import android.net.Uri
import app.buffer.n1989.PackageFormat
import app.buffer.n1989.title.STOCK
import app.buffer.n1989.title.hash
import java.io.*
import java.util.zip.ZipFile
import net.jpountz.lz4.LZ4Factory
import org.json.JSONObject

/** Pixels come from the original APK on THIS device. Read only the reviewed ranges
 * in one forward pass. Never ship, download or invent replacement button art. */
internal object ControlFaces {
    fun load(c:Context):Map<String,Bitmap> = original(c) { read(c,it) }
    fun <T> original(c:Context,block:(ZipFile)->T):T {
        val uri=c.getSharedPreferences("studio",0).getString("uri",null)
        if(uri==null)return ZipFile(c.packageManager.getApplicationInfo(STOCK,0).sourceDir).use(block)
        val doc=Uri.parse(uri);require(doc.scheme=="content")
        val zip=runCatching {c.contentResolver.openFileDescriptor(doc,"r")?.use { ZipFile("/proc/self/fd/${it.fd}") }}.getOrNull()
        if(zip!=null)return zip.use(block)
        // Streaming document providers need not provide a seekable descriptor.
        val temp=File.createTempFile("controls-",".apk",c.cacheDir)
        try {requireNotNull(c.contentResolver.openInputStream(doc)).use{src->temp.outputStream().buffered().use { require(PackageFormat.transfer(src,it,301250979L)==301250979L) }}
            return ZipFile(temp).use(block)
        }finally{temp.delete()}
    }
    fun read(c:Context,z:ZipFile):Map<String,Bitmap> {
        val spec=JSONObject(c.assets.open("control-faces.json").bufferedReader().use{it.readText()})
        data class Slice(val key:String,val start:Int,val end:Int,val n:Int,val used:Int,val kind:Int)
        val blocks=sortedMapOf<Long,MutableList<Slice>>();val textures=mutableMapOf<String,ByteArrayOutputStream>()
        for(key in spec.keys()){val s=spec.getJSONObject(key);val rows=s.getJSONArray("blocks");textures[key]=ByteArrayOutputStream()
            for(i in 0 until rows.length()){val b=rows.getJSONArray(i);blocks.getOrPut(b.getLong(0)){mutableListOf()}.add(Slice(key,b.getInt(4),b.getInt(5),b.getInt(1),b.getInt(2),b.getInt(3)))}
        }
        DataInputStream(z.getInputStream(requireNotNull(z.getEntry("assets/bin/Data/data.unity3d"))).buffered()).use { input->var pos=0L
            for((at,rows) in blocks){val b=rows.first();require(at>=pos && b.n in 1..262144 && b.used in 1..270000)
                while(pos<at){val n=input.skip(at-pos);if(n>0)pos+=n else{input.readByte();pos++}}
                val data=ByteArray(b.used);input.readFully(data);pos+=b.used
                val raw=when(b.kind){0->data;2,3->LZ4Factory.safeInstance().safeDecompressor().decompress(data,b.n);else->error("Unsupported game texture")};require(raw.size==b.n)
                for(s in rows){require(s.used==b.used && s.n==b.n && s.kind==b.kind);textures.getValue(s.key).write(raw,s.start,s.end-s.start)}
            }
        }
        val images=mutableMapOf<String,Bitmap>()
        for((key,stream) in textures){val data=stream.toByteArray();val s=spec.getJSONObject(key);require(hash(data)==s.getString("sha256")){"Different original game"};val w=s.getInt("w");val h=s.getInt("h")
            when(s.getInt("format")){
                1->{require(key=="Labels" && w*h==data.size);val glyphs=s.getJSONObject("letters");for(name in listOf("Drop","Use"))images[name]=word(name.uppercase(java.util.Locale.ROOT),glyphs,data,w)}
                4,47->{val pixels=if(s.getInt("format")==47)EtcFaces.decode(data,w,h) else IntArray(w*h){i->val p=((h-1-i/w)*w+i%w)*4;Color.argb(data[p+3].toInt() and 255,data[p].toInt() and 255,data[p+1].toInt() and 255,data[p+2].toInt() and 255)};images[key]=Bitmap.createBitmap(pixels,w,h,Bitmap.Config.ARGB_8888)}
                else->error("Unknown control face")
            }
        }
        val ring=images.remove("Ring")!!;val knob=images.remove("Knob")!!;val stick=Bitmap.createBitmap(ring.width,ring.height,Bitmap.Config.ARGB_8888);val canvas=Canvas(stick);val paint=Paint(Paint.FILTER_BITMAP_FLAG);val edge=Rect(0,0,stick.width,stick.height)
        paint.colorFilter=LightingColorFilter(Color.rgb(137,137,137),0);canvas.drawBitmap(ring,null,edge,paint);paint.colorFilter=null;canvas.drawBitmap(knob,null,edge,paint);ring.recycle();knob.recycle();images["Joystick"]=stick
        return images
    }
    private fun word(text:String,letters:JSONObject,sdf:ByteArray,width:Int):Bitmap {
        // Baseline and bearings are the game's own bold TMP face. Drop uses its underline style.
        val glyphs=text.map{letters.getJSONArray(it.toString())};val advance=glyphs.sumOf{it.getDouble(6)}.toFloat();val height=80;val baseline=57f
        val out=Bitmap.createBitmap(kotlin.math.ceil(advance+8).toInt(),height,Bitmap.Config.ARGB_8888);val canvas=Canvas(out);val ink=Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG);var at=4f
        for(g in glyphs){val x=g.getInt(0);val y=g.getInt(1);val w=g.getInt(2);val h=g.getInt(3);val pixels=IntArray(w*h){i->val v=sdf[(y+h-1-i/w)*width+x+i%w].toInt() and 255;Color.argb(((v-99)*10).coerceIn(0,255),255,255,255)}
            val tile=Bitmap.createBitmap(pixels,w,h,Bitmap.Config.ARGB_8888);val l=kotlin.math.round(at+g.getDouble(4).toFloat());val t=kotlin.math.round(baseline-g.getDouble(5).toFloat());canvas.drawBitmap(tile,null,RectF(l,t,l+w,t+h),ink);at+=g.getDouble(6).toFloat()
        }
        if(text=="DROP"){ink.color=Color.WHITE;canvas.drawRect(4f,baseline+9,at,baseline+12,ink)};return out
    }
}
