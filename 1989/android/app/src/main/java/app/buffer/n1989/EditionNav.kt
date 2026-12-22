package app.buffer.n1989

import android.animation.ValueAnimator
import android.graphics.Canvas
import android.graphics.Color
import android.view.Gravity
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import kotlin.math.abs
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
    private var lastDirection = -1
    private val colors = IntArray(Page.values().size)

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
                setCompoundDrawables(null, ui.icon(page.icon, 18, EditionUi.ash), null, null)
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
        val oldWidth = tabs.width
        super.onLayout(changed, l, t, r, b)
        // The action shelf above us can collapse. A new top coordinate must not cancel a tab glide.
        if (tabs.width != oldWidth || lastDirection != layoutDirection) {
            lastDirection = layoutDirection
            glide?.cancel()
            moveTo(tabs.getChildAt(current.ordinal).left.toFloat())
        }
    }

    override fun dispatchDraw(canvas: Canvas) {
        val x = tabs.left + offset.roundToInt()
        plate.setBounds(x, tabs.top, x + tabs.getChildAt(current.ordinal).width, tabs.bottom)
        plate.draw(canvas)
        super.dispatchDraw(canvas)
    }

    private fun moveTo(x: Float) {
        offset = x
        for (page in Page.values()) {
            val button = tabs.getChildAt(page.ordinal) as Button
            val overlap = if (button.width == 0) {
                if (page == current) 1f else 0f
            } else (1f - abs(x - button.left) / button.width).coerceIn(0f, 1f)
            val tone = (Color.red(EditionUi.ash) * (1f - overlap) + Color.red(EditionUi.ink) * overlap).roundToInt()
            val color = Color.rgb(tone, tone, tone)
            if (color != colors[page.ordinal]) {
                button.setTextColor(color)
                button.compoundDrawables[1]?.setTint(color)
                colors[page.ordinal] = color
            }
        }
        invalidate()
    }

    fun select(next: Page, animate: Boolean) {
        current = next
        for (page in Page.values()) tabs.getChildAt(page.ordinal).isSelected = page == next
        glide?.cancel()
        val x = tabs.getChildAt(next.ordinal).left.toFloat()
        if (animate && isLaidOut && Motion.allowed()) {
            glide = ValueAnimator.ofFloat(offset, x).apply {
                interpolator = Motion.ease
                duration = 310
                addUpdateListener { moveTo(it.animatedValue as Float) }
                start()
            }
        } else {
            moveTo(x)
        }
    }

    override fun onDetachedFromWindow() {
        glide?.cancel()
        super.onDetachedFromWindow()
    }
}
