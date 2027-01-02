package app.buffer.n1989.studio

import app.buffer.n1989.ApkIdentity
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import app.buffer.n1989.title.*
import net.jpountz.lz4.LZ4Factory
import org.json.JSONObject
import java.io.*
import java.nio.ByteBuffer
import java.nio.ByteOrder

private fun le(bytes:ByteArray)=ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
/** Append to the first (unstyled) string pool. Keep all resource and attribute string indices stable. */
private fun poolString(src:ByteArray,old:String,fresh:String,utf8:Boolean):ByteArray {
    val b=le(src);val pool=b.getShort(2).toInt();val h=b.getShort(pool+2).toInt();val n=b.getInt(pool+8);val end=pool+b.getInt(pool+4);val first=pool+b.getInt(pool+20)
    val flags=b.getInt(pool+16);require(b.getShort(pool).toInt()==1 && h==28 && b.getInt(pool+12)==0 && ((flags and 256)!=0)==utf8 && b.getInt(pool+24)==0)
    val cs=if(utf8) Charsets.UTF_8 else Charsets.UTF_16LE;val expected=old.toByteArray(cs)
    val idx=(0 until n).single{ i->val p=first+b.getInt(pool+h+i*4)
        val match=if(utf8) src[p].toInt()==old.length && src[p+1].toInt()==expected.size else b.getShort(p).toInt()==old.length
        match && src.copyOfRange(p+2,p+2+expected.size).contentEquals(expected) }
    val text=fresh.toByteArray(cs);require(fresh.length in 1..96 && (!utf8 || text.size<=64));val extra=(2+text.size+(if(utf8)1 else 2)+3) and -4
    val dst=ByteArray(src.size+extra);src.copyInto(dst,0,0,end);src.copyInto(dst,end+extra,end);val out=le(dst)
    if(utf8){dst[end]=fresh.length.toByte();dst[end+1]=text.size.toByte()} else out.putShort(end,fresh.length.toShort())
    text.copyInto(dst,end+2);out.putInt(4,dst.size);out.putInt(pool+4,end-pool+extra);out.putInt(pool+16,flags and 1.inv());out.putInt(pool+h+idx*4,end-first);return dst
}
internal class StudioPlan(c:Context,private val stack:Stack,private val global:Boolean,private val scope:String,cards:List<ModDirectory.Card>):GameCopyPlan {
    private fun read(c:Context,n:String)=JSONObject(c.assets.open(n).bufferedReader().use{it.readText()})
    private val title=Scene(read(c,"profile.json"));private val spec=read(c,"wake.json").also{require(it.getString("stock")==STOCK_SHA && it.getInt("schema")==1)}
    override val packageId=stack.branding.id.also{require(studioPackage(it))}
    override val editBundle=true // Startup and the title/visuals menus belong to the game, not to a slot.
    private val world=read(c,"world.json").also { require(it.getString("stock")==STOCK_SHA && it.getInt("schema")==1) }
    private val music=if(MUSIC in stack.winners)MusicProfile(c,scope).snapshot() else null
    override val extraAudio=music?.members.orEmpty()
    override fun appendAudio(name:String,oldSize:Long,out:OutputStream)=requireNotNull(music).append(name,oldSize,out)
    private val fontMetrics=read(c,"menu-lettering.json")
    override fun lettering(stock:java.util.zip.ZipFile)=menuLettering(stock,fontMetrics)
    private val manager=c.packageName
    private val controls=if(stack.better)BetterLayout.read(c,scope) else null
    private val skin=if(stack.textures)SkinProfile.spec(c) else null
    private val visual=skin?.let{SkinProfile.selected(c,scope,it)}
    private val modes=BuildOptions(c,scope)
    private val optimized=stack.optimized && modes.use("budget")
    private val intro=modes.intro(stack.intro)
    private val baseClock=stack.world["scale"] ?: 1f
    private val classicWake=intro.classicWake(stack.wake)
    private val sceneKey=(if(stack.title!=null) "t" else "-")+(if(intro.needsClock(baseClock)) "i" else "-")
    private val roomKey=sceneKey+(if(stack.selectGrannyRoom) "r" else "-")
    private val mixedKey=roomKey+(if(stack.controlScene) "b" else "-")
    private val rooms=when {
        skin!=null && mixedKey!="----" -> read(c,"visual-$mixedKey.json").also { require(it.getString("stock")==STOCK_SHA && it.getString("key")==mixedKey) }
        skin!=null -> skin
        else -> read(c,when { stack.controlScene->"controls.json";stack.selectGrannyRoom->"room-layouts.json";else->"base-layouts.json" }).let { all->
            require(all.getString("stock")==STOCK_SHA && all.getInt("schema")==1)
            all.getJSONObject("variants").getJSONObject(if(stack.controlScene) roomKey else sceneKey)
        }
    }
    override val extraImages=if(stack.icon==null) emptySet() else spec.getJSONObject("icons").keys().asSequence().toSet()
    private fun encoded(value:String)=android.util.Base64.encodeToString(value.toByteArray(Charsets.UTF_8),android.util.Base64.NO_WRAP)
    private val context=c
    private val catalogue=GameCatalogue(c,stack,cards,intro.selected)
    override fun presentation(stock:java.util.zip.ZipFile)=catalogue.art.toMutableMap().also { out->if(stack.better)for((key,bmp) in ControlFaces.read(context,stock)){val bytes=ByteArrayOutputStream();try{check(bmp.compress(Bitmap.CompressFormat.PNG,100,bytes))}finally{bmp.recycle()};out["pad-$key.png"]=bytes.toByteArray()} }
    override val gameConfig=("format=runtime/2\nruntimeRevision=${GameChanges.runtimeRevision(c)}\ngeometry=${if(stack.controlScene)encoded(read(c,"play-geometry.json").toString()) else ""}\nrooms=${stack.selectGrannyRoom}\nhudSeed=${controls?.encode().orEmpty()}\nedition=${c.packageManager.getPackageInfo(c.packageName,0).versionName}\nlibraryStamp=${GameChanges.library(stack)}\nvisual=${if(stack.textures)SkinProfile.current(c,scope).orEmpty() else ""}\ntracks=${encoded((music?.installed ?: JSONObject()).toString())}\nintroSpeed=${intro.speed}\nintroMode=${intro.selected}\nmeter=${stack.stats}\ncatalogue=${encoded(catalogue.rows.toString())}\nmanager=$manager\nprofile=$scope\nbetter=${stack.better}\nbuttonDrag=${BUTTON_DRAG in stack.winners}\ndynamicStick=${DYNAMIC_STICK in stack.winners}\noptimized=$optimized\nsaturation=${stack.saturation}\nmenu=${stack.menu?.let { android.util.Base64.encodeToString(it.toString().toByteArray(Charsets.UTF_8),android.util.Base64.NO_WRAP) } ?: ""}\n"+
            (if(global) "settingsTransfer=merge/1\nrendererReset=auto/1\nsettingsManager=${c.packageName}\nsettingsSigner=${hash(ApkIdentity.signers(c.packageManager.getPackageInfo(c.packageName,ApkIdentity.flags)).single().toByteArray())}\n" else "")).toByteArray(Charsets.US_ASCII)
    override val nativeCounter=if(stack.stats || stack.menu!=null)setOf("armeabi-v7a","arm64-v8a").associateWith { abi->c.assets.open("frames-$abi.bin").use { it.readBytes() } } else emptyMap()
    override val frameMeter= read(c,"frame-meter.json").let { spec ->
        val data=c.assets.open("frame-meter.bin").use { it.readBytes() };require(data.size==spec.getInt("bytes") && hash(data)==spec.getString("sha256"));spec.getString("member") to data
    }
    override fun resource(name:String,input:ByteArray):ByteArray {
        if(name in extraImages){
            val bytes=requireNotNull(stack.icon);val bmp=BitmapFactory.decodeByteArray(bytes,0,bytes.size);val dims=spec.getJSONObject("icons").getJSONArray(name)
            val scaled=Bitmap.createScaledBitmap(bmp,dims.getInt(0),dims.getInt(1),true)
            try{return ByteArrayOutputStream().also{check(scaled.compress(Bitmap.CompressFormat.PNG,100,it))}.toByteArray()}finally{if(scaled!==bmp)scaled.recycle();bmp.recycle()}
        }
        val b=title.renamed(name,input)
        if(name=="AndroidManifest.xml"){
            val m=poolString(b,CUSTOM,packageId,false)
            val manifest=poolString(m,"com.unity3d.player.UnityPlayerActivity","app.buffer.n1989.game.StatsActivity",false)
            return withDraftVisibility(if(global)withSettingsComponent(manifest) else manifest,manager)
        }
        require(name=="resources.arsc");val r=le(b);val pool=r.getShort(2).toInt();val pkg=pool+r.getInt(pool+4)
        require(r.getShort(pkg).toInt()==0x0200 && r.getShort(pkg+2)>=284);val at=pkg+12;val old=CUSTOM.toByteArray(Charsets.UTF_16LE)
        require(b.copyOfRange(at,at+old.size).contentEquals(old) && (at+old.size until at+256).all{b[it]==0.toByte()})
        b.fill(0,at,at+256);packageId.toByteArray(Charsets.UTF_16LE).copyInto(b,at)
        return poolString(b,"1989: Subtitle",stack.branding.name,true)
    }
    override fun bundle(input:InputStream,output:OutputStream){
        val header=rooms.getJSONObject("headers").getString(if(classicWake) "wg" else "-g")
        val src=DataInputStream(input.buffered());output.write(decode(header));src.readFully(ByteArray(title.skip));var pos=title.skip
        val steps=sortedMapOf<Int,()->Int>()
        val lz=LZ4Factory.safeInstance().safeDecompressor()
        fun blocks(bank:JSONObject, edit:(JSONObject,ByteArray)->ByteArray){
            val rows=bank.getJSONArray("blocks")
            for(i in 0 until rows.length()){
                val r=rows.getJSONObject(i);val start=r.getInt("sourceAt");require(start !in steps)
                steps[start]={
                    val l=r.getJSONArray("layout");val n=l.getInt(0);val used=l.getInt(1)
                    require(n in 1..262144 && used in 1..270000);val packed=ByteArray(used);src.readFully(packed)
                    val data=when(l.getInt(2) and 63){0->packed;2,3->lz.decompress(packed,n);else->error("Unsupported asset block")}
                    require(data.size==n && hash(data)==r.getString("before"));output.write(edit(r,data));used
                }
            }
        }
        if(classicWake)blocks(spec){r,data->
            val b=le(data);for(op in listOf("time","slope")){val list=le(decode(r.getString(op)));while(list.hasRemaining()){val off=(list.short.toInt() and 65535)*4;val v=b.getFloat(off);b.putFloat(off,if(op=="time") v/10f else v*10f)}}
            require(hash(data)==r.getString("after")){"Wake curve validation failed."};data
        }
        world.let { bank->blocks(bank){r,data->
            music?.apply(r,data);val b=le(data)
            // PlayerSettings may also be compacted by the credits recipe. Apply fixed-size
            // graphics edits first so its copy operation carries the new field values along.
            if(optimized)r.optJSONArray("renderBudget")?.let { ops->for(k in 0 until ops.length()){
                val op=ops.getJSONArray(k);val at=op.getInt(0);require(b.getInt(at)==op.getInt(1));b.putInt(at,op.getInt(2))
            } }
            r.optJSONArray("boot")?.let { ops->for(k in 0 until ops.length()){
                val op=ops.getJSONArray(k);val a=op.getInt(1);val v=op.getInt(2);val n=op.getInt(3)
                when(op.getString(0)){
                    "int"->{require(b.getInt(a)==v);b.putInt(a,n)}
                    "copy"->System.arraycopy(data,a,data,v,n)
                    "zero"->data.fill(0,a,a+v)
                    else->error("Unknown built-in boot recipe")
                }
            } }
            val edits=r.getJSONArray("edits");for(j in 0 until edits.length()){
                val e=edits.getJSONObject(j);val off=e.getInt("at");val stock=e.getDouble("stock").toFloat();require(b.getFloat(off)==stock)
                stack.world[e.getString("key")]?.let { b.putFloat(off,stock*it) }
            };data
        } }
        val label=stack.title?.let(title::label)
        rooms.let { bank->blocks(bank){r,data->sceneBlock(r,data,baseClock,intro.speed,label).also { controls?.apply(r,it);if(skin!=null)SkinProfile.apply(r,it,visual,bank.getLong("meshId"),manager,scope) }} }
        for((start,write) in steps){transfer(src,output,start-pos);pos=start+write()}
        transfer(src,output,title.sourceBytes-pos);require(src.read()==-1)
    }
}

/** Only the app supplies byte edits. The mod chooses a supported feature, never offsets or callbacks. */
private fun sceneBlock(r:JSONObject, data:ByteArray, restore:Float, intro:Float, label:ReservedSubtitle?):ByteArray {
    val limit=5*1024*1024 // Includes at most one 1024-square RGBA atlas; emitted as ordinary stored blocks.
    val dest=ByteArray(r.getInt("size").also { require(it in 1..limit) });var from=0;var to=0
    val edits=r.getJSONArray("edits")
    for(i in 0 until edits.length()){
        val e=edits.getJSONArray(i);val at=e.getInt(0);val removed=e.getInt(1);val payload=decode(e.getString(2))
        val length=if(e.length()==3)payload.size else e.getInt(3).also{require(e.length()==4 && it in 1..dest.size)}
        require(at in from..data.size && removed in 0..data.size-at && at-from+length<=dest.size-to)
        data.copyInto(dest,to,from,at);to+=at-from
        // Inflate large atlas edits into the final block, not a second RGBA-sized array.
        if(e.length()==3)payload.copyInto(dest,to) else DataInputStream(java.util.zip.InflaterInputStream(payload.inputStream())).use {
            it.readFully(dest,to,length);require(it.read()==-1)
        }
        to+=length;from=at+removed
    }
    require(dest.size-to==data.size-from);data.copyInto(dest,to,from);require(hash(dest)==r.getString("after")){"Scene validation failed."}
    if(r.has("restoreAt")){val at=r.getInt("restoreAt");val b=le(dest);require(b.getFloat(at)==1f);b.putFloat(at,restore)}
    r.optJSONArray("introArgs")?.let { args->val b=le(dest);require(app.buffer.n1989.game.IntroMultiplier.valid(intro));for(i in 0 until args.length()){
        val arg=args.getJSONArray(i);val offset=arg.getInt(0);val atMax=arg.getDouble(1).toFloat();require(b.getFloat(offset)==atMax);b.putFloat(offset,app.buffer.n1989.game.IntroMultiplier.argument(atMax,intro))
    } }
    if(r.has("titleLengthAt"))requireNotNull(label).writeBody(dest,r.getInt("titleLengthAt"),r.getInt("titleEnd"))
    if(r.has("titleSizeAt"))requireNotNull(label).writeSize(dest,r.getInt("titleSizeAt"))
    return dest
}
