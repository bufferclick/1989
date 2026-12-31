package app.buffer.n1989

import android.content.Context
import android.content.res.ColorStateList
import android.graphics.Typeface
import android.graphics.drawable.Drawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.*
import kotlin.math.roundToInt

/** Shared 2016-style Material chrome: black toolbar and actions, white paper, neutral rules. */
internal class DeskUi(val ctx: Context) {
    val black = ctx.getColor(R.color.desk_black)
    val ink = ctx.getColor(R.color.desk_ink)
    val muted = ctx.getColor(R.color.desk_muted)
    val onDarkSecondary = ctx.getColor(R.color.desk_on_dark_secondary)
    val hair = ctx.getColor(R.color.desk_rule)
    private val secondary = ctx.getColor(R.color.desk_surface_secondary)
    val pageColor = ctx.getColor(R.color.desk_page)
    val white = ctx.getColor(R.color.desk_white)
    val normal = Typeface.create("sans-serif", Typeface.NORMAL)
    val bold = Typeface.create("sans-serif-medium", Typeface.NORMAL)
    fun dp(n: Int) = (n * ctx.resources.displayMetrics.density).roundToInt()
    fun col() = LinearLayout(ctx).apply { orientation = LinearLayout.VERTICAL }
    fun row() = LinearLayout(ctx).apply { gravity = Gravity.CENTER_VERTICAL }
    fun stretch() = LinearLayout.LayoutParams(0, WRAP_CONTENT, 1f)
    fun pad(v: View, x: Int, top: Int, bottom: Int = top) = v.setPadding(dp(x), dp(top), dp(x), dp(bottom))
    fun gap(p: LinearLayout, n: Int) {
        val across = p.orientation == LinearLayout.HORIZONTAL
        p.addView(View(ctx), if (across) dp(n) else 1, if (across) 1 else dp(n))
    }
    fun rule(p: LinearLayout) { p.addView(View(ctx).apply { setBackgroundColor(hair) }, MATCH_PARENT, dp(1)) }
    fun shape(color: Int, radius: Int = 0) = GradientDrawable().apply { setColor(color); cornerRadius = dp(radius).toFloat() }
    fun face(bg: Int, dark: Boolean = false): Drawable = RippleDrawable(
        ColorStateList.valueOf(ctx.getColor(if (dark) R.color.desk_ripple_on_dark else R.color.desk_ripple_on_light)), shape(bg, 2), null)
    fun text(s: String, sp: Int, color: Int = ink, font: Typeface = normal) = TextView(ctx).apply {
        text = s; textSize = sp.toFloat(); setTextColor(color); typeface = font; includeFontPadding = false; gravity = Gravity.CENTER_VERTICAL
    }
    fun body(p: LinearLayout, s: String, sp: Int = 14, color: Int = muted) = text(s, sp, color).also {
        it.setLineSpacing(dp(2).toFloat(), 1f); p.addView(it)
    }
    fun icon(res: Int, size: Int, color: Int): Drawable = ctx.getDrawable(res)!!.mutate().apply {
        setTint(color); setBounds(0, 0, dp(size), dp(size))
    }
    fun glyph(res: Int, color: Int) = ImageView(ctx).apply {
        setImageResource(res); setColorFilter(color); scaleType = ImageView.ScaleType.FIT_CENTER
        importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO
    }
    fun button(p: LinearLayout, s: String, primary: Boolean = false, link: Boolean = false,
               enabled: Boolean = true, iconRes: Int = 0, weight: Boolean = false,
               left: Boolean = false, compact: Boolean = false, onClick: () -> Unit): Button {
        val fg = if (!enabled) muted else if (primary) white else black
        val b = Button(ctx).apply {
            isAllCaps = false; text = s; textSize = if (compact) 14f else 15f; typeface = bold
            setTextColor(fg); includeFontPadding = false; stateListAnimator = null
            minWidth = 0; minimumWidth = 0; minHeight = dp(48); minimumHeight = minHeight
            gravity = if (left) Gravity.START or Gravity.CENTER_VERTICAL else Gravity.CENTER
            background = face(if (!enabled) hair else if (primary) black else secondary, dark = primary); pad(this, if (compact) 8 else 14, 8)
            if (iconRes != 0) { setCompoundDrawablesRelative(icon(iconRes, 20, fg), null, null, null); compoundDrawablePadding = dp(8) }
            if (link) contentDescription = "$s, opens in browser"
            isEnabled = enabled; setOnClickListener { onClick() }; Motion.press(this)
        }
        p.addView(b, if (weight) stretch() else LinearLayout.LayoutParams(if (compact) WRAP_CONTENT else MATCH_PARENT, WRAP_CONTENT)); return b
    }
    data class Section(val outer: LinearLayout, val content: LinearLayout, val aside: TextView)
    fun section(p: LinearLayout, title: String): Section {
        val outer = col().apply { background = shape(white, 2); elevation = dp(1).toFloat() }; p.addView(outer)
        val bar = row().apply { pad(this, 16, 13, 10) }; outer.addView(bar)
        bar.addView(text(title, 18, ink, bold).apply { androidx.core.view.ViewCompat.setAccessibilityHeading(this,true) }, stretch())
        val aside = text("", 12, muted); bar.addView(aside); rule(outer)
        val content = col(); outer.addView(content); return Section(outer, content, aside)
    }
    fun entry(p: LinearLayout, label: String, hint: String, res: Int, external: Boolean = false, onClick: () -> Unit): View {
        val r = object : LinearLayout(ctx) {
            override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo) {
                super.onInitializeAccessibilityNodeInfo(info); info.className = Button::class.java.name
            }
        }
        r.gravity = Gravity.CENTER_VERTICAL; pad(r, 16, 13); r.minimumHeight = dp(64); r.background = face(white)
        r.addView(glyph(res, black), dp(22), dp(22)); gap(r, 14)
        val copy = col(); r.addView(copy, stretch()); copy.addView(text(label, 16, ink, bold)); gap(copy, 3); body(copy, hint, 14); gap(r, 7)
        r.addView(glyph(if (external) R.drawable.ic_north_east else R.drawable.ic_arrow_forward, muted), dp(16), dp(16))
        for (i in 0 until r.childCount) r.getChildAt(i).importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        r.importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_YES
        r.contentDescription = if (external) "$label, opens in browser" else label
        r.isFocusable = true; r.setOnClickListener { onClick() }; Motion.press(r); p.addView(r); rule(p); return r
    }
}
