package app.buffer.n1989

import android.app.Activity
import android.app.job.JobInfo
import android.app.job.JobParameters
import android.app.job.JobScheduler
import android.app.job.JobService
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.core.content.FileProvider
import java.io.File
import java.io.InputStream
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.MessageDigest
import java.util.concurrent.Executors

/** Release discovery, private staging, signer verification, and user-controlled Android installation. */
internal object Updates {
    const val STORE = "1989.updates"
    private const val JOB = 198926
    private const val INTERVAL = 12 * 60 * 60 * 1000L
    private val worker = Executors.newSingleThreadExecutor()
    // UI entry checks must never wait on stage(), which may hold its own monitor for a whole download.
    private val queueLock = Any()
    private var checking = false
    private var checkAgain = false
    private var manualAgain = false
    private val waiting = mutableListOf<() -> Unit>()
    private val checkScreen get() = if (ReleaseTrack.player) "Updates" else "Setup"
    private fun prefs(c: Context) = c.getSharedPreferences(STORE, 0)
    private fun dir(c: Context) = File(c.filesDir, "verified-update").also { it.mkdirs() }
    private fun file(c: Context, o: ManagerOffer) = File(dir(c), "${o.code}-${o.digest}.apk")
    fun automatic(c: Context) = prefs(c).getBoolean("auto", true)
    fun message(c: Context) = prefs(c).getString("status", null) ?: "No update check yet."
    private fun status(c: Context, text: String) { prefs(c).edit().putString("status", text).apply() }
    private fun newer(c: Context, key: String): ManagerOffer? = prefs(c).getString(key, null)?.let { raw ->
        runCatching { ManagerOffer.parse(raw) }.getOrNull()?.takeIf { it.stable && it.code > BuildConfig.VERSION_CODE }
    }
    // Discovery is metadata, NOT permission to install. Only stage() writes "offer" after verification.
    fun pending(c: Context) = newer(c, "offer")?.takeIf { staged ->
        val current = newer(c, "available")
        (current == null || current == staged) && file(c, staged).length() == staged.bytes
    }
    fun available(c: Context) = newer(c, "available") ?: pending(c) // migrate a verified older installation
    fun retryable(c: Context, o: ManagerOffer) = prefs(c).getString("failedOffer", null) == o.digest
    private fun verify(c: Context, f: File, offer: ManagerOffer) {
        val pm = c.packageManager; val flags = PackageManager.GET_SIGNING_CERTIFICATES
        require(offer.stable && offer.code > BuildConfig.VERSION_CODE && f.length() == offer.bytes) { "Not a newer stable APK." }
        val sha = MessageDigest.getInstance("SHA-256"); val buf = ByteArray(32768)
        f.inputStream().use { stream -> while (true) { val n = stream.read(buf); if (n < 0) break; sha.update(buf, 0, n) } }
        require(sha.digest().joinToString("") { "%02x".format(it) } == offer.digest) { "Downloaded APK checksum did not match." }
        val archive = pm.getPackageArchiveInfo(f.path, flags) ?: error("Android cannot verify this APK.")
        require(archive.packageName == c.packageName && archive.longVersionCode == offer.code.toLong() && archive.versionName == offer.version) { "APK identity or version did not match." }
        fun signatures(p: android.content.pm.PackageInfo) = p.signingInfo?.apkContentsSigners.orEmpty().map { PackageFormat.digest(it.toByteArray()) }.sorted()
        val current = signatures(pm.getPackageInfo(c.packageName, flags))
        require(current.isNotEmpty() && current == signatures(archive)) { "Different signing key. Update rejected; your installed app was not changed." }
    }
    @Synchronized fun stage(c: Context, text: String, body: InputStream, active: () -> Boolean = { true }): ManagerOffer {
        val o = ManagerOffer.parse(text); require(o.stable && o.code > BuildConfig.VERSION_CODE)
        val dir = dir(c); val tmp = File.createTempFile("fetch-", ".apk", dir)
        try {
            val stream = object : java.io.FilterInputStream(body) {
                override fun read(b: ByteArray, off: Int, len: Int): Int {
                    check(active()) { "Update check stopped." }; return super.read(b, off, len)
                }
            }
            tmp.outputStream().use { out -> require(PackageFormat.transfer(stream, out, o.bytes) == o.bytes) { "Incomplete update." } }
            verify(c, tmp, o)
            check(active()) { "Update check stopped." }
            Files.move(tmp.toPath(), file(c,o).toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
            check(prefs(c).edit().putString("available",text).putString("offer",text).remove("failedOffer").commit())
            dir.listFiles()?.filter { it != file(c,o) }?.forEach { it.delete() }
            return o
        } finally { tmp.delete() }
    }
    @Synchronized private fun discard(c: Context, forgetDiscovery: Boolean = false) {
        val edit = prefs(c).edit().remove("offer")
        if (forgetDiscovery) edit.remove("available").remove("failedOffer")
        edit.apply()
        dir(c).listFiles()?.forEach { it.delete() }
    }

    private fun check(c: Context, manual: Boolean, cancelled: () -> Boolean) {
        fun active() = !cancelled() && (manual || automatic(c))
        if (!active()) return
        prefs(c).edit().remove("failedOffer").putString("status", "Checking for a newer 1989…").apply()
        try {
            val channel = managerSource.channel(BuildConfig.VERSION_CODE)
            if (!active()) return
            val latest = channel.newest; val upgrade = channel.upgrade
            if (upgrade == null) {
                discard(c, forgetDiscovery = true)
                status(c, when {
                    latest.code == BuildConfig.VERSION_CODE -> "Up to date · v${latest.version}" + if (latest.stable) "" else " (preview)"
                    latest.code < BuildConfig.VERSION_CODE -> "Installed v${BuildConfig.VERSION_NAME} · latest published v${latest.version}"
                    else -> "Preview v${latest.version} is newer. No compatible stable update is published."
                })
                return
            }
            require(upgrade.stable && upgrade.code > BuildConfig.VERSION_CODE)
            // Notify the foreground *before* reading APK bytes. Remember this offer across launches
            // (including a failed/offline download). The installer still requires the verified file.
            prefs(c).edit().putString("available", upgrade.record()).apply()
            // Do not present a superseded or corrupt staged file as today's update.
            val cached = pending(c) == upgrade && runCatching { verify(c, file(c, upgrade), upgrade) }.isSuccess
            if (!cached) {
                discard(c); status(c, "Downloading 1989 v${upgrade.version}…")
                managerSource.download(upgrade) { body -> stage(c, upgrade.record(), body, ::active) }
            }
            if (active()) status(c, "Verified v${upgrade.version} is ready to install.")
        } catch (e: Exception) {
            if (!active()) return
            prefs(c).edit().putString("failedOffer", available(c)?.digest).apply()
            status(c, when (e) {
                is IllegalArgumentException, is IllegalStateException -> e.message?.take(130) ?: "Update rejected."
                is java.net.UnknownHostException -> "Release service unreachable. Check your connection, then reopen 1989."
                is java.net.SocketTimeoutException -> "Release service timed out. Check again in $checkScreen or on your next entry."
                else -> "Update check unavailable. Try again in $checkScreen."
            })
        }
    }
    fun enqueue(c: Context, manual: Boolean, foreground: Boolean = true,
                cancelled: () -> Boolean = { false }, finished: (() -> Unit)? = null): Boolean {
        if (!manual && !automatic(c)) return false
        synchronized(queueLock) {
            if (checking) {
                // A foreground return during an older network request must not be lost. Queue at most one recheck.
                if (foreground) { checkAgain = true; manualAgain = manualAgain || manual; if (finished != null) waiting += finished }
                return false
            }
            checking = true
        }
        val app = c.applicationContext
        worker.execute {
            try { check(app, manual, cancelled) } finally {
                synchronized(queueLock) {
                    checking = false
                    val again = checkAgain; val force = manualAgain; checkAgain = false; manualAgain = false
                    val callbacks = waiting.toList(); waiting.clear()
                    if (again) enqueue(app, force) { callbacks.forEach { it() } }
                }
                finished?.invoke()
            }
        }
        return true
    }
    fun schedule(c: Context) {
        val jobs = c.getSystemService(JobScheduler::class.java) ?: return
        if (!automatic(c)) { jobs.cancel(JOB); return }
        if (jobs.getPendingJob(JOB) == null) jobs.schedule(JobInfo.Builder(JOB, ComponentName(c, UpdateJob::class.java))
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_UNMETERED).setPeriodic(INTERVAL).setPersisted(true).build())
    }
    fun toggle(c: Context, backgroundJobs: Boolean = true): Boolean {
        val enabled = !automatic(c)
        val edit = prefs(c).edit().putBoolean("auto", enabled)
        if (!enabled) edit.putString("status", "Automatic checks off. Check manually in $checkScreen.")
        // An explicit opt-out must be durable before we acknowledge it, even if the
        // user immediately closes the process. This is a user action, not an entry read.
        val saved = edit.commit()
        if (backgroundJobs) schedule(c)
        if (enabled && saved) enqueue(c, false)
        return saved
    }
    fun checkOnOpen(c: Context) {
        schedule(c)
        // Foreground is deliberate: check on entry, not just once per 12-hour background interval.
        if (automatic(c)) enqueue(c, false)
    }
    fun install(a: Activity, report: (String) -> Unit) {
        val o = pending(a) ?: return report("No verified update is ready.")
        if (!a.packageManager.canRequestPackageInstalls()) {
            try { a.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${a.packageName}"))); report("After granting permission, tap Install update again.") }
            catch (_: Exception) { report("Enable installation from 1989 in Android Settings, then try again.") }; return
        }
        val c = a.applicationContext
        worker.execute {
            val intent = runCatching {
                val f = file(c,o); verify(c,f,o)
                Intent(Intent.ACTION_VIEW).setDataAndType(FileProvider.getUriForFile(c,"${c.packageName}.updates",f), "application/vnd.android.package-archive")
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            a.runOnUiThread { if (!a.isFinishing && !a.isDestroyed) {
                intent.onSuccess { runCatching { a.startActivity(it) }.onFailure { report("No Android package installer is available.") } }
                    .onFailure { report(it.message ?: "Update verification failed.") }
            } }
        }
    }
}

class UpdateJob : JobService() {
    @Volatile private var current: JobParameters? = null
    override fun onStartJob(params: JobParameters): Boolean {
        current = params
        val started = Updates.enqueue(this, false, foreground = false, cancelled = { current !== params }) {
            android.os.Handler(mainLooper).post { if (current === params) { current = null; jobFinished(params, false) } }
        }
        if (!started) current = null
        return started
    }
    override fun onStopJob(params: JobParameters): Boolean { current = null; return Updates.automatic(this) }
}
