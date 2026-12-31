package app.buffer.n1989

import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.content.pm.Signature
import android.os.Build

/** Ask the OS for the *current* APK signers. Never accept a signing history, or
 * retry a failed modern check with a less precise API. Oreo has no SigningInfo. */
@Suppress("DEPRECATION")
internal object ApkIdentity {
    val flags: Int get() = if (Build.VERSION.SDK_INT >= 28) PackageManager.GET_SIGNING_CERTIFICATES else PackageManager.GET_SIGNATURES
    fun signers(info: PackageInfo): Array<out Signature> = if (Build.VERSION.SDK_INT >= 28)
        info.signingInfo?.apkContentsSigners.orEmpty() else info.signatures.orEmpty()
    fun code(info: PackageInfo): Long = if (Build.VERSION.SDK_INT >= 28) info.longVersionCode else info.versionCode.toLong()
}
