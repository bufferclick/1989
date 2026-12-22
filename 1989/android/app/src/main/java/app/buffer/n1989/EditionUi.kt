package app.buffer.n1989

import android.animation.ValueAnimator
import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Typeface
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.graphics.drawable.StateListDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.*
import java.util.Locale
import kotlin.math.roundToInt

internal class EditionUi(val ctx: Context) {
    companion object {
        val ink=Color.rgb(12,12,12); val panel=Color.rgb(29,29,29)
        val paper=Color.rgb(241,241,241); val white=Color.WHITE
        val ash=Color.rgb(181,181,181); val line=Color.rgb(63,63,63)
        val graphite=Color.rgb(85,85,85); val hair=Color.rgb(195,195,195)
        val zero=Color.TRANSPARENT
    }
    val display=ctx.resources.getFont(R.font.barlow_condensed_bold)
    val medium=Typeface.create("sans-serif-medium",Typeface.NORMAL)
    fun dp(v: Int)=(v*ctx.resources.displayMetrics.density).roundToInt()
    fun col()=LinearLayout(ctx).apply {orientation=LinearLayout.VERTICAL}
    fun row()=LinearLayout(ctx).apply {orientation=LinearLayout.HORIZONTAL;gravity=Gravity.CENTER_VERTICAL}
    fun pad(v: View,x: Int,t: Int,b: Int=t){ v.setPadding(dp(x),dp(t),dp(x),dp(b)) }
    fun gap(p: LinearLayout,n: Int){val h=p.orientation==LinearLayout.HORIZONTAL;p.addView(View(ctx),if(h)dp(n) else 1,if(h)1 else dp(n))}
    fun spring(p: LinearLayout){p.addView(View(ctx),LinearLayout.LayoutParams(0,1,1f))}
    fun rule(p: LinearLayout,color: Int=line){p.addView(View(ctx).apply{setBackgroundColor(color)},MATCH_PARENT,dp(1))}
    fun shape(fill: Int,stroke: Int=zero,r: Int=0)=GradientDrawable().apply {
        setColor(fill);cornerRadius=dp(r).toFloat();if(stroke!=zero)setStroke(dp(1),stroke)
    }
    fun surface(v: View,fill: Int,stroke: Int=zero,r: Int=9,light: Boolean=false){
        val focus=StateListDrawable().apply {
            addState(intArrayOf(android.R.attr.state_focused),shape(fill,if(light)graphite else white,r))
            addState(intArrayOf(),shape(fill,stroke,r))
        }
        v.background=RippleDrawable(ColorStateList.valueOf(if(light)0x30000000 else 0x40FFFFFF),focus,null)
    }
    fun text(s: String,sp: Int,color: Int=white,type: Typeface=Typeface.DEFAULT)=TextView(ctx).apply {
        text=s;textSize=sp.toFloat();setTextColor(color);typeface=type;includeFontPadding=false;gravity=Gravity.CENTER_VERTICAL
    }
    fun body(p: LinearLayout,s: String,sp: Int=15,c: Int=ash)=text(s,sp,c).apply { setLineSpacing(dp(2).toFloat(),1f);p.addView(this) }
    fun micro(s: String,c: Int=ash)=text(s,11,c,Typeface.MONOSPACE).apply {letterSpacing=.075f}
    fun tag(p: LinearLayout,s: String,c: Int=ash)=micro(s,c).also{p.addView(it)}
    fun title(p: LinearLayout,s: String,size: Int=48,c: Int=white)=text(s,size,c,display).apply {
        letterSpacing=-.012f;isAccessibilityHeading=true;p.addView(this)
    }
    fun icon(res: Int,size: Int,color: Int): Drawable=ctx.getDrawable(res)!!.mutate().apply {
        setTint(color);setBounds(0,0,dp(size),dp(size))
    }
    fun glyph(res: Int,color: Int=white,margin: Int=0)=ImageView(ctx).apply {
        setImageResource(res);setColorFilter(color);scaleType=ImageView.ScaleType.FIT_CENTER
        importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO;pad(this,margin,margin)
    }
    fun button(p: LinearLayout,s: String,primary: Boolean=false,link: Boolean=false,enabled: Boolean=true,
               iconRes: Int=0,weight: Boolean=false,left: Boolean=false,onClick: ()->Unit):Button {
        val fill=if(!enabled)panel else if(primary)paper else panel
        val fg=if(!enabled)ash else if(primary)ink else white
        return Button(ctx).apply {
            stateListAnimator=null;isAllCaps=false;text=s;textSize=15f;typeface=medium;setTextColor(fg)
            minWidth=0;minimumWidth=0;minHeight=dp(49);minimumHeight=dp(49);includeFontPadding=false
            gravity=if(left)Gravity.START or Gravity.CENTER_VERTICAL else Gravity.CENTER
            surface(this,fill,if(primary && enabled)paper else line,10,primary&&enabled)
            pad(this,13,10);if(iconRes!=0){setCompoundDrawablesRelative(icon(iconRes,19,fg),null,null,null);compoundDrawablePadding=dp(8)}
            if(link){setCompoundDrawablesRelative(compoundDrawablesRelative[0],null,icon(R.drawable.ic_north_east,16,fg),null);paintFlags=paintFlags or Paint.UNDERLINE_TEXT_FLAG;contentDescription="$s, opens in browser"}
            isEnabled=enabled;setOnClickListener{onClick()};Motion.press(this)
            p.addView(this,if(weight)LinearLayout.LayoutParams(0,WRAP_CONTENT,1f) else LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT))
        }
    }
    /** One full-width catalog entry; graphic, text and affordance share a single button target. */
    fun entry(p: LinearLayout,s: String,hint: String,res: Int,external: Boolean=false,onClick: ()->Unit): View {
        val r=object:LinearLayout(ctx){override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo){super.onInitializeAccessibilityNodeInfo(info);info.className=Button::class.java.name}}
        r.orientation=LinearLayout.HORIZONTAL;r.gravity=Gravity.CENTER_VERTICAL;pad(r,0,13);surface(r,ink,r=6);r.minimumHeight=dp(65)
        val med=glyph(res,paper,8);med.background=shape(panel,line,10);r.addView(med,dp(37),dp(37));gap(r,13)
        val labels=col();r.addView(labels,LinearLayout.LayoutParams(0,WRAP_CONTENT,1f));labels.addView(text(s,17,white,medium).apply {if(external)paintFlags=paintFlags or Paint.UNDERLINE_TEXT_FLAG});gap(labels,4);labels.addView(text(hint,13,ash))
        gap(r,8);r.addView(glyph(if(external)R.drawable.ic_north_east else R.drawable.ic_arrow_forward),dp(18),dp(18))
        r.importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_YES;for(i in 0 until r.childCount)r.getChildAt(i).importantForAccessibility=View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        r.contentDescription=if(external)"$s, opens in browser" else s;r.isFocusable=true;r.setOnClickListener{onClick()};Motion.press(r);p.addView(r);rule(p);return r
    }
    fun pill(p: LinearLayout,s: String,light: Boolean=false):TextView {
        val v=micro(s,if(light)ink else paper);v.textSize=10f;v.background=shape(if(light)paper else panel,if(light)hair else line,30);pad(v,9,5);p.addView(v);return v
    }
    fun fmt(n: Int)="%02d".format(Locale.ROOT,n)
}

/** Animated integer metric: accessibility exposes the destination, never reads every intermediate digit. */
internal class Counter(private val view: TextView,private val ui: EditionUi) {
    private var animator: ValueAnimator?=null
    private var shown=0; private var target=-1
    fun set(value: Int,animate: Boolean){
        if(target==value)return;val first=target<0;target=value;animator?.cancel();view.contentDescription="$value overlays"
        if(!animate||!Motion.allowed()||first||shown==value){shown=value;view.text=ui.fmt(value);return}
        animator=ValueAnimator.ofInt(shown,value).apply {duration=330;interpolator=Motion.ease;addUpdateListener{shown=it.animatedValue as Int;view.text=ui.fmt(shown)};start()}
    }
}
