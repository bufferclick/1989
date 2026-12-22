package app.buffer.n1989

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.res.ColorStateList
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
import android.widget.*
import java.io.File
import java.util.concurrent.Executors
import kotlin.math.max

class Desk : Activity() {
    private val ui by lazy { ForumUi(this) }
    private lateinit var stage:FrameLayout
    private lateinit var scroll:ScrollView
    private lateinit var nav:ForumNav
    private lateinit var actionArea:LinearLayout
    private lateinit var notice:TextView
    private lateinit var session:Session
    private var stack:StackPage?=null
    private var page=Page.LIBRARY
    private var gutter=10
    private val positions=IntArray(Page.values().size)
    private var installation=HostState(null,emptyList())
    private var detailKey=""
    private var importKey=""
    private var noticeEpoch=0
    private var lastReport=-1

    // Retained state owns no Activity or page views. UI work is only dispatched to the current Activity.
    private class Session(c:Context) {
        val library=Library(c);val worker=Executors.newSingleThreadExecutor()
        var onChange:(()->Unit)?=null;var busy=false;var shiz=false;var note="";var proposed:String?=null
        var done=0;var total=0;var reportNumber=0
        var rows=library.items().toList()
        val bridge=Bridge(c){msg->android.os.Handler(android.os.Looper.getMainLooper()).post{report(msg)}}
        fun report(msg:String){note=msg;reportNumber++;onChange?.invoke()}
        fun close(){onChange=null;bridge.close();worker.shutdown()}
    }
    @Deprecated("Retain in-flight file descriptors during configuration changes")
    override fun onRetainNonConfigurationInstance():Any=session

    @Suppress("DEPRECATION")
    override fun onCreate(saved:Bundle?){
        super.onCreate(saved);session=(lastNonConfigurationInstance as? Session)?:Session(applicationContext)
        page=Page.values().getOrElse(saved?.getInt("tab",0)?:0){Page.LIBRARY}
        saved?.getIntArray("scroll")?.let{it.copyInto(positions,endIndex=minOf(it.size,positions.size))}
        gutter=max(10,(resources.configuration.screenWidthDp-660)/2)
        val shell=ui.col().apply{setBackgroundColor(ForumUi.page)}
        window.statusBarColor=ForumUi.black;window.navigationBarColor=ForumUi.black
        if(Build.VERSION.SDK_INT>=30)window.setDecorFitsSystemWindows(false) else window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LAYOUT_STABLE or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
        shell.setOnApplyWindowInsetsListener{v,i->if(Build.VERSION.SDK_INT>=30){val b=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout());v.setPadding(b.left,b.top,b.right,b.bottom)}else v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom);i}
        val head = ui.row().apply { background = ui.charcoal(); ui.pad(this, gutter + 4, 9) }
        shell.addView(head)
        head.addView(ui.glyph(R.drawable.wordmark, ForumUi.white), ui.dp(74), ui.dp(48)); ui.gap(head, 12)
        val brand = ui.col(); head.addView(brand, ui.stretch())
        brand.addView(ui.text("Mod Manager", 22, ForumUi.white, ui.bold)); ui.gap(brand, 2)
        brand.addView(ui.text("Granny: Legacy for Android", 13, ForumUi.stripe))
        ui.gap(head, 5); val stamp = ui.col().apply { gravity = Gravity.END }; head.addView(stamp)
        stamp.addView(ui.text("v${BuildConfig.VERSION_NAME}", 13, ForumUi.white, ui.bold))
        ui.gap(stamp, 2); stamp.addView(ui.text("by Buffer", 12, ForumUi.stripe))
        head.contentDescription = "1989 Mod Manager by Buffer, version ${BuildConfig.VERSION_NAME}"
        ui.rule(shell, ForumUi.frame)
        stage = FrameLayout(this).apply { id = R.id.page_viewport }; shell.addView(stage, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
        val dock = ui.col().apply { background = ui.silver() }; shell.addView(dock, MATCH_PARENT, WRAP_CONTENT); ui.rule(dock, ForumUi.frame)
        val inside = ui.col(); ui.pad(inside, gutter, 5, 5); dock.addView(inside)
        notice = ui.text("", 13).apply {
            visibility = View.GONE; background = ui.bevel(ForumUi.paper, ForumUi.stripe, ForumUi.hair)
            ui.pad(this, 8, 5); accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }; inside.addView(notice)
        actionArea = ui.col(); inside.addView(actionArea)
        nav = ForumNav(ui, page, ::switchTo).apply { id = R.id.bottom_tabs }; inside.addView(nav)
        setContentView(shell);session.onChange={if(!isDestroyed&&!isFinishing){refresh();if(hasWindowFocus())offerPairing()}}
    }
    override fun onResume(){super.onResume();installation=readHost();if(stage.childCount==0)buildPage(initial=true) else refresh();offerPairing()}
    override fun onSaveInstanceState(out:Bundle){if(::scroll.isInitialized)positions[page.ordinal]=scroll.scrollY;out.putInt("tab",page.ordinal);out.putIntArray("scroll",positions);super.onSaveInstanceState(out)}
    override fun onDestroy(){session.onChange=null;if(!isChangingConfigurations)session.close();super.onDestroy()}
    private fun readHost():HostState {val p=Game.selected(this);return HostState(p,if(p==null)Game.candidates(this) else emptyList(),p!=null&&Game.supports(this,p))}
    private fun key(h:HostState)="${h.pkg}/${h.matches}/${h.supports}/${session.shiz}/${session.bridge.stager!=null}/${session.busy}"
    private fun switchTo(next:Page){
        if(next==page){if(Motion.allowed())scroll.smoothScrollTo(0,0)else scroll.scrollTo(0,0);return};positions[page.ordinal]=scroll.scrollY
        val direction=if(next.ordinal>page.ordinal)1 else -1;page=next;nav.select(page,true);buildPage(direction=direction)
    }
    private fun buildPage(initial:Boolean=false,direction:Int=0,h:HostState=installation){
        val old=stage.getChildAt(0);Motion.pageOut(stage,old)
        scroll=ScrollView(this).apply{isFillViewport=true;isVerticalScrollBarEnabled=false}
        val body = ui.col(); ui.pad(body, gutter, 7, 16); scroll.addView(body); stage.removeAllViews(); stage.addView(scroll)
        val crumb = ui.text("1989  »  Mod Manager  »  ${page.label}", 13, ForumUi.muted)
        ui.pad(crumb, 1, 3, 7); body.addView(crumb); stack = null; detailKey = key(h)
        val segments=when(page){
            Page.LIBRARY->{val p=StackPage(ui,body,{switchTo(Page.SETUP)},{external(Game.PAGE)},::manage);stack=p;p.bind(h,session.rows,session.busy,false);p.entranceTargets}
            Page.SETUP->buildSetup(body,h)
            Page.LINKS->buildLinks(body)
        }
        updateDock(h);updateNotice();val thisScroll=scroll;val y=positions[page.ordinal];thisScroll.post{thisScroll.scrollTo(0,y)}
        if(direction!=0)Motion.enter(scroll,ui.dp(16).toFloat()*direction,horizontal=true)
        if(initial||direction!=0){segments.forEachIndexed{i,v->Motion.enter(v,ui.dp(9).toFloat(),(i.coerceAtMost(3)*25).toLong())};if(initial)Motion.enter(nav,ui.dp(12).toFloat(),85)}
    }
    private fun refresh(){
        if(stage.childCount==0)return
        val h=installation;if(page==Page.SETUP&&detailKey!=key(h)){positions[page.ordinal]=scroll.scrollY;buildPage(h=h);return}
        stack?.bind(h,session.rows,session.busy,true);updateDock(h);updateNotice()
    }
    private fun buildSetup(body: LinearLayout, h: HostState): List<View> {
        val game = ui.section(body, "Game setup")
        val record = ui.col(); ui.pad(record, 10, 9); game.content.addView(record)
        record.addView(ui.text("Granny: Legacy", 17, ForumUi.ink, ui.bold)); ui.gap(record, 5)
        when {
            h.pkg != null -> {
                ui.body(record, h.pkg)
                ui.body(record, if (h.supports) "This installation declares ROTO API 1." else "Paired. This installation has not declared ROTO support; the stack is local.")
                ui.gap(record, 7)
                ui.button(record, "Open game", primary = true, iconRes = R.drawable.ic_sports_esports, left = true) {
                    val intent = packageManager.getLaunchIntentForPackage(h.pkg)
                    if (intent != null) open(intent) else session.report("No launch activity found.")
                }
            }
            h.matches.isNotEmpty() -> {
                ui.body(record, "Found an installation. Confirm the package before importing."); ui.gap(record, 7)
                ui.button(record, "Confirm game", primary = true, iconRes = R.drawable.ic_check, left = true) { chooseGame(h.matches) }
            }
            else -> {
                ui.body(record, "granny legacy isn't installed, please install it at:"); ui.gap(record, 7)
                ui.button(record, "Granny: Legacy", primary = true, link = true, iconRes = R.drawable.ic_file_download, left = true) { external(Game.PAGE) }
            }
        }
        if (h.pkg == null) {
            ui.rule(game.content)
            ui.entry(game.content, "Identify from APK", "Match an original APK to your installed copy.", R.drawable.ic_folder_open) {
                if (!session.busy) pick(APK) else session.report("Wait for the import to finish.")
            }
        }
        ui.gap(body, 12); val mode = ui.section(body, "Import settings")
        ui.entry(mode.content, if (session.shiz) "Shizuku" else "Standard",
            if (session.shiz && session.bridge.stager == null) "Disconnected. Choose a file engine." else "Change the file engine.", R.drawable.ic_tune) { engineSheet() }
        val note = ui.col(); ui.pad(note, 10, 9); mode.content.addView(note)
        ui.body(note, "Both engines open Android Files. Your original documents and the game’s private storage are left alone.")
        return listOf(game.outer, mode.outer)
    }
    private fun buildLinks(body: LinearLayout): List<View> {
        val directory = ui.section(body, "Project links")
        ui.entry(directory.content, "1989 Mods", "Browse Granny: Legacy overlays at 1989.ro.to.", R.drawable.ic_public, true) { external(Game.SITE) }
        ui.entry(directory.content, "1989 ROTO on GitHub", "Website, mod compiler and author instructions.", R.drawable.ic_folder_open, true) { external(Game.ROTO_REPO) }
        ui.entry(directory.content, "1989 on GitHub", "Android releases and source code.", R.drawable.ic_code, true) { external(Game.APP_REPO) }
        return listOf(directory.outer)
    }
    private fun updateDock(h:HostState){
        val k="${page==Page.LIBRARY}/${h.pkg!=null}/${session.busy}/${session.done}/${session.total}"
        if(k==importKey)return;importKey=k;actionArea.removeAllViews();if(page!=Page.LIBRARY)return
        if(session.busy){val p=ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);p.max=max(session.total,1);p.progress=session.done;p.isIndeterminate=session.total<=1;p.progressTintList=ColorStateList.valueOf(ForumUi.ink);p.contentDescription="Import progress";actionArea.addView(p,MATCH_PARENT,ui.dp(3));ui.gap(actionArea,4)}
        val hint=ui.text("don't have any mods? Visit:",12,ForumUi.muted);hint.gravity=Gravity.END;actionArea.addView(hint);ui.gap(actionArea,4)
        val actions=ui.row();actionArea.addView(actions)
        // Stack actions vertically at large text settings; the scroll area takes the remaining height.
        val two=resources.configuration.screenWidthDp>=345 && resources.configuration.fontScale<=1.3f
        if(!two)actions.orientation=LinearLayout.VERTICAL
        ui.button(actions,if(session.busy)"Checking files…" else "import .roto(s)",primary=true,enabled=!session.busy&&h.pkg!=null,iconRes=R.drawable.ic_add,left=true,weight=two){
            if(session.shiz&&session.bridge.stager==null){switchTo(Page.SETUP);session.report("Connect Shizuku or use Standard.")}else pick(ROTO)
        };ui.gap(actions,6);ui.button(actions,"1989 Mods",link=true,weight=two,left=true){external(Game.SITE)};ui.gap(actionArea,7)
    }
    private fun updateNotice(){
        if(lastReport==session.reportNumber)return;lastReport=session.reportNumber;val s=session.note;val token=++noticeEpoch;notice.animate().cancel()
        if(s.isBlank()){notice.visibility=View.GONE;return}
        notice.alpha=1f;notice.translationY=0f;notice.text=s.take(300);notice.maxLines=2;notice.ellipsize=android.text.TextUtils.TruncateAt.END;notice.contentDescription=s
        notice.setOnClickListener {ActionWindow(ui,"Import log",s).show()};notice.visibility=View.VISIBLE;Motion.enter(notice,ui.dp(7).toFloat())
        if(!session.busy)notice.postDelayed({if(token==noticeEpoch&&!isDestroyed){if(!Motion.allowed())notice.visibility=View.GONE else notice.animate().alpha(0f).setStartDelay(0).setDuration(160).withEndAction{if(token==noticeEpoch)notice.visibility=View.GONE}.start()}},6000)
    }
    private fun engineSheet(){
        if(session.busy){session.report("Wait for the import to finish.");return}
        ActionWindow(ui,"Import engine","Standard needs no service. Shizuku needs a running service and your permission.")
            .option("Use Standard",R.drawable.ic_folder_open){session.shiz=false;session.bridge.standard();session.report("Standard file picker ready.")}
            .option(if(session.shiz)"Reconnect Shizuku" else "Use Shizuku",R.drawable.ic_tune){session.shiz=true;session.bridge.connect();refresh()}.show()
    }
    private fun chooseGame(matches:List<String>){val sheet=ActionWindow(ui,"Choose your game","Confirm the package you installed.");matches.forEach{p->sheet.option(p,R.drawable.ic_sports_esports){confirm(p)}};sheet.show()}
    private fun external(url:String)=open(Intent(Intent.ACTION_VIEW,Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE))
    private fun open(intent:Intent){try{startActivity(intent)}catch(e:ActivityNotFoundException){session.report("No application can open this link.")}}
    private fun manage(id:String){
        if(session.busy)return
        val rows=session.rows;val i=rows.indexOfFirst{it.id==id};if(i<0)return;val r=rows[i]
        fun apply(op:String){session.library.edit(id,op);session.rows=session.library.items();refresh()}
        val sheet=ActionWindow(ui,r.manifest.getString("title"),"Position ${i+1} of ${rows.size}  ·  ${r.manifest.getString("creator")}")
        sheet.option(if(r.on)"Disable" else "Enable",R.drawable.ic_check){apply("toggle")}
        if(i>0)sheet.option("Move up",R.drawable.ic_keyboard_arrow_up){apply("up")}
        if(i<rows.lastIndex)sheet.option("Move down",R.drawable.ic_keyboard_arrow_down){apply("down")}
        sheet.option("Remove",R.drawable.ic_delete_outline){ActionWindow(ui,"Remove overlay?","This removes the copy in 1989. Your original .roto stays on your phone.").option("Remove from stack",R.drawable.ic_delete_outline){apply("remove")}.show()};sheet.show()
    }
    private fun confirm(pkg: String) {
        ActionWindow(ui,"Pair this installation?","$pkg\n1989 will remember the package and its signer on this phone.")
            .option("Pair",R.drawable.ic_check){runCatching{Game.bind(this,pkg)}.onSuccess{installation=readHost();switchTo(Page.LIBRARY);session.report("Installation paired.")}.onFailure{session.report("Could not verify this installation.")}}.show()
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
        s.done=0;s.total=uris.size;s.busy=true;s.report("Checking selected files…");s.worker.execute {
            var target: String?=null;val results=mutableListOf<String>()
            for((i,u) in uris.withIndex()){var tmp: File?=null
                try {
                    require(u.scheme=="content"){"Choose a document from Android Files."}
                    val name=ctx.contentResolver.query(u,arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use { if(it.moveToFirst())it.getString(0) else null }
                    require(name?.endsWith(if(code==APK)".apk" else ".roto",true)==true){"Unexpected file extension."}
                    val f=File.createTempFile("selection-",".tmp",ctx.cacheDir);tmp=f
                    requireNotNull(ctx.contentResolver.openFileDescriptor(u,"r")){"File could not be opened."}.use { src ->
                        if(remote!=null) ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_WRITE_ONLY or ParcelFileDescriptor.MODE_TRUNCATE).use { dst -> require(remote.stage(src,dst) in 1..PackageFormat.MAX_ARCHIVE) }
                        else ParcelFileDescriptor.AutoCloseInputStream(ParcelFileDescriptor.dup(src.fileDescriptor)).use { input -> f.outputStream().use{PackageFormat.transfer(input,it,if(code==APK)2L*1024*1024*1024 else PackageFormat.MAX_ARCHIVE)} }
                    };if(code==APK) target=Game.fromApk(ctx,f) else results+="Imported: ${s.library.install(f)}"
                }catch(e:Exception){results+="Not imported: ${e.localizedMessage ?: "invalid selection"}"}finally{tmp?.delete();if(i<uris.lastIndex)android.os.Handler(android.os.Looper.getMainLooper()).post{s.done=i+1;s.report("Checked ${i+1} of ${uris.size} files…")}}
            }
            val imported=s.library.items().toList()
            android.os.Handler(android.os.Looper.getMainLooper()).post{s.rows=imported;s.done=s.total;s.busy=false;s.proposed=target;s.report(results.joinToString("\n"))}
        }
    }
    override fun onWindowFocusChanged(hasFocus: Boolean){super.onWindowFocusChanged(hasFocus);if(hasFocus && ::session.isInitialized)offerPairing()}
    companion object { private const val APK=18;private const val ROTO=19 }
}
