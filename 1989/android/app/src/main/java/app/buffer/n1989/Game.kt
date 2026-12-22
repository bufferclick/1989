package app.buffer.n1989

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import java.io.File

object Game {
    const val PAGE="https://gamejolt.com/games/grannylegacy/1011593"
    const val SITE="https://1989.ro.to/mods/"
    const val APP_REPO="https://github.com/bufferclick/1989"
    const val ROTO_REPO="https://github.com/bufferclick/1989roto"
    const val META="app.buffer.n1989.ROTO_API"
    private val excluded=setOf("org.grannypc","org.grannylegacy.portdiagnostic","com.buffer.grannylegacyrm","app.buffer.n1989")
    private fun title(s:String)=s.lowercase(java.util.Locale.ROOT).filter { it in 'a'..'z' || it in '0'..'9' }=="grannylegacy"
    fun candidates(c:Context):List<String> = c.packageManager.queryIntentActivities(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),0).filter { val pm=c.packageManager;it.activityInfo.packageName !in excluded && (title(it.loadLabel(pm).toString())||title(it.activityInfo.applicationInfo.loadLabel(pm).toString())) }.map { it.activityInfo.packageName }.distinct()
    private fun signatures(p:android.content.pm.PackageInfo)=p.signingInfo?.apkContentsSigners?.map { PackageFormat.digest(it.toByteArray()) }?.sorted()?.joinToString(":").orEmpty()
    fun signer(c:Context,pkg:String)=signatures(c.packageManager.getPackageInfo(pkg,PackageManager.GET_SIGNING_CERTIFICATES))
    fun selected(c:Context):String? { val prefs=c.getSharedPreferences("game",0);val pkg=prefs.getString("package",null) ?: return null
        return try { pkg.takeIf { signer(c,it)==prefs.getString("signer","") && it !in excluded } } catch(e:PackageManager.NameNotFoundException){null} }
    fun bind(c:Context,pkg:String) { require(pkg !in excluded && c.packageManager.getLaunchIntentForPackage(pkg) != null);val cert=signer(c,pkg);require(cert.isNotEmpty());check(c.getSharedPreferences("game",0).edit().putString("package",pkg).putString("signer",cert).commit()); LaunchReceipt.clear(c) }
    fun fromApk(c:Context,apk:File):String { val info=c.packageManager.getPackageArchiveInfo(apk.path,PackageManager.GET_SIGNING_CERTIFICATES) ?: error("Not a readable Android APK.");val hash=signatures(info);require(info.packageName !in excluded && hash.isNotEmpty() && c.packageManager.getLaunchIntentForPackage(info.packageName)!=null && runCatching { signer(c,info.packageName) }.getOrNull()==hash) { "The matching signed game must already be installed." };return info.packageName }
    fun supports(c:Context,pkg:String)=runCatching { c.packageManager.getApplicationInfo(pkg,PackageManager.GET_META_DATA).metaData?.getInt(META,0)==1 }.getOrDefault(false)
}
