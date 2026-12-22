package app.buffer.n1989

import android.animation.ValueAnimator
import android.app.*
import android.content.*
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.*
import android.net.Uri
import android.os.*
import android.provider.OpenableColumns
import android.view.*
import android.widget.*
import java.io.File
import java.util.concurrent.Executors

class Desk:Activity() {
    private val ink=Color.rgb(18,17,15);private val panel=Color.rgb(32,29,25);private val paper=Color.rgb(242,231,212);private val faint=Color.rgb(196,181,158);private val copper=Color.rgb(244,162,104)
    private lateinit var root:LinearLayout; private lateinit var scroll:ScrollView; private lateinit var library:Library;private lateinit var bridge:Bridge
    private var shiz=false;private var busy=false;private var note="";private val worker=Executors.newSingleThreadExecutor()
    private fun dp(v:Int)=(v*resources.displayMetrics.density+.5f).toInt()
    private fun pad(v:View,h:Int,t:Int,b:Int=t){v.setPadding(dp(h),dp(t),dp(h),dp(b))}
    private fun bg(color:Int,line:Int=0)=GradientDrawable().apply {setColor(color);if(line!=0)setStroke(dp(1),line);cornerRadius=dp(2).toFloat()}
    private fun face(serif:Boolean)=Typeface.create(if(serif)"serif" else "sans-serif",Typeface.NORMAL)
    private fun label(p:LinearLayout,s:String,size:Int,color:Int=paper,serif:Boolean=false):TextView=TextView(this).apply {text=s;textSize=size.toFloat();setTextColor(color);typeface=face(serif);setLineSpacing(dp(2).toFloat(),1f);p.addView(this)}
    private fun mark(p:LinearLayout,s:String)=label(p,s.uppercase(java.util.Locale.ROOT),11,copper).apply {letterSpacing=.16f;typeface=Typeface.DEFAULT_BOLD}
    private fun gap(p:LinearLayout,n:Int){p.addView(View(this),1,dp(n))}
    private fun box(p:LinearLayout):LinearLayout=LinearLayout(this).also { it.orientation=1;it.background=bg(panel,Color.rgb(86,74,59));pad(it,16,15);p.addView(it) }
    private fun action(p:LinearLayout,s:String,hot:Boolean=false,fn:()->Unit):Button=Button(this).apply {text=s;isAllCaps=false;textSize=15f;minHeight=dp(46);minimumHeight=dp(46);setTextColor(if(hot)ink else paper);background=RippleDrawable(ColorStateList.valueOf(0x44888888),bg(if(hot)copper else 0xff363029.toInt(),0xff685846.toInt()),null);pad(this,12,6);isEnabled=!busy;alpha=if(busy).55f else 1f;setOnClickListener {fn()};p.addView(this)}
    private fun external(url:String){runCatching { startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(url))) }.onFailure {message("No browser is available.")} }
    private fun link(p:LinearLayout,s:String,url:String){val l=LinearLayout(this);l.orientation=1;l.layoutParams=LinearLayout.LayoutParams(-2,-2);label(l,s,18,copper,true);l.addView(View(this).apply{setBackgroundColor(Color.WHITE)},-1,dp(1));l.isFocusable=true;l.contentDescription="$s, link";l.setOnClickListener{external(url)};p.addView(l)}
    private fun message(s:String){if(isDestroyed||isFinishing)return;note=s;draw()}
    override fun onCreate(state:Bundle?){super.onCreate(state);library=Library(this);scroll=ScrollView(this);scroll.setBackgroundColor(ink);scroll.isFillViewport=true;scroll.setOnApplyWindowInsetsListener{v,i->v.setPadding(i.systemWindowInsetLeft,i.systemWindowInsetTop,i.systemWindowInsetRight,i.systemWindowInsetBottom);i};root=LinearLayout(this);root.orientation=1;pad(root,22,22,36);scroll.addView(root);setContentView(scroll);bridge=Bridge(this){s->runOnUiThread{message(s)}}}
    override fun onResume(){super.onResume();draw()}
    override fun onDestroy(){bridge.close();worker.shutdown();super.onDestroy()}
    private fun draw(){val pos=scroll.scrollY;root.removeAllViews();val header=LinearLayout(this);header.gravity=Gravity.CENTER_VERTICAL;root.addView(header);header.addView(ImageView(this).apply{setImageResource(R.drawable.ligature);setBackgroundColor(Color.BLACK);contentDescription="1989 monogram"},dp(58),dp(58));val head=LinearLayout(this);head.orientation=1;pad(head,12,0);header.addView(head);mark(head,"Buffer  /  archive tools");label(head,"1989",37,paper,true);gap(root,16);mark(root,"Edition 26.1     /     Android");gap(root,7);label(root,"The overlay desk",30,paper,true);label(root,"Import, arrange and keep your ROTO files in one place.",15,faint);gap(root,18)
        val confirmed=Game.selected(this);val matches=if(confirmed==null)Game.candidates(this) else emptyList();val g=box(root);mark(g,"01     Game record");gap(g,6)
        when {confirmed!=null->{label(g,"Granny: Legacy",21,paper,true);label(g,confirmed,13,faint);label(g,if(Game.supports(this,confirmed))"This installation declares ROTO API 1." else "Local stack only. This game has not declared ROTO support.",14,faint);gap(g,9);action(g,"Open game"){packageManager.getLaunchIntentForPackage(confirmed)?.let(::startActivity) ?: message("No launch activity found.")}}
        matches.isNotEmpty()->{label(g,"Granny: Legacy found",21,paper,true);label(g,"Matching launcher title. Confirm the installed package to pair it.",14,faint);gap(g,8);action(g,"Confirm game"){AlertDialog.Builder(this).setTitle("Choose the game you installed").setItems(matches.toTypedArray()){_,i->confirm(matches[i])}.setNegativeButton("Cancel",null).show()}}
        else->{label(g,"granny legacy isn't installed, please install it at:",16);link(g,"Granny: Legacy",Game.PAGE);gap(g,6);label(g,"Different launcher title? Identify your installed copy using its original APK.",13,faint)}}
        if(confirmed==null){gap(g,8);action(g,"Identify from APK"){pick(18,false)}}
        gap(root,20);mark(root,"02     Overlay stack");gap(root,7);action(root,"import .roto(s)",true){if(confirmed==null){message("Confirm an installed game first.");return@action};if(shiz&&bridge.stager==null){message("Connect Shizuku or select Standard first.");return@action};pick(19,true)}.isEnabled=!busy&&confirmed!=null
        val rows=library.items();gap(root,8);label(root,if(rows.isEmpty())"No overlays imported." else "Highest enabled overlay wins when paths overlap.",14,faint)
        for((i,r) in rows.withIndex()){gap(root,7);val card=box(root);mark(card,"%02d   /   %s".format(i+1,if(r.on)"In stack" else "Disabled"));label(card,r.manifest.getString("title"),21,paper,true);label(card,"${r.manifest.getString("creator")}   /   v${r.manifest.getString("version")}",14,faint);gap(card,5);action(card,"Manage overlay"){manage(r,i,rows.size)}}
        gap(root,10);label(root,"don't have any mods? Visit:",14,faint);link(root,"1989 Mods",Game.SITE)
        gap(root,20);val mode=box(root);mark(mode,"03     Import engine");gap(mode,5);label(mode,if(shiz)"Shizuku" else "Standard",21,paper,true);label(mode,"Both modes import selected files into 1989. Neither edits the game's APK or private storage.",14,faint);gap(mode,7);action(mode,if(shiz)"Switch to Standard" else "Use Shizuku"){shiz=!shiz;if(shiz)bridge.connect() else {bridge.standard();message("Standard file picker ready.")};draw()};if(shiz&&bridge.stager==null&&!busy){gap(mode,6);action(mode,"Connect Shizuku"){bridge.connect()}}
        if(note.isNotEmpty()){gap(root,10);label(root,note,15,copper).accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE};gap(root,20);mark(root,"1989     /     Made by Buffer")
        if(ValueAnimator.areAnimatorsEnabled()){root.alpha=.76f;root.translationY=dp(4).toFloat();root.animate().alpha(1f).translationY(0f).setDuration(170).start()};scroll.post{scroll.scrollTo(0,pos)} }
    private fun manage(r:Library.Item,i:Int,n:Int){val ops=linkedMapOf((if(r.on)"Disable" else "Enable") to "toggle");if(i>0)ops["Move up"]="up";if(i<n-1)ops["Move down"]="down";ops["Remove"]="remove";AlertDialog.Builder(this).setTitle(r.manifest.getString("title")).setItems(ops.keys.toTypedArray()){_,k->val op=ops.values.elementAt(k);if(op=="remove")AlertDialog.Builder(this).setMessage("Remove this copy from 1989? Your original .roto is unchanged.").setPositiveButton("Remove"){_,_->library.edit(r.id,op);draw()}.setNegativeButton("Cancel",null).show() else {library.edit(r.id,op);draw()}}.show()}
    private fun confirm(pkg:String){AlertDialog.Builder(this).setTitle("Pair this installation?").setMessage("$pkg\n\n1989 will remember this package and its current signer on this phone.").setPositiveButton("Pair"){_,_->runCatching{Game.bind(this,pkg)}.onSuccess{message("Installation paired.")}.onFailure{message("Could not verify this installation.")}}.setNegativeButton("Cancel",null).show()}
    private fun pick(code:Int,multi:Boolean){startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE,multi),code)}
    private fun name(u:Uri):String=contentResolver.query(u,arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use { if(it.moveToFirst())it.getString(0) else null } ?: "file"
    @Deprecated("Document picker callback") override fun onActivityResult(code:Int,result:Int,data:Intent?){super.onActivityResult(code,result,data);if(result!=RESULT_OK||data==null||code !in 18..19)return
        val uris=(data.clipData?.let { clip->(0 until clip.itemCount).mapNotNull{clip.getItemAt(it).uri} } ?: listOfNotNull(data.data)).distinct();if(uris.isEmpty()||uris.size>16){message("Choose between 1 and 16 files at a time.");return};val remote=if(shiz)bridge.stager else null;val useBridge=shiz;busy=true;message("Checking selected files…");worker.execute{var target:String?=null;val results=mutableListOf<String>();for(u in uris){val tmp=File.createTempFile("selection-",".tmp",cacheDir);try{require(u.scheme=="content");val filename=name(u);require(filename.endsWith(if(code==18)".apk" else ".roto",true)){"Unexpected file extension."};contentResolver.openFileDescriptor(u,"r")!!.use{src->if(code==19&&useBridge){requireNotNull(remote){"Shizuku is disconnected."};ParcelFileDescriptor.open(tmp,ParcelFileDescriptor.MODE_WRITE_ONLY or ParcelFileDescriptor.MODE_TRUNCATE).use{dst->require(remote.stage(src,dst) in 1..PackageFormat.MAX_ARCHIVE)}}else ParcelFileDescriptor.AutoCloseInputStream(ParcelFileDescriptor.dup(src.fileDescriptor)).use{input->tmp.outputStream().use{PackageFormat.transfer(input,it,if(code==18)2L*1024*1024*1024 else PackageFormat.MAX_ARCHIVE)}}};if(code==18)target=Game.fromApk(this,tmp) else results+="Imported: ${library.install(tmp)}"}catch(e:Exception){results+="Not imported: ${e.localizedMessage ?: "invalid selection"}"}finally{tmp.delete()} };runOnUiThread{if(!isDestroyed){busy=false;message(results.joinToString("\n"));target?.let(::confirm)}}}}
}
