package app.buffer.n1989.studio

import android.app.Activity
import android.content.Context
import android.content.res.Configuration
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import app.buffer.n1989.DeskUi
import app.buffer.n1989.Library
import app.buffer.n1989.R
import java.util.concurrent.Executors

/** Native catalogue, not a WebView or a file chooser. All network/ZIP work is off the UI thread. */
class ModBrowserActivity : Activity() {
    private val thumbnails=CatalogueThumbnails()
    private val io=Executors.newSingleThreadExecutor(); private val ui by lazy { DeskUi(this) }
    private val library by lazy { Library(applicationContext) }
    private val version by lazy { packageManager.getPackageInfo(packageName,0).versionName.orEmpty() }
    private lateinit var search:EditText;private lateinit var status:TextView;private lateinit var refresh:Button
    private lateinit var list:ListView;private lateinit var empty:TextView
    private var cards=emptyList<ModDirectory.Card>();private var visible=cards;private var rows=emptyList<Library.Item>()
    private var category="All";private var busy=false;private var notice="";private var pendingKey:String?=null
    private val adapter by lazy { Cards() }
    override fun attachBaseContext(base:Context){
        val theme=base.getSharedPreferences("studio",0).getString("theme","System")
        val night=when(theme){"Light"->Configuration.UI_MODE_NIGHT_NO;"Dark"->Configuration.UI_MODE_NIGHT_YES;else->0}
        super.attachBaseContext(if(night==0)base else base.createConfigurationContext(Configuration(base.resources.configuration).apply { uiMode=(uiMode and Configuration.UI_MODE_NIGHT_MASK.inv()) or night }))
    }
    override fun onCreate(saved:Bundle?){
        super.onCreate(saved);val root=ui.col().apply { setBackgroundColor(ui.pageColor);isFocusableInTouchMode=true };setContentView(root)
        val header=ui.row();ui.pad(header,12,8);root.addView(header)
        ui.button(header,"Back",compact=true){finish()};ui.gap(header,12);header.addView(ui.text("Mod library",22,ui.ink,ui.bold),ui.stretch())
        refresh=ui.button(header,"Refresh",compact=true){load()}
        val tools=ui.col();ui.pad(tools,16,4,8);root.addView(tools);ui.body(tools,"Install a mod from 1989.ro.to directly into your 1989 library. No file picker needed.")
        search=EditText(this).apply { setSingleLine();hint="Search title, author or description";setText(saved?.getString("search").orEmpty()) };tools.addView(search,-1,-2)
        val filters=ui.row();tools.addView(filters);filters.addView(ui.text("Category",14,ui.ink,ui.bold));ui.gap(filters,8)
        val categories=listOf("All")+ModDirectory.categories;val spinner=Spinner(this);filters.addView(spinner,ui.stretch());spinner.contentDescription="Filter by category"
        spinner.adapter=ArrayAdapter(this,android.R.layout.simple_spinner_dropdown_item,categories);spinner.setSelection(categories.indexOf(saved?.getString("category")).coerceAtLeast(0));spinner.onItemSelectedListener=object:AdapterView.OnItemSelectedListener{
            override fun onItemSelected(p:AdapterView<*>?,v:View?,i:Int,l:Long){category=categories[i];if(::status.isInitialized)showRows()};override fun onNothingSelected(p:AdapterView<*>?){}
        }
        status=ui.body(tools,"");status.accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE
        list=ListView(this).apply { dividerHeight=ui.dp(1) };root.addView(list,-1,-1);empty=ui.text("",16,ui.muted).apply { gravity=Gravity.CENTER };root.addView(empty,-1,-1);list.emptyView=empty;list.adapter=adapter
        search.addTextChangedListener(object:TextWatcher{override fun beforeTextChanged(s:CharSequence?,start:Int,count:Int,after:Int){};override fun onTextChanged(s:CharSequence?,start:Int,before:Int,count:Int){showRows()};override fun afterTextChanged(e:Editable?){} })
        load()
    }
    private fun load(){
        if(busy)return;busy=true;notice="Checking the website…";showRows();val edition=version
        io.execute {
            val result=runCatching { ModUpdates.check(edition) }
            runOnUiThread { if(!isDestroyed && !isFinishing){busy=false;cards=result.getOrNull()?.cards.orEmpty();notice=when {result.isFailure->"Couldn't load the catalogue. Check your connection, then refresh.";result.getOrNull()?.complete!=true->"Community listings unavailable. Showing verified website mods.";else->""};rows=library.items();showRows()} }
        }
    }
    private fun install(card:ModDirectory.Card,action:ModDirectory.Action){
        val release=card.release ?: return;if(busy || !action.enabled)return
        busy=true;pendingKey=card.key;notice="Installing ${card.title}…";showRows();val ctx=applicationContext
        io.execute {
            val result=runCatching { ModUpdates.download(ctx,library,release,action.current) };runOnUiThread { if(!isDestroyed && !isFinishing){busy=false;pendingKey=null;rows=library.items();notice=result.fold({"${card.title}: $it."},{"Not changed: ${it.localizedMessage ?: "Download failed"}"});showRows()} }
        }
    }
    private fun showRows(){visible=ModDirectory.filter(cards,search.text.toString(),category);status.text=notice.ifBlank { "${visible.size} of ${cards.size} mods" };empty.text=if(busy)"" else if(cards.isEmpty())"No listings loaded" else "No matching mods";refresh.isEnabled=!busy;adapter.notifyDataSetChanged()}
    private inner class Cards:BaseAdapter(){
        override fun getCount()=visible.size;override fun getItem(i:Int)=visible[i];override fun getItemId(i:Int)=i.toLong()
        override fun getView(i:Int,old:View?,parent:ViewGroup):View {
            val card=getItem(i);val row=old as? LinearLayout ?: ui.col();row.removeAllViews();row.setBackgroundColor(ui.white);ui.pad(row,16,14)
            val top=ui.row();row.addView(top);val art=ModArtwork.catalogueArt(card.key)
            val badge=FrameLayout(this@ModBrowserActivity)
            if(art==null)badge.addView(ui.text(String(Character.toChars(card.title.codePointAt(0))),20,ui.white,ui.bold).apply {gravity=Gravity.CENTER;background=ui.shape(ui.ink,8)},-1,-1)
            if(art!=null || card.thumbnail!=null){val image=ImageView(this@ModBrowserActivity).apply{scaleType=ImageView.ScaleType.FIT_CENTER}
                badge.addView(image,-1,-1);if(art!=null)image.setImageResource(art) else thumbnails.show(image,requireNotNull(card.thumbnail))}
            badge.contentDescription="${card.title} icon";top.addView(badge,ui.dp(46),ui.dp(46));ui.gap(top,12)
            val title=ui.col();top.addView(title,ui.stretch());title.addView(ui.text(card.title,18,ui.ink,ui.bold));ui.body(title,"By ${card.author} · ${card.category}"+(card.version?.let { " · v$it" } ?: ""),13)
            ui.gap(row,8);ui.body(row,card.description);ui.gap(row,8);val action=ModDirectory.action(card,rows)
            ui.button(row,if(pendingKey==card.key)"Installing…" else action.label,primary=action.enabled,enabled=action.enabled&&!busy){install(card,action)}.contentDescription="${action.label}: ${card.title}"
            return row
        }
    }
    override fun onSaveInstanceState(out:Bundle){super.onSaveInstanceState(out);out.putString("search",search.text.toString());out.putString("category",category)}
    override fun onDestroy(){thumbnails.close();io.shutdown();super.onDestroy()}
}
