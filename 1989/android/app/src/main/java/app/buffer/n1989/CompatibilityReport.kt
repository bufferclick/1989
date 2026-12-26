package app.buffer.n1989

import android.content.Context
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import java.io.File
import java.util.zip.ZipFile

/** Bounded, read-only compatibility facts. Do not extract code, game saves, paths, logs or device identifiers. */
internal object CompatibilityReport {
    private const val FLAGS = PackageManager.GET_SIGNING_CERTIFICATES or PackageManager.GET_META_DATA
    fun installed(c: Context, pkg: String): String {
        require(Game.selected(c) == pkg)
        val info = c.packageManager.getPackageInfo(pkg, FLAGS); val app = requireNotNull(info.applicationInfo)
        val apks = listOf(app.publicSourceDir) + app.splitPublicSourceDirs.orEmpty().toList()
        return describe(c, info, apks.map(::File), "Paired installation")
    }
    fun archive(c: Context, file: File): String {
        val info = c.packageManager.getPackageArchiveInfo(file.path, FLAGS) ?: error("Android could not read the APK manifest.")
        return describe(c, info, listOf(file), "Selected APK (does not include separate splits)")
    }
    private fun describe(c: Context, info: PackageInfo, files: List<File>, source: String): String = buildString {
        val app = requireNotNull(info.applicationInfo); val pm = c.packageManager
        val installed = runCatching { pm.getPackageInfo(info.packageName, FLAGS) }.getOrNull()
        fun signature(i: PackageInfo?) = i?.signingInfo?.apkContentsSigners.orEmpty().map { PackageFormat.digest(it.toByteArray()) }.sorted()
        val cert = signature(info)
        appendLine("1989 compatibility report · v${BuildConfig.VERSION_NAME}"); appendLine(source)
        appendLine("Package: ${info.packageName}"); appendLine("Version: ${info.versionName.orEmpty().take(80).filterNot(Char::isISOControl)} (${info.longVersionCode})")
        appendLine("Android SDK: min ${app.minSdkVersion}, target ${app.targetSdkVersion}; device API ${Build.VERSION.SDK_INT}")
        appendLine("APK signer SHA-256: ${cert.joinToString().ifEmpty { "unavailable" }}")
        appendLine("Installed copy visible: ${installed != null}"); appendLine("Installed signer matches: ${cert.isNotEmpty() && cert == signature(installed)}")
        appendLine("Launch activity available: ${pm.getLaunchIntentForPackage(info.packageName) != null}")
        val api = app.metaData?.getInt(Game.META, 0) ?: 0
        val subtitle = app.metaData?.getBoolean("app.buffer.n1989.MENU_SUBTITLE", false) == true
        appendLine("Declared ROTO API: $api")
        appendLine("Menu subtitle capability declared: $subtitle")
        appendLine("Subtitle consumer in inspected manifest: " + when {
            api != 1 -> "No supported ROTO API declaration."
            !subtitle -> "ROTO v1 declared, but no menu subtitle slot declared."
            else -> "ROTO v1 and menu subtitle slot declared; display not verified by inspection."
        })
        val abis = sortedSetOf<String>(); var unity = false; var il2cpp = false; var checked = 0; var entries = 0; var partial = files.size > 16
        for (file in files.take(16)) {
            try { ZipFile(file).use { z ->
                val rows = z.entries()
                while (rows.hasMoreElements() && entries < 50000) {
                    val name = rows.nextElement().name; entries++
                    if (name.startsWith("lib/")) {
                        val parts = name.split('/'); if (parts.size == 3 && parts[1] in setOf("arm64-v8a", "armeabi-v7a", "x86", "x86_64", "riscv64")) abis += parts[1]
                        if (name.endsWith("/libunity.so")) unity = true
                        if (name.endsWith("/libil2cpp.so")) il2cpp = true
                    }
                    if (name.startsWith("assets/bin/Data/")) unity = true
                }
                if (rows.hasMoreElements()) partial = true
                checked++
            } } catch (_: Exception) { partial = true }
        }
        appendLine("APK containers checked: $checked/${files.size}; directory entries: $entries${if (partial) " (partial)" else ""}")
        appendLine("Packaged native ABIs observed: ${abis.joinToString().ifEmpty { "none observed" }}")
        appendLine("Unity layout observed: $unity; IL2CPP library observed: $il2cpp")
        if (info.packageName == Game.selected(c) && cert.isNotEmpty() && cert == signature(installed)) {
            synchronized(Library.lock) {
                val lib = Library(c); val items = lib.items()
                appendLine("Local stack: ${items.count { it.on }}/${items.size} enabled")
                appendLine("Winning ${LaunchReceipt.SUBTITLE} in 1989: ${lib.winningId(LaunchReceipt.SUBTITLE) ?: "none"}")
                appendLine("Last launch: ${LaunchReceipt.describe(c, info.packageName, items)}")
            }
        }
        appendLine("ROTO files supply data to a cooperating host. They are not LemonLoader/MelonLoader .dll mods.")
        appendLine("A matching signer identifies this installation, not its official provenance. Engine/layout hints do not imply mod support.")
        appendLine("No game assets, code, account data or device identifiers were exported.")
    }
}
