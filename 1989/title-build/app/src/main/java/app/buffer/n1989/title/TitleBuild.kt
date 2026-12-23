package app.buffer.n1989

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.ParcelFileDescriptor
import android.widget.ScrollView
import app.buffer.n1989.title.*
import java.io.File
import java.io.InputStream
import java.nio.ByteBuffer
import java.util.concurrent.Executors
import java.util.zip.ZipFile

/** Local export only. No root, installer, private save access or publisher key. */
class TitleBuild : Activity() {
    private val ui by lazy { DeskUi(this) }
    private val prefs by lazy { getSharedPreferences("title-build",0) }
    private val lib by lazy { Library(applicationContext) }
    private lateinit var session:Session
    private class Session {
        val worker=Executors.newSingleThreadExecutor();var busy=false;var note="";var changed:(()->Unit)?=null
        fun message(text:String){ note=text;changed?.invoke() }
    }
    override fun onRetainNonConfigurationInstance():Any=session
    @Suppress("DEPRECATION") override fun onCreate(saved:Bundle?) {
        super.onCreate(saved);session=lastNonConfigurationInstance as? Session ?: Session()
        session.changed=::draw;draw()
    }
    override fun onDestroy(){session.changed=null;if(!isChangingConfigurations)session.worker.shutdown();super.onDestroy()}
    private val path="overlay/menu/subtitle.txt"
    private fun winner():Pair<String,String>? = synchronized(Library.lock) {
        if(lib.winningId(path)==null)return@synchronized null
        val (id,fd)=lib.openWithOwner(path)
        val b=ParcelFileDescriptor.AutoCloseInputStream(fd).use { src->java.io.ByteArrayOutputStream().also{PackageFormat.transfer(src,it,128)}.toByteArray() }
        id to subtitle(Charsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(b)).toString())
    }
    private fun installed():File? = runCatching { File(packageManager.getApplicationInfo(STOCK,0).sourceDir).takeIf { it.isFile && it.canRead() } }.getOrNull()
    private fun draw(){
        if(isFinishing || isDestroyed)return
        val old=findViewById<ScrollView>(android.R.id.list)?.scrollY ?: 0
        val scroll=ScrollView(this).apply{
            id=android.R.id.list;setBackgroundColor(ui.pageColor)
            if(android.os.Build.VERSION.SDK_INT>=35)setOnApplyWindowInsetsListener { v,ins ->
                val b=ins.getInsets(android.view.WindowInsets.Type.systemBars() or android.view.WindowInsets.Type.displayCutout());v.setPadding(b.left,b.top,b.right,b.bottom);ins
            }
        };val root=ui.col();ui.pad(root,14,16);scroll.addView(root);setContentView(scroll)
        val header=ui.section(root,"Build signed game copy");val body=ui.col();ui.pad(body,14,14);header.content.addView(body)
        ui.body(body,"Mobile 1.3.3  /  Android",13);ui.gap(body,6);ui.body(body,"1989 builds a separate app called 1989: Subtitle. Your original game and saves stay where they are. Only the menu subtitle is supported. Keep this builder installed to update your copy.",15,ui.ink)
        ui.gap(root,12);val steps=ui.section(root,"Build settings");val form=ui.col();ui.pad(form,14,12);steps.content.addView(form)
        val uri=prefs.getString("uri",null);val origin=if(uri!=null) "Selected APK document" else if(installed()!=null) "Installed game APK" else "No source selected"
        ui.body(form,"Source: $origin",15,ui.ink);ui.gap(form,6)
        ui.button(form,"Choose original APK",enabled=!session.busy) { pick(SOURCE) }
        if(uri!=null && installed()!=null){ui.gap(form,4);ui.button(form,"Use installed game",enabled=!session.busy){remember(null);session.message("Using the installed game as source.")}}
        val w=runCatching { winner() };val plain=prefs.getBoolean("plain",false);val selected=w.getOrNull()
        ui.gap(form,14);ui.body(form,when{plain->"Title: original (no new line)";w.isFailure->"Subtitle error: ${w.exceptionOrNull()?.message}";selected==null->"Title: original (no subtitle enabled)";else->"Subtitle: ${selected.second}\n${selected.first}"},15,ui.ink)
        ui.gap(form,6);ui.button(form,"Use Legacy-Granny.roto",enabled=!session.busy) { example() }
        ui.gap(form,4);ui.button(form,"Choose subtitle .roto",enabled=!session.busy){pick(MOD)}
        if(selected!=null || plain){ui.gap(form,4);ui.button(form,if(plain)"Use enabled subtitle" else "Use original title",enabled=!session.busy){prefs.edit().putBoolean("plain",!plain).apply();draw()}}
        ui.gap(form,14);ui.button(form,"Build signed APK",primary=true,enabled=!session.busy&&(uri!=null||installed()!=null)&&(plain||w.isSuccess)){ build(if(plain)null else selected?.second) }
        val msg=session.note.ifBlank { prefs.getString("last",null) ?: "Uses a private key kept on this device. Allow about 1.4 GB free for the build. No automatic installation." }
        ui.gap(form,10);ui.body(form,msg,14,ui.ink).accessibilityLiveRegion=android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE
        if(BuildCopy.output(this).isFile){
            ui.gap(form,8);ui.body(form,"Last built: " + (prefs.getString("built-line",null) ?: "original title") + ". Changing the selection requires a new build.")
            ui.gap(form,6);ui.button(form,"Save signed APK",primary=true,enabled=!session.busy){
            val intent=Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/vnd.android.package-archive").putExtra(Intent.EXTRA_TITLE,BuildCopy.basename)
            runCatching { startActivityForResult(intent,SAVE) }.onFailure { session.message("Android Files is unavailable.") }
        }}
        scroll.post{scroll.scrollTo(0,old)}
    }
    private fun remember(uri:Uri?) {
        val prior=prefs.getString("uri",null);prefs.edit().putString("uri",uri?.toString()).apply()
        if(prior!=null && prior!=uri?.toString())runCatching{contentResolver.releasePersistableUriPermission(Uri.parse(prior),Intent.FLAG_GRANT_READ_URI_PERMISSION)}
    }
    private fun job(initial:String,work:((String)->Unit)->String){
        val s=session;if(s.busy)return;s.busy=true;s.message(initial);val main=Handler(Looper.getMainLooper())
        s.worker.execute {
            val result=runCatching { work { m->main.post{s.message(m)} } }
            main.post{s.busy=false;s.message(result.getOrElse{ "Could not finish: "+(it.localizedMessage ?: it.javaClass.simpleName) })}
        }
    }
    private fun build(line:String?){
        val c=applicationContext;val uri=prefs.getString("uri",null)?.let(Uri::parse);val stock=if(uri==null)installed() else null
        val source:()->InputStream={ if(uri!=null) requireNotNull(c.contentResolver.openInputStream(uri)) else requireNotNull(stock){"Select the source APK again."}.inputStream() }
        job("Starting local build…") { status ->
            val cert=BuildCopy.run(c,source,line,status);val last="Verified APK: ${line ?: "original title"}\nSigner: ${cert.take(16)}… · $CUSTOM"
            c.getSharedPreferences("title-build",0).edit().putString("last",last).putString("built-line",line).apply();last
        }
    }
    private fun example(){
        val c=applicationContext;job("Opening the example pack…") {
            synchronized(Library.lock) {
                val id="buffer.legacy-granny";val name=lib.items().firstOrNull{ it.id==id }
                if(name==null){c.assets.open("Legacy-Granny.roto").use{ install(it) }}
                else {
                    val rows=name.manifest.getJSONArray("files")
                    require(rows.length()==1 && rows.getJSONObject(0).getString("path")==path &&
                        rows.getJSONObject(0).getString("sha256")==PackageFormat.digest("Legacy: Granny".toByteArray())) {
                        "A different pack uses the example ID. Remove it from Library before selecting the example."
                    }
                    if(!name.on)lib.edit(id,"toggle")
                }
                repeat(lib.items().indexOfFirst{it.id==id}.coerceAtLeast(0)){lib.edit(id,"up")}
            }
            prefs.edit().putBoolean("plain",false).apply();"Selected the Legacy Granny pack. Build to apply the current subtitle."
        }
    }
    private fun install(src:InputStream){val tmp=File.createTempFile("subtitle-",".roto",cacheDir)
        try{
            tmp.outputStream().use{PackageFormat.transfer(src,it,PackageFormat.MAX_ARCHIVE)}
            ZipFile(tmp).use { z ->
                val e=requireNotNull(z.getEntry(path)){"This pack has no menu subtitle."};require(e.size in 1..128){"Subtitle is too long."}
                val data=java.io.ByteArrayOutputStream();z.getInputStream(e).use{PackageFormat.transfer(it,data,128)}
                subtitle(Charsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(data.toByteArray())).toString())
            }
            lib.install(tmp)
        } finally{tmp.delete()}}
    private fun pick(code:Int){val i=Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");runCatching{startActivityForResult(i,code)}.onFailure{session.message("Android Files is unavailable.")}}
    @Deprecated("Document picker result") override fun onActivityResult(code:Int,result:Int,data:Intent?){super.onActivityResult(code,result,data);if(result!=RESULT_OK)return
        val uri=data?.data?.takeIf{it.scheme=="content"} ?: return;val c=applicationContext
        when(code){SOURCE->runCatching{contentResolver.takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);remember(uri);session.message("Selected document. The complete APK is checked before building.")}.onFailure{session.message("Choose a local APK from a document provider with persistent access.")}
            MOD->job("Validating the pack…"){requireNotNull(c.contentResolver.openInputStream(uri)).use(::install);prefs.edit().putBoolean("plain",false).apply();"Pack imported. Build to apply the current subtitle."}
            SAVE->job("Exporting the last verified build…"){require(uri.toString()!=prefs.getString("uri",null)){"Choose a new document, not the source APK."};val f=BuildCopy.output(c);require(f.isFile){"Rebuild the APK first."};val count=requireNotNull(c.contentResolver.openOutputStream(uri,"wt")).use{dst->f.inputStream().use{it.copyTo(dst,131072)}};require(count==f.length());"Saved signed APK. Open it in Android Files to install the separate copy."}
        }
    }
    companion object {private const val SOURCE=1;private const val MOD=2;private const val SAVE=3}
}
