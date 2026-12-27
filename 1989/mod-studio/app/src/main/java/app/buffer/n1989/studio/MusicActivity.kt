package app.buffer.n1989.studio

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.view.Gravity
import android.graphics.Typeface
import android.widget.*

/** A private draft per game scope. Never read a path, method or track URL from a pack. */
class MusicActivity:Activity(){
    private lateinit var music:MusicProfile;private lateinit var body:LinearLayout;private var pending:String?=null;private var busy=false;private var message=""
    override fun onCreate(state:Bundle?){super.onCreate(state);val scope=intent.getStringExtra("profile")
        if(scope==null||!BetterLayout.validScope(scope)){finish();return};music=MusicProfile(this,scope);pending=state?.getString("pending");val d=resources.displayMetrics;val pad=(16*d.density).toInt();body=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(pad,pad,pad,pad)};setContentView(ScrollView(this).apply{addView(body)});window.setGravity(Gravity.CENTER);window.setLayout(minOf((470*d.density).toInt(),(d.widthPixels*.92f).toInt()),-2);draw()}
    private fun draw(){body.removeAllViews();fun text(value:String,sp:Float){body.addView(TextView(this).apply{text=value;textSize=sp;typeface=Typeface.SERIF})}
        text("Custom Music",24f);text("Choose songs from Files, including MP3, M4A, Ogg, FLAC and WAV when supported by Android. Sign and install once after edits. During play the game itself starts and stops the hunt music.",15f)
        for((i,k) in music.tracks.withIndex()){val name=listOf("Title menu","Ordinary gameplay","Chase")[i];val row=LinearLayout(this);body.addView(row);val used=music.id(k)!=null
            row.addView(CheckBox(this).apply{text=name;isChecked=music.enabled(k);isEnabled=used&&!busy;setOnCheckedChangeListener{_,on->music.enable(k,on)}},LinearLayout.LayoutParams(0,-2,1f));row.addView(Button(this).apply{text=if(used)"Replace track" else "Add track";contentDescription="Choose $k track";isAllCaps=false;isEnabled=!busy;setOnClickListener{pending=k;runCatching{startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),17)}.onFailure{pending=null;message="Files is unavailable.";draw()}}})}
        body.addView(CheckBox(this).apply{text="replace current chase music with the spider chase music?";isEnabled=!busy;isChecked=music.enabled("spider");setOnCheckedChangeListener{_,v->music.enable("spider",v)}});text("When checked, the spider also uses your custom chase track.",14f);if(message.isNotEmpty())text(message,14f)
        body.addView(Button(this).apply{text="Close";isAllCaps=false;isEnabled=!busy;setOnClickListener{finish()}})
    }
    @Deprecated("Android Files") override fun onActivityResult(req:Int,result:Int,data:Intent?){super.onActivityResult(req,result,data);if(req!=17)return;val k=pending?:return;pending=null;val u=data?.data;if(result!=RESULT_OK||u?.scheme!="content"){message="Cancelled. Previous track kept.";draw();return}
        busy=true;message="Preparing song…";draw();Thread{val r=runCatching{music.select(k,requireNotNull(contentResolver.openInputStream(u)))};runOnUiThread{if(!isDestroyed&&!isFinishing){busy=false;message=r.fold({"Track selected ($it s). Sign and install to apply."},{"No replacement saved. Previous track kept. "+(it.localizedMessage?:"This file could not be decoded.")});draw()}}}.start()}
    override fun onSaveInstanceState(out:Bundle){super.onSaveInstanceState(out);out.putString("pending",pending)}
}
