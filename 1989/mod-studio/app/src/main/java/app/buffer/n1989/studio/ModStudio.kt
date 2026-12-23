package app.buffer.n1989.studio

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.PopupMenu
import app.buffer.n1989.Library
import app.buffer.n1989.PackageFormat
import app.buffer.n1989.title.*
import org.json.JSONObject
import java.io.File
import java.io.InputStream
import java.util.UUID
import java.util.concurrent.Executors
import java.util.zip.ZipInputStream

class ModStudio : Activity() {
    private val home by lazy { PlayerHome(this) }
    private val prefs by lazy { getSharedPreferences("studio", 0) }
    private val lib by lazy { Library(applicationContext) }
    private val renderer: () -> Unit = { draw() }
    private val uriString get() = prefs.getString("uri", null)

    private class Session {
        val worker = Executors.newSingleThreadExecutor()
        var busy = false; var note = ""; var render: (() -> Unit)? = null
        fun say(message: String = "") { note = message; render?.invoke() }
    }
    companion object {
        private val live = Session()
        private const val SOURCE = 1; private const val MODS = 2; private const val SAVE = 3
    }
    override fun onCreate(saved: Bundle?) { super.onCreate(saved); live.render = renderer; draw() }
    override fun onDestroy() { if (live.render === renderer) live.render = null; super.onDestroy() }

    private fun installed(): File? = runCatching {
        File(packageManager.getApplicationInfo(STOCK, 0).sourceDir).takeIf { it.isFile && it.canRead() }
    }.getOrNull()
    private fun target(s: Stack) = prefs.getString("separate:${s.branding.id}", null) ?: s.branding.id
    private fun stamp(s: Stack) = hash(buildString {
        append(uriString ?: "installed"); append("\n"); append(target(s))
        for ((path, id) in s.winners) {
            val files = s.rows.single { it.id == id }.manifest.getJSONArray("files")
            val row = (0 until files.length()).map { files.getJSONObject(it) }.single { it.getString("path") == path }
            append("\n$path,$id,").append(row.getString("sha256"))
        }
    }.toByteArray())
    private fun ready(s: Stack) = prefs.getString("builtFor", null) == stamp(s) && BuildCopy.output(this).isFile
    private fun draw() {
        if (isDestroyed || isFinishing) return
        val s = Packs.stack(lib)
        val hasInstalled = installed() != null
        val source = when { uriString != null -> "Game APK selected"; hasInstalled -> "Granny found on this phone"; else -> "Original game needed" }
        val next = when {
            live.busy -> Next.WORKING
            uriString == null && !hasInstalled -> Next.CHOOSE_GAME
            ready(s) && prefs.getString("savedFor", null) != stamp(s) -> Next.SAVE
            else -> Next.SIGN
        }
        home.show(s, source, next, live.note, ::addMod, { manage(it, s) }, { menu(it, s) }, ::detail) {
            when (next) { Next.CHOOSE_GAME -> pick(SOURCE); Next.SIGN -> sign(s); Next.SAVE -> savePicker(); Next.WORKING -> Unit }
        }
    }
    private fun detail(message: String) { AlertDialog.Builder(this).setMessage(message).setPositiveButton("OK", null).show() }
    private fun menu(anchor: View, s: Stack) {
        PopupMenu(this, anchor).apply {
            menu.add("Game file").setOnMenuItemClickListener { gameFile(s); true }
            if (ready(s) && prefs.getString("savedFor", null) == stamp(s))
                menu.add("Save another copy").setOnMenuItemClickListener { savePicker(); true }
            menu.add("Help").setOnMenuItemClickListener {
                detail("Add a mod, sign Granny, then save the APK. Open the saved file to install your game copy.\n\nThe signing button counts mods whose settings will be used. Tap a mod to turn it off or change its priority.\n\nKeep the original game and keep 1989 installed. This installation holds the key for updates to its game copies."); true
            }
        }.show()
    }
    private fun gameFile(s: Stack) {
        val original = when { uriString != null -> "Using the APK you chose in Files."; installed() != null -> "Using the installed Granny: Legacy."; else -> "No original APK selected." }
        val dialog = AlertDialog.Builder(this).setTitle("Game file").setMessage("$original\n\nSupported game: Mobile 1.3.3. Your original and its saves stay separate.\n\nGame copy ID: ${target(s)}")
            .setPositiveButton("Choose original APK") { _, _ -> pick(SOURCE) }.setNegativeButton("Close", null)
        if (uriString != null && installed() != null) dialog.setNeutralButton("Use installed game") { _, _ -> remember(null); live.say() }
        dialog.show()
    }

    private fun addMod() {
        AlertDialog.Builder(this).setTitle("Add mod").setItems(arrayOf("Choose .roto files", "Buffer's Speedrun mod", "Legacy: Granny")) { _, i ->
            when (i) {
                0 -> pick(MODS)
                1 -> example("buffer.speedrun", "Buffers-Speedrun.roto")
                2 -> example("buffer.legacy-granny", "Legacy-Granny.roto")
            }
        }.setNegativeButton("Cancel", null).show()
    }
    private fun manage(row: Library.Item, s: Stack) {
        val options = mutableListOf(if (row.on) "Turn off" else "Turn on")
        if (s.rows.first().id != row.id) options.add("Move to first")
        options.add("Mod details"); options.add("Remove mod")
        AlertDialog.Builder(this).setTitle(row.manifest.getString("title")).setItems(options.toTypedArray()) { _, i ->
            when (options[i]) {
                "Remove mod" -> AlertDialog.Builder(this).setMessage("Remove this mod from 1989? Your .roto file stays in Files.")
                    .setPositiveButton("Remove") { _, _ -> lib.edit(row.id, "remove"); live.say() }.setNegativeButton("Cancel", null).show()
                "Move to first" -> { repeat(s.rows.indexOfFirst { it.id == row.id }) { lib.edit(row.id, "up") }; live.say() }
                "Mod details" -> {
                    val files = row.manifest.getJSONArray("files")
                    val lines = (0 until files.length()).map { files.getJSONObject(it).getString("path") }.map { path ->
                        val state = when { !row.on -> "Off"; s.winners[path] == row.id -> "In use"; else -> "Skipped — a higher mod sets this" }
                        "${slots.getValue(path)}: $state"
                    }
                    detail(lines.joinToString("\n") + "\n\nMod ID: ${row.id}")
                }
                else -> { lib.edit(row.id, "toggle"); live.say() }
            }
        }.setNegativeButton("Close", null).show()
    }
    private fun work(message: String, task: ((String) -> Unit) -> String) {
        if (live.busy) return
        live.busy = true; live.say(message)
        val main = Handler(Looper.getMainLooper())
        live.worker.execute {
            val result = runCatching { task { text -> main.post { live.say(text) } } }
            main.post { live.busy = false; live.say(result.getOrElse { "Could not finish: ${it.localizedMessage ?: it.javaClass.simpleName}" }) }
        }
    }
    private fun install(c: Context, input: InputStream) {
        val tmp = File.createTempFile("import-", ".roto", c.cacheDir)
        try { tmp.outputStream().use { PackageFormat.transfer(input, it, PackageFormat.MAX_ARCHIVE) }; Library(c).install(tmp, Packs::validate) }
        finally { tmp.delete() }
    }
    private fun example(id: String, file: String) {
        val c = applicationContext
        work("Adding mod…") {
            val l = Library(c); val rows = l.items(); val existing = rows.firstOrNull { it.id == id }
            if (existing == null) c.assets.open(file).use { install(c, it) }
            else {
                val manifest = ZipInputStream(c.assets.open(file)).use { z -> check(z.nextEntry.name == "manifest.json"); JSONObject(z.readBytes().toString(Charsets.UTF_8)) }
                require(existing.manifest.toString() == manifest.toString()) { "A different mod uses this ID. Remove that row before adding this one." }
                if (!existing.on) l.edit(id, "toggle"); repeat(rows.indexOf(existing)) { l.edit(id, "up") }
            }; ""
        }
    }
    private fun sign(s: Stack) {
        fun start() {
            val c = applicationContext; val uri = uriString?.let(Uri::parse); val file = if (uri == null) installed() else null
            val id = target(s); val mark = stamp(s)
            work("Preparing game copy…") { status ->
                prefs.edit().remove("builtFor").remove("savedFor").apply()
                val source: () -> InputStream = { if (uri != null) requireNotNull(c.contentResolver.openInputStream(uri)) else requireNotNull(file).inputStream() }
                BuildCopy.build(c, source, StudioPlan(c, s.copy(branding = s.branding.copy(id = id))), status)
                prefs.edit().putString("builtFor", mark).putString("file", s.branding.apk).apply(); ""
            }
        }
        fun keepOldCopy() {
            // An earlier manager may still own an installed game with this ID. Do not uninstall it,
            // borrow its key, or silently rewrite the author's ID. Remember an explicitly chosen alternate.
            val conflict = runCatching { BuildCopy.otherGameSigner(this, target(s)) }.getOrElse {
                live.say("Couldn't check the installed game copy. No APK was changed."); return
            }
            if (!conflict) { start(); return }
            AlertDialog.Builder(this).setTitle("Keep your existing game?")
                .setMessage("Another installation signed the game with this ID. Make a separate copy with new saves instead? Your existing game and its saves stay as they are.")
                .setPositiveButton("Make separate copy") { _, _ ->
                    val fresh = "app.buffer.n1989.mods.local.p" + UUID.randomUUID().toString().replace("-", "").take(20)
                    prefs.edit().putString("separate:${s.branding.id}", fresh).apply(); start()
                }.setNegativeButton("Cancel", null).show()
        }
        if (s.count == 0) AlertDialog.Builder(this).setTitle("Sign without mods?").setMessage("This makes a separate copy with the original game settings.")
            .setPositiveButton("Sign plain copy") { _, _ -> keepOldCopy() }.setNegativeButton("Cancel", null).show()
        else keepOldCopy()
    }
    private fun remember(uri: Uri?) {
        val old = uriString; prefs.edit().putString("uri", uri?.toString()).apply()
        if (old != null && old != uri?.toString()) runCatching { contentResolver.releasePersistableUriPermission(Uri.parse(old), Intent.FLAG_GRANT_READ_URI_PERMISSION) }
    }
    private fun pick(code: Int) {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, code == MODS)
        runCatching { startActivityForResult(i, code) }.onFailure { live.say("Android Files is unavailable.") }
    }
    private fun savePicker() {
        val i = Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/vnd.android.package-archive").putExtra(Intent.EXTRA_TITLE, prefs.getString("file", null))
        runCatching { startActivityForResult(i, SAVE) }.onFailure { live.say("Android Files is unavailable.") }
    }
    @Deprecated("System document picker") override fun onActivityResult(code: Int, result: Int, data: Intent?) {
        super.onActivityResult(code, result, data)
        if (result != RESULT_OK || data == null) return
        val c = applicationContext
        if (code == MODS) {
            val clip = data.clipData; val count = clip?.itemCount ?: 1
            if (count !in 1..16) { live.say("Choose up to 16 mods at once."); return }
            val files = (clip?.let { a -> (0 until count).mapNotNull { a.getItemAt(it).uri } } ?: listOfNotNull(data.data)).distinct()
            work("Checking mods…") { files.mapNotNull { u ->
                runCatching { require(u.scheme == "content"); requireNotNull(c.contentResolver.openInputStream(u)).use { install(c, it) } }
                    .exceptionOrNull()?.let { "Not loaded: ${it.localizedMessage ?: "invalid pack"}" }
            }.joinToString("\n") }; return
        }
        val uri = data.data?.takeIf { it.scheme == "content" } ?: return
        when (code) {
            SOURCE -> runCatching { contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION); remember(uri); live.say() }
                .onFailure { live.say("Choose a local APK in Android Files.") }
            SAVE -> work("Saving APK…") {
                require(uri.toString() != uriString) { "Choose a new file, not the original APK." }
                val f = BuildCopy.output(c); require(f.isFile)
                val n = requireNotNull(c.contentResolver.openOutputStream(uri, "wt")).use { dst -> f.inputStream().use { it.copyTo(dst, 131072) } }
                require(n == f.length()); prefs.edit().putString("savedFor", prefs.getString("builtFor", null)).apply()
                "Saved signed APK. Open it in Files to install."
            }
        }
    }
}
