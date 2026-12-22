package app.buffer.n1989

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
import kotlin.math.roundToInt

/** A download board, not a dashboard. Only the chrome gets a bevel; files sit on plain rows. */
internal class ForumUi(val ctx: Context) {
    companion object {
        val black = Color.rgb(22, 22, 22)
        val ink = Color.rgb(35, 35, 35)
        val muted = Color.rgb(86, 86, 86)
        val frame = Color.rgb(114, 114, 114)
        val hair = Color.rgb(192, 192, 192)
        val page = Color.rgb(225, 225, 225)
        val stripe = Color.rgb(237, 237, 237)
        val paper = Color.rgb(251, 251, 251)
        val white = Color.WHITE
        val clear = Color.TRANSPARENT
    }

    val normal = Typeface.create("sans-serif", Typeface.NORMAL)
    val bold = Typeface.create("sans-serif", Typeface.BOLD)
    fun dp(n: Int) = (n * ctx.resources.displayMetrics.density).roundToInt()
    fun col() = LinearLayout(ctx).apply { orientation = LinearLayout.VERTICAL }
    fun row() = LinearLayout(ctx).apply { gravity = Gravity.CENTER_VERTICAL }
    fun stretch() = LinearLayout.LayoutParams(0, WRAP_CONTENT, 1f)
    fun pad(v: View, x: Int, top: Int, bottom: Int = top) = v.setPadding(dp(x), dp(top), dp(x), dp(bottom))
    fun gap(p: LinearLayout, n: Int) {
        val across = p.orientation == LinearLayout.HORIZONTAL
        p.addView(View(ctx), if (across) dp(n) else 1, if (across) 1 else dp(n))
    }
    fun rule(p: LinearLayout, color: Int = hair) {
        p.addView(View(ctx).apply { setBackgroundColor(color) }, MATCH_PARENT, dp(1))
    }
    fun bevel(top: Int, bottom: Int, stroke: Int = clear) = GradientDrawable(
        GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(top, bottom)
    ).apply { if (stroke != clear) setStroke(dp(1), stroke) }
    fun charcoal() = bevel(Color.rgb(72, 72, 72), black)
    fun silver() = bevel(paper, Color.rgb(207, 207, 207))
    fun face(dark: Boolean = false): Drawable {
        val states = StateListDrawable().apply {
            addState(intArrayOf(-android.R.attr.state_enabled), bevel(stripe, page, hair))
            addState(intArrayOf(android.R.attr.state_pressed), bevel(hair, if (dark) ink else stripe, frame))
            addState(intArrayOf(android.R.attr.state_focused), bevel(if (dark) muted else white, if (dark) black else page, if (dark) white else black))
            addState(intArrayOf(), if (dark) bevel(muted, ink, black) else bevel(white, Color.rgb(209, 209, 209), frame))
        }
        return RippleDrawable(ColorStateList.valueOf(if (dark) 0x44FFFFFF else 0x22000000), states, null)
    }
    fun text(s: String, sp: Int, color: Int = ink, font: Typeface = normal) = TextView(ctx).apply {
        text = s
        textSize = sp.toFloat()
        setTextColor(color)
        typeface = font
        includeFontPadding = false
        gravity = Gravity.CENTER_VERTICAL
    }
    fun body(p: LinearLayout, s: String, sp: Int = 14, color: Int = muted) = text(s, sp, color).also {
        it.setLineSpacing(dp(2).toFloat(), 1f)
        p.addView(it)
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
        val fg = if (!enabled) muted else if (primary) white else ink
        val b = Button(ctx).apply {
            isAllCaps = false; text = s; textSize = if (compact) 13f else 14f; typeface = bold
            setTextColor(fg); includeFontPadding = false
            minWidth = 0; minimumWidth = 0; minHeight = dp(48); minimumHeight = minHeight
            gravity = if (left) Gravity.START or Gravity.CENTER_VERTICAL else Gravity.CENTER
            background = face(primary); pad(this, if (compact) 8 else 11, 7)
            if (iconRes != 0) { setCompoundDrawablesRelative(icon(iconRes, 17, fg), null, null, null); compoundDrawablePadding = dp(6) }
            if (link) { paintFlags = paintFlags or Paint.UNDERLINE_TEXT_FLAG; contentDescription = "$s, opens in browser" }
            isEnabled = enabled; setOnClickListener { onClick() }; Motion.press(this)
        }
        p.addView(b, if (weight) stretch() else LinearLayout.LayoutParams(if (compact) WRAP_CONTENT else MATCH_PARENT, WRAP_CONTENT))
        return b
    }
    data class Section(val outer: LinearLayout, val content: LinearLayout, val aside: TextView)
    fun section(p: LinearLayout, title: String): Section {
        val outer = col().apply { setBackgroundColor(frame); setPadding(dp(1), dp(1), dp(1), dp(1)) }
        p.addView(outer); rule(outer, hair)
        val bar = row().apply { background = charcoal(); pad(this, 9, 6) }; outer.addView(bar)
        bar.addView(text(title, 15, white, bold).apply { isAccessibilityHeading = true }, stretch())
        val aside = text("", 12, stripe); bar.addView(aside)
        val content = col().apply { setBackgroundColor(paper) }; outer.addView(content)
        return Section(outer, content, aside)
    }
    fun entry(p: LinearLayout, label: String, hint: String, res: Int, external: Boolean = false, onClick: () -> Unit): View {
        val r = object : LinearLayout(ctx) {
            override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo) {
                super.onInitializeAccessibilityNodeInfo(info); info.className = Button::class.java.name
            }
        }
        r.gravity = Gravity.CENTER_VERTICAL; pad(r, 11, 10); r.minimumHeight = dp(53)
        val fill = if (p.childCount % 4 == 0) paper else stripe
        r.background = RippleDrawable(ColorStateList.valueOf(0x25000000), bevel(fill, fill), null)
        r.addView(glyph(res, muted), dp(22), dp(22)); gap(r, 10)
        val copy = col(); r.addView(copy, stretch())
        copy.addView(text(label, 15, ink, bold).apply { paintFlags = paintFlags or Paint.UNDERLINE_TEXT_FLAG })
        gap(copy, 3); body(copy, hint, 13); gap(r, 7)
        r.addView(glyph(if (external) R.drawable.ic_north_east else R.drawable.ic_arrow_forward, muted), dp(15), dp(15))
        for (i in 0 until r.childCount) r.getChildAt(i).importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        r.importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_YES
        r.contentDescription = if (external) "$label, opens in browser" else label
        r.isFocusable = true; r.setOnClickListener { onClick() }; Motion.press(r); p.addView(r); rule(p)
        return r
    }
}
