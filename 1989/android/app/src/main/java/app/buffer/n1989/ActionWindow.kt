package app.buffer.n1989

import android.app.Dialog
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.view.Gravity
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.Window
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.ScrollView

/** A real, dismissible dialog with a caption bar like the file board, not a simulated browser window. */
internal class ActionWindow(private val ui: ForumUi, private val title: String, private val description: String) {
    private data class Choice(val text: String, val icon: Int, val click: () -> Unit)
    private val choices = mutableListOf<Choice>()
    fun option(text: String, icon: Int, click: () -> Unit): ActionWindow { choices += Choice(text, icon, click); return this }
    fun show() {
        val dialog = Dialog(ui.ctx)
        dialog.requestWindowFeature(Window.FEATURE_NO_TITLE); dialog.setCancelable(true); dialog.setCanceledOnTouchOutside(true)
        val root = ui.col(); val win = ui.section(root, title); val body = win.content
        val scroll = ScrollView(ui.ctx); val actions = ui.col(); ui.pad(actions, 12, 12)
        scroll.addView(actions); body.addView(scroll, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT, 1f))
        if (description.isNotBlank()) { ui.body(actions, description); ui.gap(actions, 9) }
        choices.forEach { c ->
            ui.button(actions, c.text, iconRes = c.icon, left = true) { dialog.dismiss(); c.click() }
            ui.gap(actions, 4)
        }
        val footer = ui.row().apply { gravity = Gravity.END; background = ui.silver(); ui.pad(this, 8, 5) }
        ui.rule(body); body.addView(footer); ui.button(footer, "Cancel", compact = true) { dialog.dismiss() }
        dialog.setContentView(root)
        val w = dialog.window!!; w.setBackgroundDrawable(ColorDrawable(Color.TRANSPARENT)); w.setGravity(Gravity.CENTER)
        w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND)
        w.attributes = w.attributes.apply { dimAmount = .48f; windowAnimations = if (Motion.allowed()) R.style.ForumWindowMotion else 0 }
        dialog.show()
        w.setLayout(minOf(ui.ctx.resources.displayMetrics.widthPixels - ui.dp(30), ui.dp(440)), WRAP_CONTENT)
    }
}
