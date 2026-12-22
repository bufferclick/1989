package app.buffer.n1989

import android.animation.ValueAnimator
import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.graphics.drawable.StateListDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import kotlin.math.roundToInt

/** Small native control set. A filled button is primary; a stroked, underlined button opens a link. */
internal class Mono(private val context: Context) {
    companion object {
        val ground = Color.rgb(8,8,8)
        val panel = Color.rgb(21,21,21)
        val line = Color.rgb(66,66,66)
        val outline = Color.rgb(142,142,142)
        val white = Color.rgb(249,249,249)
        val soft = Color.rgb(190,190,190)
    }
    fun dp(n: Int) = (n * context.resources.displayMetrics.density).roundToInt()
    fun pad(v: View, x: Int, top: Int, bottom: Int = top) = v.setPadding(dp(x), dp(top), dp(x), dp(bottom))
    fun column() = LinearLayout(context).apply { orientation = LinearLayout.VERTICAL }
    fun row() = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
    fun shape(fill: Int, stroke: Int, radius: Int = 6) = GradientDrawable().apply {
        setColor(fill); if (stroke != Color.TRANSPARENT) setStroke(dp(1), stroke); cornerRadius = dp(radius).toFloat()
    }
    fun gap(p: LinearLayout, n: Int) {
        val horizontal = p.orientation == LinearLayout.HORIZONTAL
        p.addView(View(context), if(horizontal) dp(n) else 1, if(horizontal) 1 else dp(n))
    }
    fun rule(p: LinearLayout) = p.addView(View(context).apply { setBackgroundColor(line) }, MATCH_PARENT, dp(1))
    fun box(p: LinearLayout) = column().also { it.background = shape(panel, line); pad(it,16,15); p.addView(it) }
    fun text(p: LinearLayout, s: String, size: Int, color: Int = white, family: String = "sans-serif"): TextView =
        TextView(context).apply {
            text = s; textSize = size.toFloat(); setTextColor(color); typeface = Typeface.create(family, Typeface.NORMAL)
            includeFontPadding = true; p.addView(this)
        }
    fun tag(p: LinearLayout, s: String) = text(p,s,11,soft,"monospace").apply { letterSpacing=.09f }
    fun title(p: LinearLayout, s: String, size: Int = 32) = text(p,s,size,white,"sans-serif-medium").apply {
        letterSpacing=-.035f; isAccessibilityHeading=true
    }
    fun button(p: LinearLayout, s: String, filled: Boolean = false, enabled: Boolean = true,
               link: Boolean = false, weight: Boolean = false, onClick: () -> Unit): Button = Button(context).apply {
        isAllCaps=false; text=if(link) "$s  ↗" else s; textSize=15f; typeface=Typeface.create("sans-serif-medium",Typeface.NORMAL)
        if(link) paintFlags=paintFlags or Paint.UNDERLINE_TEXT_FLAG
        val fill = if(filled) white else ground
        val states = StateListDrawable().apply {
            addState(intArrayOf(-android.R.attr.state_enabled), shape(panel,line))
            addState(intArrayOf(android.R.attr.state_focused), shape(if(filled) soft else panel,white))
            addState(intArrayOf(), shape(fill,if(filled) white else outline))
        }
        background=RippleDrawable(ColorStateList.valueOf(if(filled) 0x50808080 else 0x55AAAAAA),states,null)
        setTextColor(ColorStateList(arrayOf(intArrayOf(-android.R.attr.state_enabled),intArrayOf()),intArrayOf(soft,if(filled) ground else white)))
        minWidth=0; minimumWidth=0; minHeight=dp(48); minimumHeight=dp(48); pad(this,10,9)
        gravity=Gravity.CENTER; isEnabled=enabled; setOnClickListener { onClick() }
        if(link) contentDescription="$s, opens in browser"
        p.addView(this, if(weight) LinearLayout.LayoutParams(0,WRAP_CONTENT,1f) else LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT))
    }
    fun entrance(v: View) {
        v.animate().cancel()
        if(!ValueAnimator.areAnimatorsEnabled()){v.alpha=1f;v.translationY=0f;return}
        v.alpha=.72f; v.translationY=dp(5).toFloat(); v.animate().alpha(1f).translationY(0f).setDuration(165).start()
    }
}
