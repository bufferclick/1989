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
    private val ui by lazy { EditionUi(this) }
    private lateinit var stage:FrameLayout
    private lateinit var scroll:ScrollView
    private lateinit var nav:EditionNav
    private lateinit var actionArea:LinearLayout
    private lateinit var notice:TextView
    private lateinit var session:Session
    private var stack:StackPage?=null
    private var page=Page.LIBRARY
    private var gutter=20
    private val positions=IntArray(Page.values().size)
    private var installation=HostState(null,emptyList())
    private var detailKey=""
    private var importKey=""
    private var noticeEpoch=0
    private var statusText=""

    // Retained state owns no Activity or page views. UI work is only dispatched to the current Activity.
    private class Session(c:Context) {
        val library=Library(c);val worker=Executors.newSingleThreadExecutor()
        var onChange:(()->Unit)?=null;var busy=false;var shiz=false;var note="";var proposed:String?=null
        var done=0;var total=0
        var rows=library.items().toList()
        val bridge=Bridge(c){msg->android.os.Handler(android.os.Looper.getMainLooper()).post{report(msg)}}
        fun report(msg:String){note=msg;onChange?.invoke()}
        fun close(){onChange=null;bridge.close();worker.shutdown()}
    }
    @Deprecated("Retain in-flight file descriptors during configuration changes")
    override fun onRetainNonConfigurationInstance():Any=session

    @Suppress("DEPRECATION")
    override fun onCreate(saved:Bundle?){
        super.onCreate(saved);session=(lastNonConfigurationInstance as? Session)?:Session(applicationContext)
        page=Page.values().getOrElse(saved?.getInt("tab",0)?:0){Page.LIBRARY}
        saved?.getIntArray("scroll")?.let{it.copyInto(positions,endIndex=minOf(it.size,positions.size))}
        gutter=max(20,(resources.configuration.screenWidthDp-600)/2)
        val shell=ui.col().apply{setBackgroundColor(EditionUi.ink)}
        window.statusBarColor=EditionUi.ink;window.navigationBarColor=EditionUi.ink
        if(Build.VERSION.SDK_INT>=30)window.setDecorFitsSystemWindows(false) else window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LAYOUT_STABLE or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
        shell.setOnApplyWindowInsetsListener{v,i->if(Build.VERSION.SDK_INT>=30){val b=i.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout());v.setPadding(b.left,b.top,b.right,b.bottom)}else v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom);i}
        val head=ui.row();ui.pad(head,gutter,7);shell.addView(head)
        head.addView(ui.glyph(R.drawable.wordmark),ui.dp(57),ui.dp(37));ui.gap(head,10)
        head.addView(View(this).apply{setBackgroundColor(EditionUi.line)},ui.dp(1),ui.dp(18));ui.gap(head,10)
        head.addView(ui.micro("BUFFER",EditionUi.paper));ui.spring(head);ui.pill(head,"V${BuildConfig.VERSION_NAME}");ui.rule(shell)
        head.contentDescription="1989 by Buffer, version ${BuildConfig.VERSION_NAME}"
        stage=FrameLayout(this).apply{id=R.id.page_viewport};shell.addView(stage,LinearLayout.LayoutParams(MATCH_PARENT,0,1f))
        val dock=ui.col();shell.addView(dock,MATCH_PARENT,WRAP_CONTENT);ui.rule(dock)
        val inside=ui.col();ui.pad(inside,gutter,8,6);dock.addView(inside)
        notice=ui.text("",13,EditionUi.paper).apply{visibility=View.GONE;background=ui.shape(EditionUi.panel,EditionUi.line,7);ui.pad(this,10,7);accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE};inside.addView(notice)
        actionArea=ui.col();inside.addView(actionArea);nav=EditionNav(ui,page,::switchTo).apply{id=R.id.bottom_tabs};inside.addView(nav)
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
        val body=ui.col();ui.pad(body,gutter,17,21);scroll.addView(body);stage.removeAllViews();stage.addView(scroll)
        val lead=ui.row();body.addView(lead);ui.tag(lead,when(page){Page.LIBRARY->"COLLECTION";Page.SETUP->"DEVICE";Page.LINKS->"DIRECTORY"});ui.spring(lead);ui.tag(lead,"${ui.fmt(page.ordinal+1)}  /  03");ui.gap(body,4)
        val heading=ui.title(body,when(page){Page.LIBRARY->"Library";Page.SETUP->"Game setup";Page.LINKS->"Project links"},54)
        ui.gap(body,14);stack=null;detailKey=key(h)
        val segments=when(page){
            Page.LIBRARY->{val p=StackPage(ui,body,{switchTo(Page.SETUP)},{external(Game.PAGE)},::manage);stack=p;p.bind(h,session.rows,session.busy,false);p.entranceTargets}
            Page.SETUP->buildSetup(body,h)
            Page.LINKS->buildLinks(body)
        }
        updateDock(h);updateNotice();val thisScroll=scroll;val y=positions[page.ordinal];thisScroll.post{thisScroll.scrollTo(0,y)}
        if(direction!=0)Motion.enter(scroll,ui.dp(22).toFloat()*direction,horizontal=true)
        if(initial||direction!=0){Motion.enter(heading,ui.dp(13).toFloat());segments.forEachIndexed{i,v->Motion.enter(v,ui.dp(17).toFloat(),(i.coerceAtMost(3)*36+35).toLong())};if(initial)Motion.enter(nav,ui.dp(12).toFloat(),85)}
    }
    private fun refresh(){
        if(stage.childCount==0)return
        val h=installation;if(page==Page.SETUP&&detailKey!=key(h)){positions[page.ordinal]=scroll.scrollY;buildPage(h=h);return}
        stack?.bind(h,session.rows,session.busy,true);updateDock(h);updateNotice()
    }
    private fun buildSetup(body:LinearLayout,h:HostState):List<View>{
        val record=ui.col();record.background=ui.shape(EditionUi.paper,r=15);ui.pad(record,18,16);body.addView(record)
        val line=ui.row();record.addView(line);ui.tag(line,"GAME RECORD",EditionUi.graphite);ui.spring(line);ui.pill(line,if(h.pkg!=null)"PAIRED" else if(h.matches.isEmpty())"NOT PAIRED" else "FOUND",true)
        ui.gap(record,12);ui.title(record,"Granny: Legacy",36,EditionUi.ink)
        if(h.pkg==null&&h.matches.isEmpty()){
            ui.gap(record,5);ui.body(record,"granny legacy isn't installed, please install it at:",14,EditionUi.graphite);ui.gap(record,10)
            ui.button(record,"Granny: Legacy",link=true,left=true){external(Game.PAGE)}
        }else if(h.pkg==null){
            ui.body(record,"Confirm the installed package to pair your copy.",14,EditionUi.graphite);ui.gap(record,10)
            ui.button(record,"Confirm game",left=true,iconRes=R.drawable.ic_check){chooseGame(h.matches)}
        }else{
            ui.body(record,h.pkg,14,EditionUi.graphite);ui.gap(record,4);ui.body(record,if(h.supports)"This installation declares ROTO API 1." else "Local stack only. This game hasn't declared ROTO support.",14,EditionUi.graphite);ui.gap(record,11)
            ui.button(record,"Open game",left=true,iconRes=R.drawable.ic_arrow_forward){val i=packageManager.getLaunchIntentForPackage(h.pkg);if(i!=null)open(i)else session.report("No launch activity found.")}
        }
        if(h.pkg==null){ui.gap(body,5);ui.entry(body,"Identify from APK","Match the original APK to an installed copy",R.drawable.ic_folder_open){if(!session.busy)pick(APK)}}
        ui.gap(body,19);val modes=ui.col();body.addView(modes);ui.tag(modes,"IMPORT ENGINE");ui.gap(modes,7);ui.rule(modes)
        ui.entry(modes,if(session.shiz)"Shizuku" else "Standard",if(session.shiz&&session.bridge.stager==null)"Disconnected · choose an engine" else "Tap to change the import engine",R.drawable.ic_tune){engineSheet()}
        ui.gap(modes,9);ui.body(modes,"Both engines use Android Files. Packages are stored in 1989, not the game’s private storage.",14)
        return listOf(record,modes)
    }
    private fun buildLinks(body:LinearLayout):List<View>{
        val featured=ui.col();featured.background=ui.shape(EditionUi.paper,r=15);ui.pad(featured,18,16);body.addView(featured)
        ui.tag(featured,"MOD CATALOGUE",EditionUi.graphite);ui.gap(featured,8);ui.title(featured,"1989 Mods",39,EditionUi.ink);ui.body(featured,"Browse creator overlays for Granny: Legacy.",14,EditionUi.graphite);ui.gap(featured,12)
        ui.button(featured,"1989 Mods",link=true,left=true,iconRes=R.drawable.ic_public){external(Game.SITE)}
        ui.gap(body,20);val list=ui.col();body.addView(list);ui.tag(list,"SOURCE REPOSITORIES");ui.gap(list,7);ui.rule(list)
        val one=ui.entry(list,"1989 ROTO on GitHub","bufferclick / 1989roto",R.drawable.ic_layers,true){external(Game.ROTO_REPO)}
        val two=ui.entry(list,"1989 on GitHub","bufferclick / 1989",R.drawable.ic_code,true){external(Game.APP_REPO)}
        return listOf(featured,one,two)
    }
    private fun updateDock(h:HostState){
        val k="${page==Page.LIBRARY}/${h.pkg!=null}/${session.busy}/${session.done}/${session.total}"
        if(k==importKey)return;importKey=k;actionArea.removeAllViews();if(page!=Page.LIBRARY)return
        if(session.busy){val p=ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);p.max=max(session.total,1);p.progress=session.done;p.isIndeterminate=session.total<=1;p.progressTintList=ColorStateList.valueOf(EditionUi.white);p.contentDescription="Import progress";actionArea.addView(p,MATCH_PARENT,ui.dp(3));ui.gap(actionArea,4)}
        val hint=ui.text("don't have any mods? Visit:",12,EditionUi.ash);hint.gravity=Gravity.END;actionArea.addView(hint);ui.gap(actionArea,4)
        val actions=ui.row();actionArea.addView(actions)
        // Stack actions vertically at large text settings; the scroll area takes the remaining height.
        val two=resources.configuration.screenWidthDp>=345 && resources.configuration.fontScale<=1.3f
        if(!two)actions.orientation=LinearLayout.VERTICAL
        ui.button(actions,if(session.busy)"Checking files…" else "import .roto(s)",primary=true,enabled=!session.busy&&h.pkg!=null,iconRes=R.drawable.ic_add,left=true,weight=two){
            if(session.shiz&&session.bridge.stager==null){switchTo(Page.SETUP);session.report("Connect Shizuku or use Standard.")}else pick(ROTO)
        };ui.gap(actions,6);ui.button(actions,"1989 Mods",link=true,weight=two,left=true){external(Game.SITE)};ui.gap(actionArea,7)
    }
    private fun updateNotice(){
        val s=session.note;if(s==statusText)return;statusText=s;val token=++noticeEpoch;notice.animate().cancel()
        if(s.isBlank()){notice.visibility=View.GONE;return}
        notice.alpha=1f;notice.translationY=0f;notice.text=s.take(300);notice.maxLines=2;notice.ellipsize=android.text.TextUtils.TruncateAt.END;notice.contentDescription=s
        notice.setOnClickListener {ActionSheet(ui,"Import log",s,"ACTIVITY").show()};notice.visibility=View.VISIBLE;Motion.enter(notice,ui.dp(7).toFloat())
        if(!session.busy)notice.postDelayed({if(token==noticeEpoch&&!isDestroyed){if(!Motion.allowed())notice.visibility=View.GONE else notice.animate().alpha(0f).setStartDelay(0).setDuration(160).withEndAction{if(token==noticeEpoch)notice.visibility=View.GONE}.start()}},6000)
    }
    private fun engineSheet(){
        if(session.busy){session.report("Wait for the import to finish.");return}
        ActionSheet(ui,"Import engine","Standard needs no service. Shizuku needs a running service and your permission.","SETUP")
            .option("Use Standard",R.drawable.ic_folder_open){session.shiz=false;session.bridge.standard();session.report("Standard file picker ready.")}
            .option(if(session.shiz)"Reconnect Shizuku" else "Use Shizuku",R.drawable.ic_tune){session.shiz=true;session.bridge.connect();refresh()}.show()
    }
    private fun chooseGame(matches:List<String>){val sheet=ActionSheet(ui,"Choose your game","Confirm the package you installed.","PAIR INSTALLATION");matches.forEach{p->sheet.option(p,R.drawable.ic_sports_esports){confirm(p)}};sheet.show()}
    private fun external(url:String)=open(Intent(Intent.ACTION_VIEW,Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE))
    private fun open(intent:Intent){try{startActivity(intent)}catch(e:ActivityNotFoundException){session.report("No application can open this link.")}}
    private fun manage(id:String){
        if(session.busy)return
        val rows=session.rows;val i=rows.indexOfFirst{it.id==id};if(i<0)return;val r=rows[i]
        fun apply(op:String){session.library.edit(id,op);session.rows=session.library.items();refresh()}
        val sheet=ActionSheet(ui,r.manifest.getString("title"),"Position ${i+1} of ${rows.size}  ·  ${r.manifest.getString("creator")}")
        sheet.option(if(r.on)"Disable" else "Enable",R.drawable.ic_check){apply("toggle")}
        if(i>0)sheet.option("Move up",R.drawable.ic_keyboard_arrow_up){apply("up")}
        if(i<rows.lastIndex)sheet.option("Move down",R.drawable.ic_keyboard_arrow_down){apply("down")}
        sheet.option("Remove",R.drawable.ic_delete_outline){ActionSheet(ui,"Remove overlay?","This removes the copy in 1989. Your original .roto stays on your phone.","CONFIRM REMOVAL").option("Remove from stack",R.drawable.ic_delete_outline){apply("remove")}.show()};sheet.show()
    }
    private fun confirm(pkg: String) {
        ActionSheet(ui,"Pair this installation?","$pkg\n1989 will remember the package and its signer on this phone.","PAIR INSTALLATION")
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
