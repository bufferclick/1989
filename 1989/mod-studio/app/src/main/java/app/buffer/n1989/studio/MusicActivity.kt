package app.buffer.n1989.studio

import android.app.Activity
import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.widget.*
import app.buffer.n1989.game.TrackPreview
import app.buffer.n1989.title.BuildCopy

/** Private editable selection alongside an immutable receipt read from this target APK. */
class MusicActivity:Activity(){
    private lateinit var music:MusicProfile;private lateinit var body:LinearLayout
    private var pending:String?=null;private var busy=false;private var message="";private var messageKey:String?=null;private var epoch=0
    private val preview=TrackPreview();private val gameId by lazy { intent.getStringExtra("game") }
    private fun stop(){epoch++;preview.stop()}
    override fun onPause(){stop();super.onPause()}
    override fun onCreate(state:Bundle?){super.onCreate(state);val scope=intent.getStringExtra("profile")
        if(scope==null || !BetterLayout.validScope(scope)){finish();return};music=MusicProfile(this,scope);pending=state?.getString("pending");val pad=(12*resources.displayMetrics.density).toInt();body=LinearLayout(this).apply{orientation=1;setPadding(pad,pad,pad,pad)};setContentView(ScrollView(this).apply{addView(body)});draw()}
    private fun say(s:String,key:String?=null){message=s;messageKey=key;draw();body.announceForAccessibility(s)}
    private fun play(k:String,original:Boolean){stop();val token=epoch;Thread{val result=runCatching {
        val path=gameId?.let{BuildCopy.localGame(this,it)?.applicationInfo?.sourceDir};val f=if(original)OriginalPreview.file(this,k,path) else music.file(k)
        ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_READ_ONLY)
    };runOnUiThread{if(token!=epoch || isDestroyed || isFinishing){result.getOrNull()?.close();return@runOnUiThread};result.onSuccess { fd->runCatching {preview.play(fd){say("Could not play preview.")}}.onFailure{say("Could not play preview.")} }.onFailure{say("Preview unavailable. Check the original game file.")} }}.start()}
    private fun draw(){body.removeAllViews();fun text(s:String,sp:Float){body.addView(TextView(this).apply{text=s;textSize=sp;typeface=Typeface.SERIF})}
        fun button(box:LinearLayout,label:String,enabled:Boolean=true,action:()->Unit)=Button(this).apply{text=label;isAllCaps=false;isEnabled=enabled&&!busy;setOnClickListener{action()};box.addView(this)}
        val state=songState(music,installedTracks(installedProps(this,gameId)))
        text("Custom Music",24f);text("Preview compares your selection with the original. Only a confirmed game update changes installed music.",15f)
        for((i,k) in music.tracks.withIndex()){val row=LinearLayout(this);body.addView(row);val used=music.id(k)!=null
            row.addView(CheckBox(this).apply{text=listOf("Title menu","Ordinary gameplay","Chase")[i];isChecked=music.enabled(k);isEnabled=used&&!busy;setOnCheckedChangeListener{_,on->music.enable(k,on);draw()}},LinearLayout.LayoutParams(0,-2,1f));button(row,if(used)"Replace track" else "Add track"){stop();pending=k;runCatching{startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),17)}.onFailure{pending=null;say("Files is unavailable.",k)}}.contentDescription="Choose $k track"
            text(state.getString("$k.file").orEmpty(),16f);text(state.getString("$k.state").orEmpty(),14f);if(messageKey==k && message.isNotEmpty())text(message,15f);val ab=LinearLayout(this);body.addView(ab);button(ab,"Preview selected",used){play(k,false)};button(ab,"Preview original"){play(k,true)};button(ab,"Stop"){stop()}}
        body.addView(CheckBox(this).apply{text="Use the chase selection for spider encounters";isEnabled=!busy;isChecked=music.enabled("spider");setOnCheckedChangeListener{_,v->music.enable("spider",v);draw()}});text(state.getString("spider.state").orEmpty(),14f);if(messageKey==null && message.isNotEmpty())text(message,15f);button(body,"Close"){finish()}
    }
    @Deprecated("Android Files") override fun onActivityResult(req:Int,result:Int,data:Intent?){super.onActivityResult(req,result,data);if(req!=17)return;val k=pending?:return;pending=null;val u=data?.data
        if(result!=RESULT_OK||u?.scheme!="content"){say("Cancelled. Kept: ${music.label(k)}",k);return};busy=true;say("Preparing song…",k);Thread{val r=runCatching{music.select(k,requireNotNull(contentResolver.openInputStream(u)),pickedName(this,u))};runOnUiThread{if(!isDestroyed&&!isFinishing){busy=false;say(if(r.isSuccess)"Selected: ${music.label(k)}" else "Could not use that file. Kept: ${music.label(k)}",k)}}}.start()}
    override fun onSaveInstanceState(out:Bundle){super.onSaveInstanceState(out);out.putString("pending",pending)}
}
