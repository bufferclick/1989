package app.buffer.n1989

import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.ViewTreeObserver
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

internal data class HostState(val pkg: String?, val matches: List<String>, val supports: Boolean = false)

/** Keep file rows keyed by package id; reordering a file moves its existing row. */
internal class StackPage(
    private val ui: ForumUi, root: LinearLayout, setup: () -> Unit,
    installGame: () -> Unit, private val manage: (String) -> Unit
) {
    private val table = ui.section(root, "Overlay stack")
    private val rows = ui.col()
    private val summary = ui.text("", 12, ForumUi.muted)
    private val status = ui.text("", 14, ForumUi.muted)
    private val missing = ui.col()
    private val hostButton: Button
    private val game: ForumUi.Section
    private val tips: ForumUi.Section
    private data class Row(
        val view: LinearLayout, val rank: TextView, val name: TextView,
        val by: TextView, val action: Button, var enabled: Boolean? = null
    )
    private val holders = mutableMapOf<String, Row>()
    private var previousOrder = emptyList<String>()
    private var empty: View? = null
    private var revision = 0
    val entranceTargets get() = listOf(table.outer, game.outer, tips.outer)

    init {
        val columns = ui.row().apply { background = ui.silver(); ui.pad(this, 8, 5) }
        table.content.addView(columns)
        columns.addView(ui.text("#", 12, ForumUi.muted, ui.bold), ui.dp(31), WRAP_CONTENT)
        columns.addView(ui.text("File / author", 12, ForumUi.ink, ui.bold), ui.stretch())
        columns.addView(ui.text("Options", 12, ForumUi.muted))
        ui.rule(table.content); table.content.addView(rows)
        ui.pad(summary, 8, 5); summary.setBackgroundColor(ForumUi.stripe); table.content.addView(summary)

        ui.gap(root, 12); game = ui.section(root, "Game installation")
        val host = ui.row(); ui.pad(host, 9, 7); game.content.addView(host)
        host.addView(ui.glyph(R.drawable.ic_sports_esports, ForumUi.muted), ui.dp(25), ui.dp(25)); ui.gap(host, 9)
        val desc = ui.col(); host.addView(desc, ui.stretch()); desc.addView(ui.text("Granny: Legacy", 16, ForumUi.ink, ui.bold))
        ui.gap(desc, 3); desc.addView(status); ui.gap(host, 6)
        hostButton = ui.button(host, "Set up", compact = true, onClick = setup)
        game.content.addView(missing); ui.rule(missing); val install = ui.col(); ui.pad(install, 9, 8); missing.addView(install)
        ui.body(install, "granny legacy isn't installed, please install it at:"); ui.gap(install, 6)
        ui.button(install, "Granny: Legacy", primary = true, link = true, iconRes = R.drawable.ic_file_download, left = true, onClick = installGame)

        ui.gap(root, 12); tips = ui.section(root, "Using the library")
        val help = ui.col(); ui.pad(help, 10, 9); tips.content.addView(help)
        ui.body(help, "Import one or more .roto files from Android Files. Use Edit beside a file to change its priority or turn it off.", 14, ForumUi.ink)
    }

    fun bind(host: HostState, items: List<Library.Item>, busy: Boolean, animate: Boolean) {
        table.aside.text = if (items.size == 1) "1 file" else "${items.size} files"
        summary.text = "${items.count { it.on }} enabled. First file takes priority."
        status.text = when {
            host.pkg != null && host.supports -> "Paired · ROTO API 1"
            host.pkg != null -> "Paired · local stack only"
            host.matches.isNotEmpty() -> "Found. Confirm in Setup."
            else -> "Not paired"
        }
        hostButton.text = if (host.pkg == null) "Set up" else "Setup"
        missing.visibility = if (host.pkg == null && host.matches.isEmpty()) View.VISIBLE else View.GONE
        syncRows(items, busy, animate)
    }

    private fun emptyView(): View = ui.col().apply {
        ui.pad(this, 10, 15); addView(ui.text("No overlays yet", 16, ForumUi.ink, ui.bold))
        ui.gap(this, 4); ui.body(this, "Files you import will be listed here."); ui.gap(this, 9); ui.rule(this)
    }

    private fun makeRow(id: String): Row {
        val outer = ui.col(); val row = ui.row(); ui.pad(row, 8, 6); outer.addView(row)
        val rank = ui.text("", 14, ForumUi.muted); row.addView(rank, ui.dp(31), WRAP_CONTENT)
        val labels = ui.col(); row.addView(labels, ui.stretch())
        val name = ui.text("", 16, ForumUi.ink, ui.bold); labels.addView(name); ui.gap(labels, 3)
        val by = ui.text("", 13, ForumUi.muted); labels.addView(by); ui.gap(row, 6)
        val edit = ui.button(row, "Edit", compact = true) { manage(id) }
        edit.minimumWidth = ui.dp(48); edit.tooltipText = "Manage overlay"; ui.rule(outer)
        return Row(outer, rank, name, by, edit)
    }

    private fun syncRows(items: List<Library.Item>, busy: Boolean, animate: Boolean) {
        val ids = items.map { it.id }; val changed = ids != previousOrder
        val token = if (changed) ++revision else revision
        val motion = changed && animate && rows.isLaidOut && Motion.allowed()
        val old = if (motion) holders.mapValues { (_, r) -> (r.view.top + r.view.translationY).toInt() } else emptyMap()
        val removed = holders.keys.filterNot { it in ids }
        if (motion) Motion.hideRemoved(rows, removed.mapNotNull { holders[it]?.view } + listOfNotNull(empty.takeIf { ids.isNotEmpty() }))
        removed.forEach { holders.remove(it)?.let { holder -> rows.removeView(holder.view) } }
        if (ids.isEmpty()) {
            if (empty == null) empty = emptyView().also { rows.addView(it); if (motion) Motion.enter(it, ui.dp(6).toFloat()) }
        } else {
            empty?.let(rows::removeView); empty = null
            val added = mutableSetOf<String>()
            items.forEachIndexed { index, item ->
                val h = holders.getOrPut(item.id) { added += item.id; makeRow(item.id) }
                if (rows.indexOfChild(h.view) != index) {
                    (h.view.parent as? LinearLayout)?.removeView(h.view); rows.addView(h.view, index)
                }
                h.view.setBackgroundColor(if (index % 2 == 0) ForumUi.paper else ForumUi.stripe)
                h.rank.text = (index + 1).toString(); h.name.text = item.manifest.getString("title")
                val author = item.manifest.getString("creator"); val ver = item.manifest.getString("version")
                h.by.text = "$author · v$ver · ${if (item.on) "Enabled" else "Disabled"}"
                h.action.isEnabled = !busy; h.action.contentDescription = "Manage overlay, ${h.name.text}"
                if (h.enabled != item.on) {
                    h.enabled = item.on; val opacity = if (item.on) 1f else .73f
                    h.name.animate().cancel()
                    if (animate && Motion.allowed()) h.name.animate().alpha(opacity).setDuration(160).start() else h.name.alpha = opacity
                }
            }
            if (motion) rows.viewTreeObserver.addOnPreDrawListener(object : ViewTreeObserver.OnPreDrawListener {
                override fun onPreDraw(): Boolean {
                    if (rows.viewTreeObserver.isAlive) rows.viewTreeObserver.removeOnPreDrawListener(this)
                    if (revision == token) ids.forEach { id ->
                        val v = holders[id]?.view ?: return@forEach
                        if (id in added) Motion.enter(v, ui.dp(12).toFloat())
                        else old[id]?.let { Motion.fromPreviousPosition(v, it - v.top) }
                    }
                    return true
                }
            })
        }
        previousOrder = ids
    }
}
