package app.buffer.n1989

import android.animation.ValueAnimator
import android.graphics.Canvas
import android.graphics.Paint
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import kotlin.math.roundToInt

internal enum class Page(val label: String) { LIBRARY("Library"), SETUP("Setup"), LINKS("Links") }

/** Three joined forum tabs. The selected rule slides without introducing a measured child. */
internal class ForumNav(private val ui: ForumUi, selected: Page, choose: (Page) -> Unit) : LinearLayout(ui.ctx) {
    private val pen = Paint().apply { color = ForumUi.black }
    private var current = selected
    private var offset = 0f
    private var previousWidth = -1
    private var glide: ValueAnimator? = null

    init {
        setBackgroundColor(ForumUi.frame)
        val px = ui.dp(1); setPadding(px, px, 0, px)
        for (page in Page.values()) {
            val tab = Button(context).apply {
                isAllCaps = false; text = page.label; typeface = ui.bold; textSize = 14f
                minWidth = 0; minimumWidth = 0; minHeight = ui.dp(48); minimumHeight = minHeight
                includeFontPadding = false; gravity = Gravity.CENTER; ui.pad(this, 3, 6)
                contentDescription = "${page.label} tab"; setOnClickListener { choose(page) }; Motion.press(this)
            }
            addView(tab, ui.stretch().apply { marginEnd = px })
        }
        select(selected, false)
    }
    fun select(next: Page, animate: Boolean) {
        current = next
        for (page in Page.values()) {
            val tab = getChildAt(page.ordinal) as Button
            tab.isSelected = page == next
            tab.background = ui.face(dark = page != next)
            tab.setTextColor(if (page == next) ForumUi.ink else ForumUi.white)
        }
        glide?.cancel()
        val x = getChildAt(next.ordinal).left.toFloat()
        if (animate && isLaidOut && Motion.allowed()) {
            glide = ValueAnimator.ofFloat(offset, x).apply {
                duration = 240; interpolator = Motion.ease
                addUpdateListener { offset = it.animatedValue as Float; invalidate() }; start()
            }
        } else { offset = x; invalidate() }
    }
    override fun onLayout(changed: Boolean, l: Int, t: Int, r: Int, b: Int) {
        super.onLayout(changed, l, t, r, b)
        if (previousWidth != width) { previousWidth = width; glide?.cancel(); offset = getChildAt(current.ordinal).left.toFloat() }
    }
    override fun dispatchDraw(canvas: Canvas) {
        super.dispatchDraw(canvas)
        val x = offset.roundToInt().toFloat(); val tab = getChildAt(current.ordinal)
        canvas.drawRect(x, (tab.bottom - ui.dp(3)).toFloat(), x + tab.width, tab.bottom.toFloat(), pen)
    }
    override fun onDetachedFromWindow() { glide?.cancel(); super.onDetachedFromWindow() }
}
