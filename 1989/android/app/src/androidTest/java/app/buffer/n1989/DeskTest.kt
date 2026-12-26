package app.buffer.n1989

import android.app.Activity
import android.app.Instrumentation.ActivityResult
import android.content.ContentValues
import android.content.Intent
import android.content.ClipData
import android.os.Environment
import android.provider.MediaStore
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.action.ViewActions.click
import androidx.test.espresso.action.ViewActions.scrollTo
import androidx.test.espresso.assertion.ViewAssertions.matches
import androidx.test.espresso.intent.Intents
import androidx.test.espresso.intent.Intents.intended
import androidx.test.espresso.intent.Intents.intending
import androidx.test.espresso.intent.matcher.IntentMatchers.*
import androidx.test.espresso.matcher.ViewMatchers.*
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.Until
import androidx.test.uiautomator.UiDevice
import org.hamcrest.Matchers.allOf
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class DeskTest {
    private val inst get() = InstrumentationRegistry.getInstrumentation()
    private val ctx get() = inst.targetContext
    private val game get() = ctx.getSharedPreferences("game",0)
    @Before fun reset(){game.edit().clear().commit();val lib=Library(ctx);lib.items().forEach{lib.edit(it.id,"remove")};Intents.init()}
    @After fun cleanup(){Intents.release();game.edit().clear().commit()}
    private fun pairedFixture(){
        // A signed, installed package for manager UI tests only. Not the real game and no host capability claim.
        val pkg=ctx.packageName+".test";game.edit().putString("package",pkg).putString("signer",Game.signer(ctx,pkg)).commit()
    }
    @Test fun linksAreNativeButtonsAndGoToExactProjects(){
        intending(hasAction(Intent.ACTION_VIEW)).respondWith(ActivityResult(Activity.RESULT_CANCELED,null))
        ActivityScenario.launch(Desk::class.java).use {
            // Fixed actions must leave a visible scroll viewport, not consume the window.
            it.onActivity { desk ->
                val viewport = desk.findViewById<android.view.View>(R.id.page_viewport)
                val dock = desk.findViewById<android.view.View>(R.id.section_tabs)
                assertTrue("Viewport ${viewport.height}px, tabs ${dock.height}px", viewport.height > dock.height && dock.height > 0)
            }
            onView(withText("Overlay stack")).check(matches(isCompletelyDisplayed()))
            onView(withText("import .roto(s)")).check(matches(org.hamcrest.Matchers.not(isEnabled())))
            onView(withContentDescription("Links tab")).perform(click())
            for((label,url) in listOf("1989 Mods" to Game.SITE,"1989 ROTO on GitHub" to Game.ROTO_REPO,"1989 on GitHub" to Game.APP_REPO)){
                val v=onView(withContentDescription("$label, opens in browser"));v.check { view,_ -> assertEquals("android.widget.Button",view.createAccessibilityNodeInfo().className.toString());assertTrue(view.isClickable) };v.perform(scrollTo(),click());intended(allOf(hasAction(Intent.ACTION_VIEW),hasData(url)))
            }
            it.recreate();onView(withText("Project links")).perform(scrollTo()).check(matches(isDisplayed()))
        }
    }
    @Test fun libraryOnlyDoesNotAdvertiseInGameModLoading(){
        pairedFixture()
        val tmp=java.io.File.createTempFile("label-check-", ".roto", ctx.cacheDir)
        try {
            inst.context.assets.open("sample.roto").use { src -> tmp.outputStream().use { src.copyTo(it) } }
            Library(ctx).install(tmp)
            ActivityScenario.launch(Desk::class.java).use {
                onView(withText("No ROTO support. Files stay in 1989.")).perform(scrollTo()).check(matches(isDisplayed()))
                onView(withText("Open game")).perform(scrollTo()).check(matches(isEnabled()))
                onView(withText("Launch with mods")).check(androidx.test.espresso.assertion.ViewAssertions.doesNotExist())
                onView(withContentDescription("Setup tab")).perform(click())
                onView(withText("Open game")).perform(scrollTo()).check(matches(isDisplayed()))
                onView(withText("Launch with mods")).check(androidx.test.espresso.assertion.ViewAssertions.doesNotExist())
            }
        } finally {tmp.delete()}
    }
    @Test fun importOpensSystemFilesAndCancelLeavesStackUnchanged(){
        pairedFixture();val device=UiDevice.getInstance(inst)
        ActivityScenario.launch(Desk::class.java).use {
            onView(withText("import .roto(s)")).perform(click());device.wait(Until.hasObject(By.pkg(java.util.regex.Pattern.compile(".*documentsui"))),10_000)
            intended(allOf(hasAction(Intent.ACTION_OPEN_DOCUMENT),hasType("*/*"),hasExtra(Intent.EXTRA_ALLOW_MULTIPLE,true)))
            assertTrue("Android DocumentsUI should be foreground",device.currentPackageName.orEmpty().endsWith("documentsui"));device.pressBack();device.waitForIdle()
            onView(withText("No overlays yet")).perform(scrollTo()).check(matches(isDisplayed()));assertTrue(Library(ctx).items().isEmpty())
        }
    }
    @Test fun readsARealSelectedDocumentAndKeepsStackAfterRecreation(){
        pairedFixture();val resolver=ctx.contentResolver;val values=ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME,"field-clock.roto");put(MediaStore.Downloads.MIME_TYPE,"application/octet-stream");put(MediaStore.Downloads.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS)
        };val uri=requireNotNull(resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,values))
        values.put(MediaStore.Downloads.DISPLAY_NAME,"layout-test.roto")
        val second=requireNotNull(resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,values))
        try {
            requireNotNull(resolver.openOutputStream(uri)).use{out->inst.context.assets.open("sample.roto").use{it.copyTo(out)}}
            requireNotNull(resolver.openOutputStream(second)).use{out->inst.context.assets.open("layout-test.roto").use{it.copyTo(out)}}
            val selection=Intent().apply{clipData=ClipData.newRawUri("Selected files",uri).also{it.addItem(ClipData.Item(second))}}
            intending(hasAction(Intent.ACTION_OPEN_DOCUMENT)).respondWith(ActivityResult(Activity.RESULT_OK,selection))
            ActivityScenario.launch(Desk::class.java).use { scenario ->
                onView(withText("import .roto(s)")).perform(click());val lib=Library(ctx);val end=System.currentTimeMillis()+7000
                while(lib.items().size<2 && System.currentTimeMillis()<end)android.os.SystemClock.sleep(80)
                assertEquals(listOf("buffer.layout-test","buffer.field-clock"),lib.items().map{it.id})
                assertTrue(UiDevice.getInstance(inst).wait(Until.hasObject(By.descStartsWith("Library only. No ROTO support; game unchanged.")),5000))
                scenario.recreate()
                onView(withContentDescription("Manage overlay, Field Clock")).perform(scrollTo(),click());onView(withText("Move up")).perform(click());assertEquals("buffer.field-clock",lib.items().first().id)
                onView(withText("Field Clock")).perform(scrollTo()).check(matches(isDisplayed()));onView(withContentDescription("Manage overlay, Field Clock")).perform(scrollTo(),click());onView(withText("Disable")).perform(click());assertFalse(lib.items().first().on)
                onView(withContentDescription("Manage overlay, Layout Test")).perform(scrollTo(),click());onView(withText("Remove")).perform(click());onView(withText("Remove from stack")).perform(click());assertEquals("buffer.field-clock",lib.items().single().id)
            }
        } finally {resolver.delete(uri,null,null);resolver.delete(second,null,null)}
    }
}
