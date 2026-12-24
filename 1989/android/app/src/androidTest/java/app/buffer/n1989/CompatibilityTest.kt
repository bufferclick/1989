package app.buffer.n1989

import android.app.Activity
import android.app.Instrumentation.ActivityResult
import android.content.ContentValues
import android.content.Intent
import android.os.Environment
import android.provider.MediaStore
import androidx.test.core.app.ActivityScenario
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.action.ViewActions.*
import androidx.test.espresso.intent.Intents
import androidx.test.espresso.intent.Intents.intending
import androidx.test.espresso.intent.matcher.IntentMatchers.hasAction
import androidx.test.espresso.matcher.ViewMatchers.*
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.Until
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

@RunWith(AndroidJUnit4::class)
class CompatibilityTest {
    private val inst get() = InstrumentationRegistry.getInstrumentation()
    private val ctx get() = inst.targetContext
    private val host = "app.buffer.n1989.capturefixture"

    @Test fun changePairedApkThenInspectAndSaveReport() {
        val game = ctx.getSharedPreferences("game",0); val old = ctx.packageName + ".test"
        game.edit().putString("package",old).putString("signer",Game.signer(ctx,old)).commit()
        val resolver=ctx.contentResolver
        fun doc(name: String, mime: String) = requireNotNull(resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME,name); put(MediaStore.Downloads.MIME_TYPE,mime); put(MediaStore.Downloads.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS)
        }))
        val apk=doc("1989-proof-host.apk","application/vnd.android.package-archive"); val log=doc("1989-compatibility-test.txt","text/plain")
        val device=UiDevice.getInstance(inst)
        Intents.init()
        try {
            val path=ctx.packageManager.getApplicationInfo(host,0).publicSourceDir
            requireNotNull(resolver.openOutputStream(apk)).use { out -> File(path).inputStream().use { it.copyTo(out) } }
            intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(ActivityResult(Activity.RESULT_OK,Intent().setData(apk)))
            intending(hasAction(Intent.ACTION_CREATE_DOCUMENT)).respondWith(ActivityResult(Activity.RESULT_OK,Intent().setData(log)))
            ActivityScenario.launch(Desk::class.java).use {
                onView(withContentDescription("Setup tab")).perform(click()); onView(withContentDescription("Change game APK")).perform(scrollTo(),click())
                assertTrue(device.wait(Until.hasObject(By.text("Pair")),6000)); onView(withText("Pair")).perform(click()); assertEquals(host,Game.selected(ctx))
                onView(withContentDescription("Setup tab")).perform(click()); onView(withContentDescription("Inspect an APK")).perform(scrollTo(),click())
                assertTrue(device.wait(Until.hasObject(By.text("Cancel")),6000)); onView(withText("Save .txt")).perform(scrollTo(),click())
                assertTrue(device.wait(Until.hasObject(By.text("Saved compatibility report.")),6000))
                val text=requireNotNull(resolver.openInputStream(log)).bufferedReader().use { it.readText() }
                for(s in listOf("Package: $host","Installed signer matches: true","Declared ROTO API: 1","Menu subtitle capability declared: true","APK containers checked: 1/1","ROTO v1 and menu subtitle slot declared","Winning overlay/menu/subtitle.txt in 1989:")) assertTrue(s,text.contains(s))
                assertFalse(text.contains(path)); assertEquals(host,Game.selected(ctx))
            }
        } finally { Intents.release(); resolver.delete(apk,null,null);resolver.delete(log,null,null);game.edit().clear().commit() }
    }
    @Test fun launchReportsNeverTreatOpeningAFileAsApplication() {
        Game.bind(ctx,host); val lib=Library(ctx);lib.items().forEach { lib.edit(it.id,"remove") }
        val tmp=File.createTempFile("test-", ".roto", ctx.cacheDir)
        try {
            inst.context.assets.open("sample.roto").use { input->tmp.outputStream().use { input.copyTo(it) } };lib.install(tmp)
            val items=lib.items();val pkg=items.single().id;val path="overlay/hud/clock.json"
            assertEquals(pkg,lib.winningId(path));assertNull(lib.winningId(LaunchReceipt.SUBTITLE))
            val id=LaunchReceipt.begin(ctx,host,items)
            assertThrows(IllegalStateException::class.java){LaunchReceipt.applied(ctx,host,id,path,items)}
            LaunchReceipt.opened(ctx,host,id,path,pkg,items);assertTrue(LaunchReceipt.describe(ctx,host,items).contains("has not confirmed"))
            assertThrows(IllegalStateException::class.java){LaunchReceipt.applied(ctx,host,"old",path,items)}
            assertTrue(LaunchReceipt.applied(ctx,host,id,path,items).getBoolean("accepted"));assertTrue(LaunchReceipt.describe(ctx,host,items).contains("Game confirmed: Field Clock"))
            lib.edit(pkg,"toggle");assertNull(lib.winningId(path));assertThrows(IllegalStateException::class.java){LaunchReceipt.applied(ctx,host,id,path,lib.items())};assertTrue(LaunchReceipt.describe(ctx,host,lib.items()).contains("Stack changed"))
        } finally {tmp.delete();lib.items().forEach{lib.edit(it.id,"remove")};ctx.getSharedPreferences("game",0).edit().clear().commit();LaunchReceipt.clear(ctx)}
    }
    @Test fun acceptsOnlyANewerChecksumMatchedApkWithTheInstalledSigner() {
        val code=BuildConfig.VERSION_CODE+1;val version="${code/1000}.${code%1000}"
        val same=inst.context.assets.open("same.apk").use { it.readBytes() };val other=inst.context.assets.open("foreign.apk").use { it.readBytes() }
        fun offer(bytes:ByteArray) = JSONObject().put("schema",1).put("channel","stable").put("package",ctx.packageName)
            .put("version",version).put("versionCode",code).put("apk","downloads/1989.$version.apk").put("bytes",bytes.size).put("sha256",PackageFormat.digest(bytes))
        try {
            // Learning that an edition exists must never enable installation on its own.
            val settings=ctx.getSharedPreferences(Updates.STORE,0)
            settings.edit().putString("available",offer(same).toString()).commit()
            assertEquals(version,Updates.available(ctx)?.version);assertNull(Updates.pending(ctx))
            for(j in listOf(offer(same).put("channel","preview"),offer(same).put("apk","https://other.invalid/update.apk"),offer(same).put("versionCode",code-1),offer(same).put("sha256","0".repeat(64)),offer(same).put("bytes",same.size+5))){
                assertThrows(IllegalArgumentException::class.java){Updates.stage(ctx,j.toString(),same.inputStream())}
            }
            val err=assertThrows(IllegalArgumentException::class.java){Updates.stage(ctx,offer(other).toString(),other.inputStream())};assertTrue(err.message.orEmpty().contains("Different signing key"))
            assertNull(Updates.pending(ctx));val ok=Updates.stage(ctx,offer(same).toString(),same.inputStream());assertEquals(ok,Updates.pending(ctx))
            // A superseding record cannot silently offer the previous staged file under its name.
            settings.edit().putString("available",offer(other).toString()).commit()
            assertEquals(PackageFormat.digest(other),Updates.available(ctx)?.digest);assertNull(Updates.pending(ctx))
        } finally {ctx.getSharedPreferences(Updates.STORE,0).edit().clear().commit();File(ctx.filesDir,"verified-update").deleteRecursively()}
    }
}
