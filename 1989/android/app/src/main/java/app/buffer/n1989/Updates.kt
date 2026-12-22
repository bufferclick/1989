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
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.net.URL
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.MessageDigest
import java.util.concurrent.Executors
import java.util.concurrent.Future
import javax.net.ssl.HttpsURLConnection

/** Only the HTTPS site feed can point to a versioned APK on the same origin. The OS package signer,
 * not the website hash, is the identity check. No token, remote code loading or silent install. */
internal object Updates {
    const val STORE = "1989.updates"
    private const val SITE = "https://1989.ro.to/"
    private const val JOB = 198926
    private const val INTERVAL = 12 * 60 * 60 * 1000L
    private const val MAX_APK = 32L * 1024 * 1024
    private val worker = Executors.newSingleThreadExecutor()
    data class Offer(val version: String, val code: Int, val bytes: Long, val digest: String, val stable: Boolean) {
        val path get() = "downloads/1989.$version.apk"
    }
    fun parse(text: String): Offer {
        val j = JSONObject(text); val v = j.getString("version")
        require(Regex("[0-9]{2}\\.[1-9][0-9]{0,2}").matches(v))
        val (year, seq) = v.split('.').map(String::toInt); val code = year * 1000 + seq
        require(j.get("schema") == 1 && j.getString("package") == "app.buffer.n1989" && j.get("versionCode") == code)
        val channel = j.getString("channel"); require(channel in setOf("stable", "preview"))
        val size = j.get("bytes"); require(size is Number && size.toLong() in 1..MAX_APK && size.toDouble() == size.toLong().toDouble())
        val offer = Offer(v, code, size.toLong(), j.getString("sha256"), channel == "stable")
        require(Regex("[0-9a-f]{64}").matches(offer.digest) && j.getString("apk") == offer.path)
        return offer
    }
    private fun prefs(c: Context) = c.getSharedPreferences(STORE, 0)
    private fun dir(c: Context) = File(c.filesDir, "verified-update").also { it.mkdirs() }
    private fun file(c: Context, o: Offer) = File(dir(c), "${o.code}-${o.digest}.apk")
    fun automatic(c: Context) = prefs(c).getBoolean("auto", true)
    fun message(c: Context) = prefs(c).getString("status", null) ?: "No update check yet."
    private fun status(c: Context, text: String) { prefs(c).edit().putString("status", text).apply() }
    fun pending(c: Context): Offer? = runCatching { parse(prefs(c).getString("offer", null) ?: return null) }.getOrNull()?.takeIf {
        it.stable && it.code > BuildConfig.VERSION_CODE && file(c, it).length() == it.bytes
    }
    private fun <T> get(path: String, read: (InputStream) -> T): T {
        val conn = URL(SITE + path).openConnection() as HttpsURLConnection
        try {
            conn.instanceFollowRedirects = false; conn.connectTimeout = 8500; conn.readTimeout = 15000; conn.useCaches = false
            require(conn.responseCode == 200) { "Update site unavailable (HTTP ${conn.responseCode})." }
            return conn.inputStream.use(read)
        } finally { conn.disconnect() }
    }
    private fun verify(c: Context, f: File, offer: Offer) {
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
    @Synchronized fun stage(c: Context, text: String, body: InputStream): Offer {
        val o = parse(text); require(o.stable && o.code > BuildConfig.VERSION_CODE)
        val dir = dir(c); val tmp = File.createTempFile("fetch-", ".apk", dir)
        try {
            tmp.outputStream().use { out -> require(PackageFormat.transfer(body, out, o.bytes) == o.bytes) { "Incomplete update." } }
            verify(c, tmp, o)
            Files.move(tmp.toPath(), file(c,o).toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
            check(prefs(c).edit().putString("offer",text).commit())
            dir.listFiles()?.filter { it != file(c,o) }?.forEach { it.delete() }
            return o
        } finally { tmp.delete() }
    }
    private fun check(c: Context, manual: Boolean) {
        val p = prefs(c); val now = System.currentTimeMillis()
        if (!manual && (!automatic(c) || now - p.getLong("checked", 0) in 0L until INTERVAL)) return
        p.edit().putLong("checked", now).apply(); status(c, "Checking for updates…")
        try {
            val text = get("updates/latest.json") { input -> ByteArrayOutputStream().use { out -> PackageFormat.transfer(input, out, 8192); out.toString("UTF-8") } }
            val offer = parse(text)
            when {
                !offer.stable -> status(c, "The site has a preview, not a stable update.")
                offer.code <= BuildConfig.VERSION_CODE -> status(c, "No newer stable version on the site.")
                pending(c) == offer -> status(c, "Verified v${offer.version} is ready to install.")
                else -> { status(c, "Downloading v${offer.version}…"); get(offer.path) { stage(c, text, it) }; status(c, "Verified v${offer.version} is ready to install.") }
            }
        } catch (e: Exception) { status(c, when (e) {
            is IllegalArgumentException, is IllegalStateException -> e.message?.take(130) ?: "Update rejected."
            else -> "Could not check or download the update. Try again from Setup."
        }) }
    }
    fun enqueue(c: Context, manual: Boolean, finished: () -> Unit = {}): Future<*> {
        val app = c.applicationContext
        return worker.submit { try { check(app, manual) } finally { finished() } }
    }
    fun schedule(c: Context) {
        val jobs = c.getSystemService(JobScheduler::class.java) ?: return
        if (!automatic(c)) { jobs.cancel(JOB); return }
        if (jobs.getPendingJob(JOB) == null) jobs.schedule(JobInfo.Builder(JOB, ComponentName(c, UpdateJob::class.java))
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_UNMETERED).setPeriodic(INTERVAL).setPersisted(true).build())
    }
    fun toggle(c: Context) { prefs(c).edit().putBoolean("auto", !automatic(c)).apply(); schedule(c) }
    fun checkOnOpen(c: Context) {
        schedule(c)
        val network = c.getSystemService(android.net.ConnectivityManager::class.java) ?: return
        if (automatic(c) && !network.isActiveNetworkMetered) enqueue(c, false)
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
    private var task: Future<*>? = null
    override fun onStartJob(params: JobParameters): Boolean {
        task = Updates.enqueue(this, false) { android.os.Handler(mainLooper).post { if (task != null) { task = null; jobFinished(params, false) } } }; return true
    }
    override fun onStopJob(params: JobParameters): Boolean { task?.cancel(true); task = null; return false }
}
