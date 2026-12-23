package app.buffer.n1989.fileslab

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.provider.DocumentsContract
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.widget.*
import app.buffer.n1989.Library
import app.buffer.n1989.PackageFormat
import java.io.File
import java.util.concurrent.Executors

class DeskActivity : Activity() {
    companion object { private const val PICK = 1; private val worker = Executors.newSingleThreadExecutor() }
    private var busy = false
    private var note = ""
    private lateinit var body: LinearLayout
    private lateinit var scroll: ScrollView
    private fun dp(n: Int) = (resources.displayMetrics.density * n + .5f).toInt()
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        scroll = ScrollView(this); body = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(18), dp(16), dp(18), dp(20)) }
        scroll.addView(body); setContentView(scroll)
    }
    override fun onResume() { super.onResume(); draw() }
    private fun text(s: String, size: Int, bold: Boolean = false) { body.addView(TextView(this).apply {
        text = s; textSize = size.toFloat(); setTextColor(Color.rgb(30,32,36)); if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
        setPadding(0, dp(4), 0, dp(4))
    }) }
    private fun button(s: String, action: () -> Unit) { body.addView(Button(this).apply {
        text = s; isAllCaps = false; isEnabled = !busy; setOnClickListener { action() }
    }, MATCH_PARENT, -2) }
    private fun draw() {
        body.removeAllViews(); val lib = Library(this)
        text("1989 File Desk", 26, true); text("Picker lab · not a game update", 14)
        text("Only the file you offer appears in Android Files. A game must have its own compatible importer.", 15)
        button("Import .roto") {
            val i = Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                .putExtra(Intent.EXTRA_LOCAL_ONLY, true).putExtra(DocumentsContract.EXTRA_INITIAL_URI,
                    Uri.parse("content://com.android.externalstorage.documents/document/primary%3ADownload"))
            try { startActivityForResult(i, PICK) } catch (_: android.content.ActivityNotFoundException) { note = "No Android file picker available."; draw() }
        }
        text("Active file", 18, true)
        val current = Offer.current(this)
        if (current == null) text("Nothing offered", 16) else {
            text("Offered: ${current.name}", 16, true); text("${current.owner} · ${current.size} bytes · ${current.opens} read opens (not proof of display)", 14)
            button("Stop offering") { Offer.stop(this); note = "Old link retired."; draw() }
        }
        for (path in Offer.types.keys) if (lib.winningId(path) != null && current?.path != path) {
            button("Offer ${path.substringAfterLast('/')}") { Offer.start(this, path); note = "Pick the file inside a compatible app."; draw() }
        }
        if (note.isNotEmpty()) text(note, 14)
        text("Library", 18, true)
        if (lib.items().isEmpty()) text("No packs imported", 16)
        for ((index, item) in lib.items().withIndex()) {
            val title = item.manifest.getString("title"); text("${index + 1}. $title", 16, true)
            fun edit(op: String) { synchronized(Library.lock) { Offer.stop(this); lib.edit(item.id, op) }; note = "Stack changed. Old links retired."; draw() }
            button((if (item.on) "Disable " else "Enable ") + title) { edit("toggle") }
            if (index > 0) button("Move $title up") { edit("up") }
            button("Remove $title") { android.app.AlertDialog.Builder(this).setMessage("Remove the imported copy? Your original file stays in Files.")
                .setNegativeButton("Cancel", null).setPositiveButton("Remove") { _, _ -> edit("remove") }.show() }
        }
    }
    @Deprecated("Activity result")
    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        super.onActivityResult(request, result, data); if (request != PICK) return
        val u = data?.data
        if (result != RESULT_OK || u == null) { note = "Import cancelled."; draw(); return }
        if (u.scheme != "content" || u.authority == Offer.AUTH) { note = "Choose an external .roto document."; draw(); return }
        busy = true; note = "Checking pack…"; draw(); val app: Context = applicationContext
        worker.execute {
            val message = runCatching {
                val tmp = File.createTempFile("pack-", ".roto", app.cacheDir)
                try {
                    app.contentResolver.openInputStream(u)!!.use { input -> tmp.outputStream().use { PackageFormat.transfer(input, it, PackageFormat.MAX_ARCHIVE) } }
                    synchronized(Library.lock) { val title = Library(app).install(tmp); Offer.stop(app); "Imported: $title" }
                } finally { tmp.delete() }
            }.getOrElse { "Pack not imported. Check its format, size or duplicate ID." }
            runOnUiThread { if (!isFinishing && !isDestroyed) { busy = false; note = message; draw() } }
        }
    }
}
