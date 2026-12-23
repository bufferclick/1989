package app.buffer.n1989.studio

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.widget.LinearLayout
import android.widget.ScrollView
import app.buffer.n1989.*
import app.buffer.n1989.title.*
import java.io.File
import java.io.InputStream
import java.util.concurrent.Executors

/** One front door. A row may be loaded without winning any slot in the APK that will be signed. */
class ModStudio:Activity(){
    private val ui by lazy{DeskUi(this)};private val prefs by lazy{getSharedPreferences("studio",0)}
    private val lib by lazy{Library(applicationContext)};private val session get()=live;private val renderer:()->Unit={draw()}
    private class Session {val worker=Executors.newSingleThreadExecutor();var busy=false;var note="";var render:(()->Unit)?=null
        fun say(s:String){note=s;render?.invoke()}}
    override fun onCreate(saved:Bundle?){super.onCreate(saved);session.render=renderer;draw()}
    override fun onDestroy(){if(session.render===renderer)session.render=null;super.onDestroy()}
    private fun installed():File?=runCatching{File(packageManager.getApplicationInfo(STOCK,0).sourceDir).takeIf{it.isFile&&it.canRead()}}.getOrNull()
    private val uriString get()=prefs.getString("uri",null)
    private fun stamp(s:Stack)=hash(buildString{
        append(uriString?:"installed");for((path,id) in s.winners){val m=s.rows.single{it.id==id}.manifest.getJSONArray("files")
            val row=(0 until m.length()).map{m.getJSONObject(it)}.single{it.getString("path")==path};append("\n$path,$id,").append(row.getString("sha256"))}
    }.toByteArray())
    private fun draw(){
        if(isDestroyed||isFinishing)return
        val y=findViewById<ScrollView>(android.R.id.list)?.scrollY?:0;val s=Packs.stack(lib);val active=!session.busy
        val shell=ui.col().apply{setBackgroundColor(ui.pageColor)}
        if(android.os.Build.VERSION.SDK_INT>=35)shell.setOnApplyWindowInsetsListener{v,ins->val b=ins.getInsets(android.view.WindowInsets.Type.systemBars() or android.view.WindowInsets.Type.displayCutout());v.setPadding(b.left,b.top,b.right,b.bottom);ins}
        val top=ui.row().apply{setBackgroundColor(ui.black);ui.pad(this,16,11)};shell.addView(top);top.addView(ui.glyph(R.drawable.wordmark,ui.white),ui.dp(68),ui.dp(34));ui.gap(top,12);top.addView(ui.text("Mod Studio",21,ui.white,ui.bold),ui.stretch());val help=ui.text("Help",15,ui.white,ui.bold);ui.pad(help,8,8);help.isFocusable=true;help.setOnClickListener{AlertDialog.Builder(this).setTitle("Your signed game copy").setMessage("Keep the original game and V1 Title Builder. Studio makes its own copy with separate saves.\n\nLoaded is your library. The signing button counts only mods whose settings win. Tap a mod to disable it or change priority.\n\nSign again after changes. Save the APK, then open it in Files to install. Keep Studio and its data: this installation holds the key for future game updates.").setPositiveButton("Got it",null).show()};top.addView(help)
        val view=ScrollView(this).apply{id=android.R.id.list;isFillViewport=true};shell.addView(view,LinearLayout.LayoutParams(MATCH_PARENT,0,1f));val main=ui.col();ui.pad(main,12,12,16);view.addView(main)
        val game=ui.section(main,"1   Original game");val source=ui.col();ui.pad(source,14,10);game.content.addView(source)
        val from=when{uriString!=null->"Selected APK document";installed()!=null->"Installed Granny found";else->"Choose the original Mobile 1.3.3 APK"};ui.body(source,from,16,ui.ink)
        ui.body(source,"Mobile 1.3.3 only. Your original and its saves stay separate.",13);ui.gap(source,5);ui.button(source,"Choose original APK",enabled=active,compact=true){pick(SOURCE)}
        if(uriString!=null && installed()!=null)ui.button(source,"Use installed game",enabled=active,compact=true){remember(null);session.say("Using the installed game.")}
        ui.gap(main,9);val list=ui.section(main,"2   Mods");val count=s.rows.size;list.aside.text=if(count==1)"1 mod loaded" else "$count mods loaded"
        val box=ui.col();ui.pad(box,14,10);list.content.addView(box)
        if(count==0)ui.body(box,"Start with a .roto file or try an included mod.") else ui.body(box,"${s.countText} will be signed. First enabled mod wins each setting.",14,ui.ink)
        ui.gap(box,7);ui.button(box,"Add .roto files",enabled=active,primary=true,iconRes=R.drawable.ic_add){pick(MODS)};ui.gap(box,4);ui.button(box,"Try an included mod",enabled=active){examples()}
        for(r in s.rows){val win=s.winners.filterValues{it==r.id}.keys;val status=when{!r.on->"Off";win.isEmpty()->"Overridden · higher mod wins";else->win.joinToString(" · "){slots.getValue(it)}}
            val label=r.manifest.getString("title");val detail=if(s.rows.count{it.manifest.getString("title")==label}>1) "${r.id} · $status" else status
            ui.entry(list.content,label,detail,R.drawable.ic_tune){if(active)manage(r,s)} }
        val dock=ui.col().apply{setBackgroundColor(ui.white);elevation=ui.dp(4).toFloat()};ui.pad(dock,16,10);shell.addView(dock,MATCH_PARENT,WRAP_CONTENT)
        val last=prefs.getString("last",null);val matches=prefs.getString("builtFor",null)==stamp(s)&&BuildCopy.output(this).isFile
        ui.body(dock,"3   SIGN & EXPORT",12,ui.muted)
        ui.body(dock,if(matches && last!=null)last else (s.title?.let{"Title: $it  ·  "}?:"")+if(s.wake)"Wake-up: 10×" else "Wake-up: original speed",14,ui.ink)
        if(session.note.isNotBlank()){ui.gap(dock,3);ui.body(dock,session.note,13,ui.muted).apply{maxLines=3;accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE;setOnClickListener{AlertDialog.Builder(this@ModStudio).setMessage(session.note).setPositiveButton("Close",null).show()}}}
        ui.gap(dock,6);ui.button(dock,if(active)"Sign Granny with ${s.countText}" else "Working…",enabled=active&&(uriString!=null||installed()!=null),primary=!matches){sign(s)}
        if(matches && active){ui.gap(dock,4);ui.button(dock,"Save signed APK",primary=true){savePicker()}}
        setContentView(shell);view.post{view.scrollTo(0,y)}
    }
    private fun manage(row:Library.Item,s:Stack){
        val opts=mutableListOf(if(row.on)"Disable" else "Enable");if(s.rows.first().id!=row.id)opts.add("Move to first");opts.add("Remove from library")
        AlertDialog.Builder(this).setTitle(row.manifest.getString("title")).setItems(opts.toTypedArray()){_,i->when(opts[i]){
            "Remove from library"->AlertDialog.Builder(this).setMessage("Remove this imported copy? Your .roto document stays in Files.").setPositiveButton("Remove"){_,_->lib.edit(row.id,"remove");session.say("Removed from this library.")}.setNegativeButton("Cancel",null).show()
            "Move to first"->{repeat(s.rows.indexOfFirst{it.id==row.id}){lib.edit(row.id,"up")};session.say("Priority changed. Sign again to apply it.")}
            else->{lib.edit(row.id,"toggle");session.say("Selection changed. Sign again to apply it.")}
        }}.setNegativeButton("Close",null).show()
    }
    private fun work(msg:String,task:((String)->Unit)->String){val s=session;if(s.busy)return;s.busy=true;s.say(msg);val main=Handler(Looper.getMainLooper())
        s.worker.execute{val result=runCatching{task { m->main.post{s.say(m)} }};main.post{s.busy=false;s.say(result.getOrElse{"Could not finish: ${it.localizedMessage?:it.javaClass.simpleName}"})}}}
    private fun install(c:Context,src:InputStream):String {val f=File.createTempFile("import-",".roto",c.cacheDir);try{
        f.outputStream().use{PackageFormat.transfer(src,it,PackageFormat.MAX_ARCHIVE)};return Library(c).install(f,Packs::validate)
    }finally{f.delete()}}
    private fun examples(){val labels=arrayOf("Legacy: Granny","Buffer's Speedrun mod");val files=arrayOf("Legacy-Granny.roto","Buffers-Speedrun.roto");val ids=arrayOf("buffer.legacy-granny","buffer.speedrun");val c=applicationContext
        AlertDialog.Builder(this).setTitle("Try an included mod").setItems(labels){_,i->work("Loading example…"){
            val l=Library(c);val rows=l.items();val existing=rows.firstOrNull{it.id==ids[i]}
            if(existing==null)c.assets.open(files[i]).use{install(c,it)} else {
                val manifest=java.util.zip.ZipInputStream(c.assets.open(files[i])).use{z->check(z.nextEntry.name=="manifest.json");org.json.JSONObject(z.readBytes().toString(Charsets.UTF_8))}
                require(existing.manifest.toString()==manifest.toString()){ "A different pack already uses this ID. Remove that row first." };if(!existing.on)l.edit(existing.id,"toggle");repeat(rows.indexOf(existing)){l.edit(existing.id,"up")}
            };"Loaded ${labels[i]}."}}.setNegativeButton("Cancel",null).show()}
    private fun sign(s:Stack){val c=applicationContext;val u=uriString?.let(Uri::parse);val f=if(u==null)installed() else null;val mark=stamp(s)
        val run={work("Preparing a separate copy…"){status->
            prefs.edit().remove("builtFor").apply();val source:()->InputStream={if(u!=null)requireNotNull(c.contentResolver.openInputStream(u)) else requireNotNull(f).inputStream()}
            BuildCopy.build(c,source,StudioPlan(c,s),status);val last="Signed with ${s.countText} · ${s.branding.name}";prefs.edit().putString("builtFor",mark).putString("last",last).putString("file",s.branding.apk).apply();"Ready. Save the APK, then open it in Files to install."}}
        if(s.count==0)AlertDialog.Builder(this).setTitle("Sign without mods?").setMessage("This makes a separate copy with the original menu and wake-up speed.").setPositiveButton("Sign plain copy"){_,_->run()}.setNegativeButton("Cancel",null).show() else run()
    }
    private fun remember(u:Uri?){val old=uriString;prefs.edit().putString("uri",u?.toString()).apply();if(old!=null&&old!=u?.toString())runCatching{contentResolver.releasePersistableUriPermission(Uri.parse(old),Intent.FLAG_GRANT_READ_URI_PERMISSION)}}
    private fun pick(code:Int){val i=Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE,code==MODS);runCatching{startActivityForResult(i,code)}.onFailure{session.say("Open Android Files to choose a document.")}}
    private fun savePicker(){val i=Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/vnd.android.package-archive").putExtra(Intent.EXTRA_TITLE,prefs.getString("file",null));runCatching{startActivityForResult(i,SAVE)}.onFailure{session.say("Android Files is unavailable.")}}
    @Deprecated("System document picker") override fun onActivityResult(code:Int,result:Int,data:Intent?){super.onActivityResult(code,result,data);if(result!=RESULT_OK||data==null)return;val c=applicationContext
        if(code==MODS){val clip=data.clipData;val count=clip?.itemCount?:1;if(count !in 1..16){session.say("Choose up to 16 mods at once.");return};val uris=(clip?.let{v->(0 until count).mapNotNull{v.getItemAt(it).uri}}?:listOfNotNull(data.data)).distinct()
            work("Checking mods…"){uris.joinToString("\n"){u->runCatching{require(u.scheme=="content");requireNotNull(c.contentResolver.openInputStream(u)).use{ "Loaded ${install(c,it)}." }}.getOrElse{"Not loaded: ${it.localizedMessage?:"invalid pack"}"}}};return}
        val uri=data.data?.takeIf{it.scheme=="content"}?:return
        when(code){SOURCE->runCatching{contentResolver.takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);remember(uri);session.say("Document selected. The original APK is verified before signing.")}.onFailure{session.say("Choose a local document with persistent read access.")}
            SAVE->work("Saving…"){require(uri.toString()!=uriString){"Choose a new document, not the source APK."};val f=BuildCopy.output(c);require(f.isFile);val n=requireNotNull(c.contentResolver.openOutputStream(uri,"wt")).use{dst->f.inputStream().use{it.copyTo(dst,131072)}};require(n==f.length());"Saved signed APK. Open it in Files to install."}}
    }
    companion object {private val live=Session();private const val SOURCE=1;private const val MODS=2;private const val SAVE=3}
}
