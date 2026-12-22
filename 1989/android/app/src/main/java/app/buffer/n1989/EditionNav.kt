package app.buffer.n1989

import android.animation.ValueAnimator
import android.graphics.Canvas
import android.view.Gravity
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import kotlin.math.roundToInt

internal enum class Page(val label: String, val icon: Int) {
    LIBRARY("Library", R.drawable.ic_layers),
    SETUP("Setup", R.drawable.ic_tune),
    LINKS("Links", R.drawable.ic_link)
}

/** Only the actual tabs participate in measurement. The pill is paint, not a MATCH_PARENT child
 * of a WRAP_CONTENT dock: such a child can consume the scroll viewport on shorter windows. */
internal class EditionNav(
    private val ui: EditionUi,
    selected: Page,
    private val choose: (Page) -> Unit
) : FrameLayout(ui.ctx) {
    private val tabs = ui.row()
    private val plate = ui.shape(EditionUi.paper, r = 14)
    private var current = selected
    private var offset = 0f
    private var glide: ValueAnimator? = null

    init {
        background = ui.shape(EditionUi.panel, EditionUi.line, 18)
        setPadding(ui.dp(4), ui.dp(4), ui.dp(4), ui.dp(4))
        for (page in Page.values()) {
            val button = Button(context).apply {
                isAllCaps = false
                text = page.label
                textSize = 13f
                typeface = ui.medium
                includeFontPadding = false
                minWidth = 0
                minimumWidth = 0
                minHeight = ui.dp(51)
                minimumHeight = minHeight
                gravity = Gravity.CENTER
                ui.pad(this, 3, 5)
                ui.surface(this, EditionUi.zero, r = 14)
                contentDescription = "${page.label} tab"
                compoundDrawablePadding = ui.dp(1)
                setOnClickListener { choose(page) }
                Motion.press(this)
            }
            tabs.addView(button, LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f))
        }
        addView(tabs, LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT))
        select(selected, false)
    }

    override fun onLayout(changed: Boolean, l: Int, t: Int, r: Int, b: Int) {
        super.onLayout(changed, l, t, r, b)
        if (changed) {
            glide?.cancel()
            offset = tabs.getChildAt(current.ordinal).left.toFloat()
        }
    }

    override fun dispatchDraw(canvas: Canvas) {
        val x = tabs.left + offset.roundToInt()
        plate.setBounds(x, tabs.top, x + tabs.getChildAt(current.ordinal).width, tabs.bottom)
        plate.draw(canvas)
        super.dispatchDraw(canvas)
    }

    fun select(next: Page, animate: Boolean) {
        current = next
        for (page in Page.values()) {
            val button = tabs.getChildAt(page.ordinal) as Button
            val foreground = if (page == next) EditionUi.ink else EditionUi.ash
            button.setCompoundDrawables(null, ui.icon(page.icon, 18, foreground), null, null)
            button.setTextColor(foreground)
            button.isSelected = page == next
        }
        glide?.cancel()
        val x = tabs.getChildAt(next.ordinal).left.toFloat()
        if (animate && isLaidOut && Motion.allowed()) {
            glide = ValueAnimator.ofFloat(offset, x).apply {
                interpolator = Motion.ease
                duration = 310
                addUpdateListener { offset = it.animatedValue as Float; invalidate() }
                start()
            }
        } else {
            offset = x
            invalidate()
        }
    }

    override fun onDetachedFromWindow() {
        glide?.cancel()
        super.onDetachedFromWindow()
    }
}
