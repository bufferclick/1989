package app.buffer.n1989.studio

import app.buffer.n1989.game.HudGeometry
import org.json.JSONObject
import android.app.Activity
import android.content.Intent
import android.content.res.ColorStateList
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.widget.*
import kotlin.math.roundToInt

/** Edits the geometry that will be written into the Unity scene, not a second
 * set of tap handlers on top of gameplay. Both entry points edit the same draft. */
class ControlsActivity : Activity() {
    private lateinit var model:BetterLayout
    private lateinit var field:FrameLayout
    private lateinit var geometry:HudGeometry
    private var inspecting=false
    private lateinit var tray:LinearLayout
    private lateinit var mode:TextView
    private lateinit var slider:SeekBar
    private lateinit var all:CheckBox
    private lateinit var cycle:TextView
    private val tiles=mutableListOf<TextView>()
    private var faces=emptyMap<String,android.graphics.Bitmap>()
    private var selected=0;private var opacity=false;private var syncing=false;private var bottom=false
    private val edge=0xff292a2c.toInt();private val green=0xff9be589.toInt()
    private fun dp(n:Int)=(n*resources.displayMetrics.density).roundToInt()
    private fun face(color:Int,border:Int,width:Int=2)=GradientDrawable().apply{setColor(color);setStroke(dp(width),border)}
    private fun label(s:String)=TextView(this).apply{text=s;gravity=Gravity.CENTER;setTextColor(Color.WHITE);textSize=13f;typeface=Typeface.create(Typeface.MONOSPACE,Typeface.BOLD);setPadding(dp(5),dp(2),dp(5),dp(2))}
    private fun action(s:String, fn:()->Unit)=label(s).apply{background=face(0xff393a3b.toInt(),edge);minHeight=dp(32);isFocusable=true;setOnClickListener{fn()}}
    private fun pin(w:Int,h:Int,g:Int)=FrameLayout.LayoutParams(w,h,g)
    override fun onCreate(saved:Bundle?){
        super.onCreate(saved)
        val url=intent.data;val external=intent.action==Intent.ACTION_VIEW
        if(external && (url?.scheme!="roto1989" || url.host!=packageName || url.path!="/controls")){finish();return}
        val scope=(if(external)url?.getQueryParameter("profile") else intent.getStringExtra("profile")) ?: ""
        if(!BetterLayout.validScope(scope)){finish();return};model=BetterLayout.read(this,scope,saved?.getString("draft"));selected=(saved?.getInt("selected") ?: 0).coerceIn(model.pads.indices);opacity=saved?.getBoolean("opacity")==true;bottom=saved?.getBoolean("bottom")==true
        @Suppress("DEPRECATION") window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        geometry=try{HudGeometry(JSONObject(assets.open("play-geometry.json").bufferedReader().use{it.readText()}))}catch(_:Exception){Toast.makeText(this,"The gameplay layout is unavailable.",Toast.LENGTH_LONG).show();finish();return}
        inspecting=saved?.getBoolean("inspecting")==true
        field=FrameLayout(this);field.setBackgroundColor(0xff20242a.toInt());setContentView(field)
        for(i in model.pads.indices){val tile=label("");tiles+=tile;field.addView(tile);tile.isFocusable=true;tile.setOnClickListener{select(i)}
            var dragging=false;var pointer=-1;var dx=0f;var dy=0f;var downX=0f;var downY=0f
            fun follow(e:MotionEvent){
                if(e.getPointerId(0)!=pointer || (e.rawX==downX && e.rawY==downY))return
                if(!dragging && Math.hypot((e.rawX-downX).toDouble(),(e.rawY-downY).toDouble())<=android.view.ViewConfiguration.get(this).scaledTouchSlop)return
                dragging=true;inspecting=false;tray.visibility=View.GONE
                val w=field.width;val h=field.height
                if(w<tile.width||h<tile.height||w==0||h==0)return
                val x=(e.rawX-dx).coerceIn(0f,(w-tile.width).toFloat())
                val y=(e.rawY-dy).coerceIn(0f,(h-tile.height).toFloat())
                val g=geometry.faces[i];val k=h*model.pads[i].size/108000f
                model.pads[i]=model.pads[i].copy(x=((x+tile.width/2f-g.dx*k)/w).coerceIn(0f,1f),y=((y+tile.height/2f-g.dy*k)/h).coerceIn(0f,1f),moved=true)
                // Just translate this tile. Don't repaint every icon on each motion event.
                tile.x=x;tile.y=y
            }
            tile.setOnTouchListener{v,e->when(e.actionMasked){
                MotionEvent.ACTION_DOWN->{v.requestUnbufferedDispatch(e);pointer=e.getPointerId(0);downX=e.rawX;downY=e.rawY;dx=downX-v.x;dy=downY-v.y;dragging=false;true}
                MotionEvent.ACTION_MOVE->{follow(e);true}
                // Android need not emit a MOVE at the lift coordinates. Commit the real
                // final position; using the penultimate sample left fast drags short.
                MotionEvent.ACTION_UP->{follow(e);pointer=-1;if(!dragging)v.performClick() else place();true}
                MotionEvent.ACTION_POINTER_UP->{if(e.getPointerId(e.actionIndex)==pointer){if(e.actionIndex==0)follow(e);pointer=-1};true}
                MotionEvent.ACTION_CANCEL->{pointer=-1;true};else->true}}
        }
        tray=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;background=face(0xf2222323.toInt(),0xff080808.toInt());setPadding(dp(5),dp(2),dp(5),dp(2))};field.addView(tray,pin(dp(270),-2,Gravity.TOP or Gravity.CENTER_HORIZONTAL))
        val heading=LinearLayout(this);tray.addView(heading);cycle=action(""){select((selected+1)%tiles.size)};cycle.contentDescription="Select next control";heading.addView(cycle,LinearLayout.LayoutParams(0,-2,1f));heading.addView(action("Move panel"){bottom=!bottom;place()})
        val row=LinearLayout(this);tray.addView(row);mode=action(""){opacity=!opacity;refresh()};row.addView(mode,LinearLayout.LayoutParams(0,-2,1f));row.addView(action("↶"){setAmount(100);refresh()}.apply{contentDescription="Reset selected setting"});slider=SeekBar(this).apply{progressTintList=ColorStateList.valueOf(green);thumbTintList=ColorStateList.valueOf(green)};tray.addView(slider,-1,dp(28));slider.setOnSeekBarChangeListener(object:SeekBar.OnSeekBarChangeListener{override fun onStartTrackingTouch(s:SeekBar){};override fun onStopTrackingTouch(s:SeekBar){};override fun onProgressChanged(s:SeekBar,n:Int,user:Boolean){if(user && !syncing){setAmount(n+if(opacity)0 else 50);refresh()}}})
        all=CheckBox(this).apply{text="Apply to all buttons";setTextColor(Color.WHITE);isChecked=saved?.getBoolean("all")==true};tray.addView(all);all.setOnCheckedChangeListener{_,checked->if(checked){val p=model.pads[selected];setAmount(if(opacity)p.alpha else p.size);refresh()}}
        tray.addView(action("Done"){inspecting=false;refresh()})
        val footer=LinearLayout(this);field.addView(footer,pin(-2,-2,Gravity.TOP or Gravity.CENTER_HORIZONTAL));footer.addView(action("Cancel"){finish()});footer.addView(action("Select control"){val picker=PopupMenu(this,footer);model.pads.forEachIndexed{i,p->picker.menu.add(0,i,i,p.title)};picker.setOnMenuItemClickListener{select(it.itemId);true};picker.show()});footer.addView(action("Reset controls"){AlertDialog.Builder(this).setTitle("Reset controls? Are you sure?").setMessage("Restore all six controls in this draft. Save build preset to keep it.").setNegativeButton("Cancel",null).setPositiveButton("Yes, I'm sure"){_,_->inspecting=false;model.pads.clear();model.pads.addAll(BetterLayout.defaults);refresh()}.show()});footer.addView(action("Save build preset"){
            if(!model.save(this)){Toast.makeText(this,"Layout was not saved",Toast.LENGTH_LONG).show();return@action}
            Toast.makeText(this,"Build preset saved. To move controls during play, use Pause → Controls Positioning.",Toast.LENGTH_LONG).show();if(external)startActivity(playerHomeIntent(this));finish()
        })
        val app=applicationContext
        Thread({val loaded=runCatching{ControlFaces.load(app)}.getOrNull();runOnUiThread { if(!isDestroyed&&!isFinishing){if(loaded!=null){faces=loaded;place()}else Toast.makeText(this,"Choose the original Mobile 1.3.3 game file to see its control artwork.",Toast.LENGTH_LONG).show()} }},"1989 control faces").start()
        field.addOnLayoutChangeListener{_,l,t,r,b,ol,ot,orr,ob->if(r-l!=orr-ol || b-t!=ob-ot)field.post{place()}};refresh()
    }
    private fun select(i:Int){selected=i;inspecting=true;bottom=tiles[i].y<field.height/2;refresh()}
    private fun setAmount(value:Int){for(i in model.pads.indices)if(i==selected || all.isChecked){val p=model.pads[i];model.pads[i]=if(opacity)p.copy(alpha=value) else p.copy(size=value)}}
    private fun refresh(){tray.visibility=if(inspecting)View.VISIBLE else View.GONE;val p=model.pads[selected];val value=if(opacity)p.alpha else p.size;val name=if(opacity)"Opacity" else "Scale";cycle.text=p.title+"  ›";mode.text="$name: $value%";mode.contentDescription="Switch scale or opacity";syncing=true;slider.max=if(opacity)100 else 150;slider.progress=value-if(opacity)0 else 50;slider.contentDescription="$name: $value%";syncing=false;place()}
    private fun place(){val w=field.width;val h=field.height;if(w<1||h<1)return
        for((i,v) in tiles.withIndex()){val p=model.pads[i];val g=geometry.faces[i];val projected=HudGeometry.Pad().also{it.x=p.x;it.y=p.y;it.size=p.size;it.moved=p.moved};val k=g.k(h,projected);val tw=(g.w*k).roundToInt().coerceAtLeast(1);val th=(g.h*k).roundToInt().coerceAtLeast(1);val lp=v.layoutParams as FrameLayout.LayoutParams;if(lp.width!=tw||lp.height!=th){lp.width=tw;lp.height=th;v.layoutParams=lp};v.x=g.cx(w,h,projected)-tw*.5f;v.y=g.cy(h,projected)-th*.5f;v.contentDescription=p.title+" control";val face=faces[p.key];v.text=if(face==null)p.title else "";v.background=ControlTile(face,p,inspecting && i==selected)}
        val lp=tray.layoutParams as FrameLayout.LayoutParams;val gravity=(if(bottom)Gravity.BOTTOM else Gravity.TOP) or Gravity.CENTER_HORIZONTAL;val margin=if(bottom)0 else dp(38);if(lp.gravity!=gravity || lp.topMargin!=margin){lp.gravity=gravity;lp.topMargin=margin;tray.layoutParams=lp}
    }
    override fun onSaveInstanceState(b:Bundle){super.onSaveInstanceState(b);if(::model.isInitialized){b.putBoolean("inspecting",inspecting);b.putString("draft",model.encode());b.putInt("selected",selected);b.putBoolean("opacity",opacity);b.putBoolean("all",all.isChecked);b.putBoolean("bottom",bottom)}}
}
