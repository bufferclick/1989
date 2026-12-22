package app.buffer.n1989

import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.provider.OpenableColumns
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.WindowInsets
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.File
import java.util.concurrent.Executors
import kotlin.math.max

class Desk : Activity() {
    private enum class Page(val label: String, val number: String) { LIBRARY("Library","01"), SETUP("Setup","02"), LINKS("Links","03") }
    private val ui by lazy { Mono(this) }
    private lateinit var scroll: ScrollView
    private lateinit var body: LinearLayout
    private lateinit var dock: LinearLayout
    private lateinit var session: Session
    private var page=Page.LIBRARY
    private val positions=IntArray(Page.values().size)

    // Keep the import and its file descriptors alive across rotation, not tied to a destroyed Activity.
    private class Session(c: Context) {
        val library=Library(c); val worker=Executors.newSingleThreadExecutor()
        var onChange: (() -> Unit)?=null; var busy=false; var shiz=false; var note=""; var proposed: String?=null
        val bridge=Bridge(c) { msg -> android.os.Handler(android.os.Looper.getMainLooper()).post { report(msg) } }
        fun report(msg: String) { note=msg; onChange?.invoke() }
        fun close() { onChange=null; bridge.close(); worker.shutdown() }
    }
    @Deprecated("Activity retention for the in-flight document import")
    override fun onRetainNonConfigurationInstance(): Any = session

    @Suppress("DEPRECATION")
    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        session=(lastNonConfigurationInstance as? Session) ?: Session(applicationContext)
        page=Page.values().getOrElse(saved?.getInt("tab",0) ?: 0) { Page.LIBRARY }
        saved?.getIntArray("scroll")?.let { a -> a.copyInto(positions,endIndex=minOf(a.size,positions.size)) }
        val shell=ui.column().apply { setBackgroundColor(Mono.ground) }
        window.statusBarColor=Color.BLACK; window.navigationBarColor=Color.BLACK
        if(Build.VERSION.SDK_INT>=30) window.setDecorFitsSystemWindows(false)
        else window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LAYOUT_STABLE or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
        shell.setOnApplyWindowInsetsListener { v,i ->
            if(Build.VERSION.SDK_INT>=30) {
                val b=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout());v.setPadding(b.left,b.top,b.right,b.bottom)
            } else v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom)
            i
        }
        scroll=ScrollView(this).apply { isFillViewport=true; isVerticalScrollBarEnabled=false }
        body=ui.column(); scroll.addView(body); shell.addView(scroll,LinearLayout.LayoutParams(MATCH_PARENT,0,1f))
        dock=ui.column(); shell.addView(dock, MATCH_PARENT, WRAP_CONTENT); setContentView(shell)
        session.onChange={ if(!isDestroyed && !isFinishing) { redraw(); if(hasWindowFocus()) offerPairing() } }
    }
    override fun onSaveInstanceState(out: Bundle) {
        positions[page.ordinal]=scroll.scrollY; out.putInt("tab",page.ordinal);out.putIntArray("scroll",positions);super.onSaveInstanceState(out)
    }
    override fun onResume(){ super.onResume(); redraw(positions[page.ordinal]); offerPairing() }
    override fun onDestroy(){session.onChange=null;if(!isChangingConfigurations)session.close();super.onDestroy()}
    private fun switchTo(next: Page) {
        if(page==next){scroll.smoothScrollTo(0,0);return};positions[page.ordinal]=scroll.scrollY;page=next
        redraw(positions[next.ordinal]);ui.entrance(body)
    }
    private fun redraw(offset: Int=scroll.scrollY) {
        val pkg=Game.selected(this); val rows=session.library.items();body.removeAllViews();dock.removeAllViews()
        // Centre the layout on tablets without changing phone touch targets.
        val gutter=max(16,(resources.configuration.screenWidthDp-620)/2)
        ui.pad(body,gutter,14,22);header()
        when(page){Page.LIBRARY->library(pkg,rows);Page.SETUP->setup(pkg);Page.LINKS->links()}
        if(session.note.isNotBlank() && page!=Page.LINKS){ ui.gap(body,12);ui.text(body,session.note,14,Mono.soft).accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE }
        controls(gutter,pkg);val drawnPage=page;scroll.post{if(page==drawnPage) scroll.scrollTo(0,offset)}
    }
    private fun header(){
        val h=ui.row();body.addView(h)
        h.addView(ImageView(this).apply {setImageResource(R.drawable.wordmark);scaleType=ImageView.ScaleType.FIT_START;contentDescription="1989 by Buffer"},ui.dp(74),ui.dp(46))
        h.addView(View(this),LinearLayout.LayoutParams(0,1,1f));val details=ui.column().apply{gravity=Gravity.END};h.addView(details)
        ui.tag(details,"BY BUFFER");ui.tag(details,"V${BuildConfig.VERSION_NAME}");ui.gap(body,12);ui.rule(body);ui.gap(body,17)
        ui.tag(body,"${page.number}  /  ${page.label.uppercase(java.util.Locale.ROOT)}");ui.gap(body,3)
    }
    private fun library(pkg: String?, rows: List<Library.Item>) {
        ui.title(body,"Overlay stack");ui.text(body,"${rows.count { it.on }} enabled  /  ${rows.size} imported",14,Mono.soft);ui.gap(body,16)
        val game=ui.box(body);ui.tag(game,"GAME CONNECTION");ui.gap(game,4)
        if(pkg==null){
            val found=Game.candidates(this).isNotEmpty()
            if(found){ui.title(game,"Granny: Legacy found",20);ui.text(game,"Confirm your installation before importing.",14,Mono.soft)}
            else {ui.text(game,"granny legacy isn't installed, please install it at:",15);ui.gap(game,8);externalButton(game,"Granny: Legacy",Game.PAGE)}
            ui.gap(game,8);ui.button(game,if(found) "Pair installed game" else "Game setup"){switchTo(Page.SETUP)}
        } else {
            ui.title(game,"Granny: Legacy",21)
            ui.text(game,if(Game.supports(this,pkg)) "Paired · ROTO API 1 declared" else "Paired · local stack only",14,Mono.soft)
        }
        ui.gap(body,19);ui.tag(body,"STACK ORDER  /  TOP FIRST");ui.gap(body,8)
        if(rows.isEmpty()){
            val empty=ui.box(body);ui.title(empty,"No overlays yet",21)
            ui.text(empty,if(pkg==null) "Pair the game in Setup, then import .roto files from your phone." else "Tap import .roto(s) below. In Files, select a package or long-press to choose several.",15,Mono.soft)
            ui.gap(empty,6);ui.text(empty,"don't have any mods? Visit: 1989 Mods below.",13,Mono.soft)
        } else {
            for((i,item) in rows.withIndex()) {
                val card=ui.box(body);ui.tag(card,"%02d  /  %s".format(java.util.Locale.ROOT,i+1,if(item.on)"ENABLED" else "DISABLED"))
                ui.title(card,item.manifest.getString("title"),21);ui.text(card,"${item.manifest.getString("creator")}  /  v${item.manifest.getString("version")}",14,Mono.soft)
                ui.gap(card,8);ui.button(card,"Manage overlay",enabled=!session.busy){manage(item,i,rows.size)};ui.gap(body,8)
            };ui.text(body,"The highest enabled overlay wins when paths overlap.",13,Mono.soft)
        }
    }
    private fun setup(pkg: String?) {
        ui.title(body,"Game setup");ui.text(body,"Pair your copy and choose how to import files.",15,Mono.soft);ui.gap(body,15)
        val game=ui.box(body);ui.tag(game,"INSTALLED GAME");ui.gap(game,5)
        if(pkg!=null){
            ui.title(game,"Granny: Legacy",21);ui.text(game,pkg,14,Mono.soft)
            ui.text(game,if(Game.supports(this,pkg))"The game declares ROTO API 1." else "This game has not declared ROTO support. Imports stay in your local stack.",14,Mono.soft)
            ui.gap(game,10);ui.button(game,"Open game"){val i=packageManager.getLaunchIntentForPackage(pkg);if(i==null)session.report("No launch activity found.") else open(i)}
        } else {
            val matches=Game.candidates(this)
            if(matches.isNotEmpty()){
                ui.title(game,"Granny: Legacy found",20);ui.gap(game,8)
                ui.button(game,"Confirm game",filled=true){AlertDialog.Builder(this).setTitle("Choose your installation").setItems(matches.toTypedArray()){_,i->confirm(matches[i])}.setNegativeButton("Cancel",null).show()}
            } else { ui.text(game,"granny legacy isn't installed, please install it at:",15);ui.gap(game,8);externalButton(game,"Granny: Legacy",Game.PAGE) }
            ui.gap(game,9);ui.text(game,"Different launcher title? Select the original APK of an installed copy.",14,Mono.soft);ui.gap(game,7)
            ui.button(game,"Identify from APK",enabled=!session.busy){pick(APK)}
        }
        ui.gap(body,13);val mode=ui.box(body);ui.tag(mode,"IMPORT ENGINE");ui.title(mode,if(session.shiz)"Shizuku" else "Standard",22)
        ui.text(mode,"Both modes open Android Files and import into 1989. Standard needs no extra service.",14,Mono.soft)
        ui.gap(mode,9);ui.button(mode,if(session.shiz)"Use Standard" else "Use Shizuku",enabled=!session.busy){
            session.shiz=!session.shiz;if(session.shiz){session.bridge.connect();redraw()}else{session.bridge.standard();session.report("Standard file picker ready.")}
        };if(session.shiz && session.bridge.stager==null){ui.gap(mode,6);ui.button(mode,"Connect Shizuku",enabled=!session.busy){session.bridge.connect()}}
    }
    private fun links() {
        ui.title(body,"Project links");ui.text(body,"Open the catalogue or visit the source projects.",15,Mono.soft);ui.gap(body,18)
        fun entry(label: String, domain: String, url: String) {ui.tag(body,domain);ui.gap(body,6);externalButton(body,label,url);ui.gap(body,17)}
        entry("1989 Mods","1989.ro.to",Game.SITE);entry("1989 ROTO on GitHub","github.com/bufferclick/1989roto",Game.ROTO_REPO)
        entry("1989 on GitHub","github.com/bufferclick/1989",Game.APP_REPO)
    }
    private fun controls(gutter: Int,pkg: String?) {
        ui.rule(dock);val inner=ui.column();dock.addView(inner);ui.pad(inner,gutter,9,7)
        if(page==Page.LIBRARY){
            val two=resources.configuration.screenWidthDp>=320 && resources.configuration.fontScale<=1.4f
            val actions=if(two)ui.row() else ui.column();inner.addView(actions)
            ui.button(actions,if(session.busy)"Importing…" else "import .roto(s)",filled=true,enabled=!session.busy&&pkg!=null,weight=two){
                if(session.shiz && session.bridge.stager==null){switchTo(Page.SETUP);session.report("Connect Shizuku, or select Standard.")}else pick(ROTO)
            };ui.gap(actions,7);externalButton(actions,"1989 Mods",Game.SITE,two);ui.gap(inner,7)
        }
        val nav=ui.row();inner.addView(nav)
        Page.values().forEachIndexed { i, dest -> if(i!=0)ui.gap(nav,5)
            ui.button(nav,dest.label,filled=page==dest,weight=true){switchTo(dest)}.apply{isSelected=dest==page;contentDescription="${dest.label} tab"}
        }
    }
    private fun externalButton(p: LinearLayout, label: String, url: String, weight: Boolean=false) =
        ui.button(p,label,link=true,weight=weight){ open(Intent(Intent.ACTION_VIEW,Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE)) }
    private fun open(intent: Intent){try{startActivity(intent)}catch(e:ActivityNotFoundException){session.report("No application can open this link.");android.widget.Toast.makeText(this,"No application can open this link.",android.widget.Toast.LENGTH_SHORT).show()}}
    private fun manage(item: Library.Item,index: Int,total: Int) {
        val options=linkedMapOf((if(item.on) "Disable" else "Enable") to "toggle")
        if(index>0)options["Move up"]="up";if(index<total-1)options["Move down"]="down";options["Remove"]="remove"
        fun apply(op: String) {session.library.edit(item.id,op);redraw()}
        AlertDialog.Builder(this).setTitle(item.manifest.getString("title")).setItems(options.keys.toTypedArray()){_,i->
            val op=options.values.elementAt(i);if(op!="remove")apply(op)else AlertDialog.Builder(this).setMessage("Remove this copy from 1989? Your original .roto is unchanged.").setPositiveButton("Remove"){_,_->apply(op)}.setNegativeButton("Cancel",null).show()
        }.setNegativeButton("Cancel",null).show()
    }
    private fun confirm(pkg: String) {
        AlertDialog.Builder(this).setTitle("Pair this installation?").setMessage("$pkg\n\n1989 remembers the package and its signer on this phone.").setPositiveButton("Pair"){_,_->
            runCatching{Game.bind(this,pkg)}.onSuccess{switchTo(Page.LIBRARY);session.report("Installation paired.")}.onFailure{session.report("Could not verify this installation.")}
        }.setNegativeButton("Cancel",null).show()
    }
    private fun offerPairing() {val pkg=session.proposed?:return;session.proposed=null;confirm(pkg)}
    private fun pick(code: Int) {
        val i=Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE,code==ROTO)
        // .roto has no registered MIME type. Filter by actual filename and validate the archive after selection.
        try{startActivityForResult(i,code)}catch(e:ActivityNotFoundException){session.report("No Android document picker is available.")}
    }
    @Deprecated("Document picker result")
    override fun onActivityResult(code: Int,result: Int,data: Intent?) {
        super.onActivityResult(code,result,data);if(result!=RESULT_OK||data==null||code !in setOf(APK,ROTO))return
        if((data.clipData?.itemCount ?: 1)>16){session.report("Choose at most 16 files at a time.");return}
        val uris=(data.clipData?.let { clip -> (0 until clip.itemCount).mapNotNull{clip.getItemAt(it).uri} } ?: listOfNotNull(data.data)).distinct()
        if(uris.isEmpty()||(code==APK && uris.size!=1)){session.report("No valid selection.");return}
        val s=session;val ctx=applicationContext;val remote=if(s.shiz&&code==ROTO)s.bridge.stager else null
        if(s.shiz&&code==ROTO&&remote==null){session.report("Shizuku disconnected. Switch to Standard or reconnect.");return}
        s.busy=true;s.report("Checking selected files…");s.worker.execute {
            var target: String?=null;val results=mutableListOf<String>()
            for(u in uris){var tmp: File?=null
                try {
                    require(u.scheme=="content"){"Choose a document from Android Files."}
                    val name=ctx.contentResolver.query(u,arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use { if(it.moveToFirst())it.getString(0) else null }
                    require(name?.endsWith(if(code==APK)".apk" else ".roto",true)==true){"Unexpected file extension."}
                    val f=File.createTempFile("selection-",".tmp",ctx.cacheDir);tmp=f
                    requireNotNull(ctx.contentResolver.openFileDescriptor(u,"r")){"File could not be opened."}.use { src ->
                        if(remote!=null) ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_WRITE_ONLY or ParcelFileDescriptor.MODE_TRUNCATE).use { dst -> require(remote.stage(src,dst) in 1..PackageFormat.MAX_ARCHIVE) }
                        else ParcelFileDescriptor.AutoCloseInputStream(ParcelFileDescriptor.dup(src.fileDescriptor)).use { input -> f.outputStream().use{PackageFormat.transfer(input,it,if(code==APK)2L*1024*1024*1024 else PackageFormat.MAX_ARCHIVE)} }
                    };if(code==APK) target=Game.fromApk(ctx,f) else results+="Imported: ${s.library.install(f)}"
                }catch(e:Exception){results+="Not imported: ${e.localizedMessage ?: "invalid selection"}"}finally{tmp?.delete()}
            };android.os.Handler(android.os.Looper.getMainLooper()).post{s.busy=false;s.proposed=target;s.report(results.joinToString("\n"))}
        }
    }
    override fun onWindowFocusChanged(hasFocus: Boolean){super.onWindowFocusChanged(hasFocus);if(hasFocus && ::session.isInitialized)offerPairing()}
    companion object { private const val APK=18;private const val ROTO=19 }
}
