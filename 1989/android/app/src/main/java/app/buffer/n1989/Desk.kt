package app.buffer.n1989

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.SharedPreferences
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
    private val titleEdition = BuildConfig.BUILD_TYPE == "titlebuilder"
    private val ui by lazy { DeskUi(this) }
    private lateinit var stage:FrameLayout
    private lateinit var scroll:ScrollView
    private lateinit var nav:SectionTabs
    private lateinit var actionArea:LinearLayout
    private lateinit var notice:TextView
    private lateinit var updateStatus:TextView
    private lateinit var updateBanner:Button
    private val preferencesChanged = SharedPreferences.OnSharedPreferenceChangeListener { _, _ -> if (::session.isInitialized && !isDestroyed) refresh() }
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
        var reportText:String?=null; var reportReady=false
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
        session.reportText=session.reportText ?: saved?.getString("diagnostic")
        gutter=max(12,(resources.configuration.screenWidthDp-660)/2)
        val shell=ui.col().apply{setBackgroundColor(ui.black)}
        window.statusBarColor=ui.black;window.navigationBarColor=ui.black
        if(Build.VERSION.SDK_INT>=30)window.setDecorFitsSystemWindows(false) else window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LAYOUT_STABLE or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
        shell.setOnApplyWindowInsetsListener{v,i->if(Build.VERSION.SDK_INT>=30){val b=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout());v.setPadding(b.left,b.top,b.right,b.bottom)}else v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom);i}
        val head = ui.row().apply { setBackgroundColor(ui.black); ui.pad(this, gutter + 4, 8) }; shell.addView(head)
        head.addView(ui.glyph(R.drawable.wordmark, ui.white), ui.dp(62), ui.dp(40)); ui.gap(head, 12)
        head.addView(ui.text("Mod Manager", 20, ui.white, ui.bold), ui.stretch())
        head.addView(ui.text("v${BuildConfig.VERSION_NAME}", 14, ui.white))
        head.contentDescription = "1989 Mod Manager by Buffer, version ${BuildConfig.VERSION_NAME}"
        nav = SectionTabs(ui, page, ::switchTo).apply { id = R.id.section_tabs }; shell.addView(nav)
        updateStatus = ui.text("", 13, ui.ink).apply {
            setBackgroundColor(ui.white); ui.pad(this, gutter + 4, 4); accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }; shell.addView(updateStatus)
        updateBanner = ui.button(shell, "Install verified update", primary = true) { Updates.install(this, session::report) }
        updateBanner.visibility = View.GONE
        stage = FrameLayout(this).apply { id = R.id.page_viewport; setBackgroundColor(ui.pageColor) }; shell.addView(stage, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
        val dock = ui.col().apply { setBackgroundColor(ui.white); elevation = ui.dp(4).toFloat() }; shell.addView(dock, MATCH_PARENT, WRAP_CONTENT)
        notice = ui.text("", 14, ui.white).apply {
            visibility = View.GONE; setBackgroundColor(ui.black); ui.pad(this, gutter + 4, 10); accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }; dock.addView(notice)
        actionArea = ui.col(); dock.addView(actionArea)
        setContentView(shell)
        session.onChange={if(!isDestroyed&&!isFinishing){refresh();if(hasWindowFocus())offerResult()}}
    }
    override fun onResume(){super.onResume();session.rows=session.library.items();installation=readHost();if(stage.childCount==0)buildPage(initial=true) else refresh();offerResult();if (!titleEdition) Updates.checkOnOpen(this)}
    override fun onStart(){super.onStart(); for (name in listOf(Updates.STORE, LaunchReceipt.STORE)) getSharedPreferences(name,0).registerOnSharedPreferenceChangeListener(preferencesChanged)}
    override fun onStop(){for(name in listOf(Updates.STORE, LaunchReceipt.STORE)) getSharedPreferences(name,0).unregisterOnSharedPreferenceChangeListener(preferencesChanged);super.onStop()}
    override fun onSaveInstanceState(out:Bundle){if(::scroll.isInitialized)positions[page.ordinal]=scroll.scrollY;out.putString("diagnostic",session.reportText);out.putInt("tab",page.ordinal);out.putIntArray("scroll",positions);super.onSaveInstanceState(out)}
    override fun onDestroy(){session.onChange=null;if(!isChangingConfigurations)session.close();super.onDestroy()}
    private fun readHost(): HostState {
        val p = Game.selected(this)
        val name = p?.let { pkg -> runCatching {
            packageManager.getApplicationLabel(packageManager.getApplicationInfo(pkg,0)).toString().trim().take(96)
        }.getOrNull()?.takeIf { it.isNotEmpty() } } ?: p ?: "Granny: Legacy"
        return HostState(p, Game.candidates(this), p != null && Game.supports(this,p), name)
    }
    private fun key(h:HostState) = listOf(h, session.rows.any { it.on }, session.shiz, session.bridge.stager != null, session.busy,
        Updates.automatic(this), Updates.message(this), Updates.pending(this)?.code, LaunchReceipt.describe(this,h.pkg,session.rows)).joinToString("/")
    private fun switchTo(next:Page){
        if(next==page){if(Motion.allowed())scroll.smoothScrollTo(0,0)else scroll.scrollTo(0,0);return};positions[page.ordinal]=scroll.scrollY
        val direction=if(next.ordinal>page.ordinal)1 else -1;page=next;nav.select(page,true);buildPage(direction=direction)
    }
    private fun buildPage(initial:Boolean=false,direction:Int=0,h:HostState=installation){
        val old=stage.getChildAt(0);Motion.pageOut(stage,old)
        scroll=ScrollView(this).apply{isFillViewport=true;isVerticalScrollBarEnabled=false}
        val body = ui.col(); ui.pad(body, gutter, 14, 16); scroll.addView(body); stage.removeAllViews(); stage.addView(scroll)
        stack = null; detailKey = key(h)
        val segments=when(page){
            Page.LIBRARY->{val p=StackPage(ui,body,{switchTo(Page.SETUP)},{external(Game.PAGE)},::launchGame,::manage);stack=p;p.bind(h,session.rows,session.busy,false);p.entranceTargets}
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
        if (titleEdition) ui.entry(game.content, "Build signed game copy", "Bake the winning subtitle into a separately installed Mobile 1.3.3 copy.", R.drawable.ic_file_download) {
            if (!session.busy) startActivity(Intent().setClassName(this, "app.buffer.n1989.TitleBuild"))
        }
        val record = ui.col(); ui.pad(record, 16, 12); game.content.addView(record)
        record.addView(ui.text(h.displayName, 17, ui.ink, ui.bold)); ui.gap(record, 5)
        when {
            h.pkg != null -> {
                ui.body(record, h.pkg)
                ui.body(record, if (h.supports) "This game declares ROTO API 1 and chooses which overlays to read." else "This game does not declare ROTO support. You can open it, but enabled files stay in 1989.")
                ui.gap(record, 8)
                ui.button(record, h.launchLabel(session.rows.any { it.on }), primary = true, enabled = !session.busy, iconRes = R.drawable.ic_sports_esports, left = true, onClick = ::launchGame)
                ui.gap(record, 8); ui.body(record, LaunchReceipt.describe(this, h.pkg, session.rows))
            }
            h.matches.isNotEmpty() -> {
                ui.body(record, "Confirm the installation you want to use."); ui.gap(record, 8)
                ui.button(record, "Confirm game", primary = true, iconRes = R.drawable.ic_check, left = true) { chooseGame(h.matches) }
            }
            else -> {
                ui.body(record, "No matching installation found. Get the game from the developer:"); ui.gap(record, 8)
                ui.button(record, "Granny: Legacy", primary = true, link = true, iconRes = R.drawable.ic_file_download, left = true) { external(Game.PAGE) }
            }
        }
        ui.rule(game.content)
        ui.entry(game.content, if (h.pkg == null) "Identify from APK" else "Change game APK", "Identify an installed game by package and signer. Its APK stays unchanged.", R.drawable.ic_folder_open) { pick(APK) }
        if (h.pkg != null && h.matches.any { it != h.pkg }) ui.entry(game.content, "Choose installed game", "Select another detected installation.", R.drawable.ic_sports_esports) { chooseGame(h.matches) }
        ui.gap(body, 12); val diagnostics = ui.section(body, "Compatibility report")
        ui.entry(diagnostics.content, "Inspect an APK", "Check the manifest, signer and engine layout without installing or changing your selection.", R.drawable.ic_folder_open) { pick(INSPECT) }
        if (h.pkg != null) ui.entry(diagnostics.content, "Inspect paired installation", "Include installed splits and the last launch result. Save as a text file.", R.drawable.ic_code) { inspectInstalled(h.pkg) }
        ui.gap(body, 12); val updates = ui.section(body, "Manager updates")
        if (titleEdition) updates.outer.visibility = View.GONE
        ui.entry(updates.content, "Automatic updates: ${if (Updates.automatic(this)) "on" else "off"}", "Check on entry and download newer stable managers on your current network. Android asks before installing.", R.drawable.ic_tune) { Updates.toggle(this) }
        ui.entry(updates.content, "Check for update", Updates.message(this), R.drawable.ic_file_download) {
            Updates.enqueue(this, true); session.report("Checking manager releases…")
        }
        ui.gap(body, 12); val mode = ui.section(body, "Import settings")
        ui.entry(mode.content, if (session.shiz) "Shizuku" else "Standard",
            if (session.shiz && session.bridge.stager == null) "Disconnected. Choose a file engine." else "Change the file engine.", R.drawable.ic_tune) { engineSheet() }
        val note = ui.col(); ui.pad(note, 10, 9); mode.content.addView(note)
        ui.body(note, "Both engines open Android Files. Your original documents and the game’s private storage are left alone.")
        return listOf(game.outer, diagnostics.outer, updates.outer, mode.outer)
    }
    private fun buildLinks(body: LinearLayout): List<View> {
        val directory = ui.section(body, "Project links")
        ui.entry(directory.content, "1989 Mods", "Browse Granny: Legacy overlays at 1989.ro.to.", R.drawable.ic_public, true) { external(Game.SITE) }
        ui.entry(directory.content, "1989 ROTO on GitHub", "Website, mod compiler and author instructions.", R.drawable.ic_folder_open, true) { external(Game.ROTO_REPO) }
        ui.entry(directory.content, "1989 on GitHub", "Android releases and source code.", R.drawable.ic_code, true) { external(Game.APP_REPO) }
        return listOf(directory.outer)
    }
    private fun updateDock(h:HostState){
        updateStatus.text = if (titleEdition) "Title Builder edition · Setup → Build signed game copy" else Updates.message(this)
        val pending = Updates.pending(this)
        updateBanner.visibility = if (pending != null) View.VISIBLE else View.GONE
        if (pending != null) updateBanner.text = "Install verified update · v${pending.version}"
        val k="${page==Page.LIBRARY}/${h.pkg!=null}/${session.busy}/${session.done}/${session.total}"
        if(k==importKey)return;importKey=k;actionArea.removeAllViews();actionArea.visibility=if(page==Page.LIBRARY)View.VISIBLE else View.GONE;if(page!=Page.LIBRARY)return
        ui.pad(actionArea,gutter,8)
        if(session.busy){val p=ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);p.max=max(session.total,1);p.progress=session.done;p.isIndeterminate=session.total<=1;p.progressTintList=ColorStateList.valueOf(ui.ink);p.contentDescription="Import progress";actionArea.addView(p,MATCH_PARENT,ui.dp(3));ui.gap(actionArea,4)}
        val actions=ui.row();actionArea.addView(actions)
        // Stack actions vertically at large text settings; the scroll area takes the remaining height.
        val two=resources.configuration.screenWidthDp>=345 && resources.configuration.fontScale<=1.3f
        if(!two)actions.orientation=LinearLayout.VERTICAL
        ui.button(actions,if(session.busy)"Checking files…" else "import .roto(s)",primary=true,enabled=!session.busy&&(titleEdition||h.pkg!=null),iconRes=R.drawable.ic_add,left=true,weight=two){
            if(session.shiz&&session.bridge.stager==null){switchTo(Page.SETUP);session.report("Connect Shizuku or use Standard.")}else pick(ROTO)
        };ui.gap(actions,6);ui.button(actions,"1989 Mods",link=true,weight=two,left=true){external(Game.SITE)}
    }
    private fun updateNotice(){
        if(lastReport==session.reportNumber)return;lastReport=session.reportNumber;val s=session.note;val token=++noticeEpoch;notice.animate().cancel()
        if(s.isBlank()){notice.visibility=View.GONE;return}
        notice.alpha=1f;notice.translationY=0f;notice.text=s.take(300);notice.maxLines=2;notice.ellipsize=android.text.TextUtils.TruncateAt.END;notice.contentDescription=s
        notice.setOnClickListener {ActionWindow(ui,"Activity",s).show()};notice.visibility=View.VISIBLE;Motion.enter(notice,ui.dp(7).toFloat())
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
    private fun launchGame() {
        if (session.busy) return
        val pkg = Game.selected(this) ?: return session.report("Select an installed game in Setup first.")
        val intent = packageManager.getLaunchIntentForPackage(pkg) ?: return session.report("The selected package has no launch activity.")
        val id = runCatching { LaunchReceipt.begin(this, pkg, session.rows) }.getOrElse { return session.report("The selected installation changed. Pair it again.") }
        if (Game.supports(this,pkg)) intent.putExtra(LaunchReceipt.EXTRA, id)
        intent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        try { startActivity(intent) } catch (_: Exception) { LaunchReceipt.failed(this,id); session.report("Android could not launch the selected game.") }
    }
    private fun inspectInstalled(pkg: String) {
        val s = session; if (s.busy) return s.report("Wait for the current file check.")
        val ctx = applicationContext; s.busy=true; s.report("Inspecting installation…")
        s.worker.execute {
            val report = runCatching { CompatibilityReport.installed(ctx,pkg) }
            android.os.Handler(android.os.Looper.getMainLooper()).post {
                s.busy=false; report.onSuccess { s.reportText=it; s.reportReady=true; s.report("Compatibility check complete.") }
                    .onFailure { s.report("Could not inspect this installation. Try selecting its APK.") }
            }
        }
    }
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
        ActionWindow(ui,"Pair this installation?","$pkg\n1989 will remember the installed package and its signer. Pairing does not change or re-sign its APK.")
            .option("Pair",R.drawable.ic_check){runCatching{Game.bind(this,pkg)}.onSuccess{installation=readHost();switchTo(Page.LIBRARY);session.report("Installation paired.")}.onFailure{session.report("Could not verify this installation.")}}.show()
    }
    private fun offerResult() {
        session.proposed?.let { session.proposed=null; confirm(it); return }
        if (session.reportReady) {
            session.reportReady=false
            ActionWindow(ui,"Compatibility report",session.reportText.orEmpty()).option("Save .txt",R.drawable.ic_file_download){
                val intent=Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/plain").putExtra(Intent.EXTRA_TITLE,"1989-compatibility.txt")
                try { startActivityForResult(intent, EXPORT) } catch (_: ActivityNotFoundException) { session.report("No Android document picker available.") }
            }.show()
        }
    }
    private fun pick(code: Int) {
        if(session.busy) return session.report("Wait for the current file check.")
        val i=Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE,code==ROTO)
        // .roto has no registered MIME type. Filter by actual filename and validate the archive after selection.
        try{startActivityForResult(i,code)}catch(e:ActivityNotFoundException){session.report("No Android document picker is available.")}
    }
    @Deprecated("Document picker result")
    override fun onActivityResult(code: Int,result: Int,data: Intent?) {
        super.onActivityResult(code,result,data);if(result!=RESULT_OK||data==null)return
        if(code==EXPORT) {
            val uri=data.data?.takeIf { it.scheme=="content" } ?: return; val text=session.reportText ?: return
            val resolver=applicationContext.contentResolver; val s=session
            s.worker.execute { val ok=runCatching { requireNotNull(resolver.openOutputStream(uri,"wt")).bufferedWriter(Charsets.UTF_8).use { it.write(text) } }.isSuccess
                android.os.Handler(android.os.Looper.getMainLooper()).post { s.report(if(ok) "Saved compatibility report." else "Could not save the report.") } };return
        }
        if(code !in setOf(APK,INSPECT,ROTO))return
        if((data.clipData?.itemCount ?: 1)>16){session.report("Choose at most 16 files at a time.");return}
        val uris=(data.clipData?.let { clip -> (0 until clip.itemCount).mapNotNull{clip.getItemAt(it).uri} } ?: listOfNotNull(data.data)).distinct()
        if(uris.isEmpty()||(code!=ROTO && uris.size!=1)){session.report("No valid selection.");return}
        val s=session;val ctx=applicationContext;val remote=if(s.shiz&&code==ROTO)s.bridge.stager else null
        if(s.shiz&&code==ROTO&&remote==null){session.report("Shizuku disconnected. Switch to Standard or reconnect.");return}
        s.done=0;s.total=uris.size;s.busy=true;s.report("Checking selected files…");s.worker.execute {
            var target: String?=null;var diagnostic: String?=null;var added=0;val results=mutableListOf<String>()
            for((i,u) in uris.withIndex()){var tmp: File?=null
                try {
                    require(u.scheme=="content"){"Choose a document from Android Files."}
                    val name=ctx.contentResolver.query(u,arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use { if(it.moveToFirst())it.getString(0) else null }
                    require(name?.endsWith(if(code!=ROTO)".apk" else ".roto",true)==true){"Unexpected file extension."}
                    val f=File.createTempFile("selection-",if(code==ROTO)".roto" else ".apk",ctx.cacheDir);tmp=f
                    requireNotNull(ctx.contentResolver.openFileDescriptor(u,"r")){"File could not be opened."}.use { src ->
                        if(remote!=null) ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_WRITE_ONLY or ParcelFileDescriptor.MODE_TRUNCATE).use { dst -> require(remote.stage(src,dst) in 1..PackageFormat.MAX_ARCHIVE) }
                        else ParcelFileDescriptor.AutoCloseInputStream(ParcelFileDescriptor.dup(src.fileDescriptor)).use { input -> f.outputStream().use{PackageFormat.transfer(input,it,if(code!=ROTO)2L*1024*1024*1024 else PackageFormat.MAX_ARCHIVE)} }
                    };when(code){
                        APK -> target=Game.fromApk(ctx,f)
                        INSPECT -> {diagnostic=CompatibilityReport.archive(ctx,f); results+="Compatibility check complete."}
                        else -> { results+="Imported: ${s.library.install(f)}"; added++ }
                    }
                }catch(e:Exception){results+="Not imported: ${e.localizedMessage ?: "invalid selection"}"}finally{tmp?.delete();if(i<uris.lastIndex)android.os.Handler(android.os.Looper.getMainLooper()).post{s.done=i+1;s.report("Checked ${i+1} of ${uris.size} files…")}}
            }
            // A successful copy is not a game-side effect. Put the verdict first so it
            // stays visible in the two-line notice; tapping it still lists each result.
            if (added > 0) {
                val pkg = Game.selected(ctx)
                results.add(0, when {
                    pkg == null -> "Saved in Library. Pair a game to use these files."
                    !Game.supports(ctx, pkg) -> "Library only. No ROTO support; game unchanged."
                    else -> "Saved in Library. Launch to let the game read enabled files."
                })
            }
            val imported=s.library.items().toList()
            android.os.Handler(android.os.Looper.getMainLooper()).post{s.rows=imported;s.done=s.total;s.busy=false;s.proposed=target;if(diagnostic!=null){s.reportText=diagnostic;s.reportReady=true};s.report(results.joinToString("\n"))}
        }
    }
    override fun onWindowFocusChanged(hasFocus: Boolean){super.onWindowFocusChanged(hasFocus);if(hasFocus && ::session.isInitialized)offerResult()}
    companion object { private const val APK=18;private const val ROTO=19;private const val INSPECT=20;private const val EXPORT=21 }
}
