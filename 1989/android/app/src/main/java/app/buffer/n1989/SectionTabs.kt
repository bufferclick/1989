package app.buffer.n1989

import android.animation.ValueAnimator
import android.graphics.Canvas
import android.graphics.Paint
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import kotlin.math.roundToInt

internal enum class Page(val label: String) { LIBRARY("Library"), SETUP("Setup"), LINKS("Links") }

/** Material tab strip. The selected rule slides without introducing a measured child. */
internal class SectionTabs(private val ui: DeskUi, selected: Page, choose: (Page) -> Unit) : LinearLayout(ui.ctx) {
    private val pen = Paint().apply { color = DeskUi.marker }
    private var current = selected
    private var offset = 0f
    private var previousWidth = -1
    private var glide: ValueAnimator? = null

    init {
        setBackgroundColor(DeskUi.black); elevation = ui.dp(3).toFloat()
        for (page in Page.values()) {
            val tab = Button(context).apply {
                text = page.label; isAllCaps = true; letterSpacing = .055f; stateListAnimator = null; typeface = ui.bold; textSize = 14f
                minWidth = 0; minimumWidth = 0; minHeight = ui.dp(48); minimumHeight = minHeight
                includeFontPadding = false; gravity = Gravity.CENTER; ui.pad(this, 3, 6)
                contentDescription = "${page.label} tab"; setOnClickListener { choose(page) }; Motion.press(this)
            }
            addView(tab, ui.stretch())
        }
        select(selected, false)
    }
    fun select(next: Page, animate: Boolean) {
        current = next
        for (page in Page.values()) {
            val tab = getChildAt(page.ordinal) as Button
            tab.isSelected = page == next
            tab.background = ui.face(DeskUi.black, dark = true)
            tab.setTextColor(if (page == next) DeskUi.white else 0xFFBCC7C8.toInt())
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
