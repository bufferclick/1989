package app.buffer.n1989.studio

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.PopupMenu
import app.buffer.n1989.Library
import app.buffer.n1989.PackageFormat
import app.buffer.n1989.title.*
import app.buffer.n1989.Updates
import app.buffer.n1989.R
import android.content.res.Configuration
import android.provider.Settings
import android.widget.EditText
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.io.File
import java.io.InputStream
import java.util.UUID
import java.util.concurrent.Executors

class ModStudio : Activity() {
    private val home by lazy { PlayerHome(this, ModArtwork(this, lib)) }
    private val prefs by lazy { getSharedPreferences("studio", 0) }
    private val identity by lazy { BrandChoices(applicationContext) }
    private val installedPlayer by lazy { packageManager.getPackageInfo(packageName,0) }
    private val version get() = installedPlayer.versionName.orEmpty()
    private fun stack() = identity.apply(Packs.stack(lib))
    private val originalIcon by lazy { OriginalIcon(applicationContext) }
    private var documentGame: String? = null
    private var gameToOpen: String? = null
    // Only a just-returned successful installer may discard a stale activity stack.
    // A restored instance-state bundle is not another installation confirmation.
    private var justInstalled: String? = null
    private var active = false
    private var installKind: String? = null
    private var resultPending = false
    private var afterAllow:String?=null
    private var updateDialog: AlertDialog? = null
    private var lastOffered: String? = null
    private var manualOffer = false
    private var opening = true
    private var leavingForAction = false
    private val updatePrefs by lazy { getSharedPreferences(Updates.STORE, 0) }
    // SharedPreferences dispatches on the main thread, including progress from coalesced checks.
    private val updateListener = SharedPreferences.OnSharedPreferenceChangeListener { _, _ -> offerUpdate() }
    private val lib by lazy { Library(applicationContext) }
    private val renderer: () -> Unit = { draw() }
    private val uriString get() = prefs.getString("uri", null)

    private class Session {
        val worker = Executors.newSingleThreadExecutor()
        val catalogueWorker=Executors.newSingleThreadExecutor()
        var catalogueBusy=false;var cards=emptyList<ModDirectory.Card>()
        val catalogue get()=cards.mapNotNull { it.release }
        var manualCatalogueResult = false
        var catalogueHint: String? = null
        var nextGame = false; var busy = false; var note = ""; var render: (() -> Unit)? = null
        fun say(message: String = "") { catalogueHint = null; note = message; render?.invoke() }
    }
    companion object {
        private val live = Session()
        private const val SOURCE=1; private const val MODS=2; private const val ICON_PICK=3
        private const val ALLOW=4; private const val INSTALL_GAME=5
        private const val GRAPHICS_RESET=9;private const val SETTINGS_SAVE=6; private const val SETTINGS_LOAD=7; private const val SETTINGS_TRANSFER=8
        private const val PLAYER_REPO="https://github.com/bufferclick/1989"
        private const val SITE="https://1989.ro.to/"; private const val MOD_SITE=SITE+"mods/"
    }
    override fun attachBaseContext(base: Context) {
        val m=base.getSharedPreferences("studio",0).getString("theme","System")
        val night=when(m){"Light"->Configuration.UI_MODE_NIGHT_NO;"Dark"->Configuration.UI_MODE_NIGHT_YES;else->0}
        super.attachBaseContext(if(night==0) base else base.createConfigurationContext(Configuration(base.resources.configuration).apply {
            uiMode=(uiMode and Configuration.UI_MODE_NIGHT_MASK.inv()) or night
        }))
    }
    override fun onCreate(saved: Bundle?) { super.onCreate(saved);documentGame=saved?.getString("documentGame");lastOffered=saved?.getString("dismissedOffer");gameToOpen=saved?.getString("openAfterInstall");installKind=saved?.getString("installation");resultPending=saved?.getBoolean("awaiting")==true
        // Retire only the exact project-owned family, including pre-UUID installs.
        synchronized(Library.lock){lib.items().filter(ModDirectory::retired).forEach { lib.edit(it.id,"remove") }}
        if(!live.busy)prefs.getString("signStage",null)?.let{stage ->
            prefs.edit().remove("signStage").apply();live.note="Signing was interrupted: ${stage.removeSuffix("…")}. No game was installed. Keep this 1989 installation and retry."
        }
        live.render=renderer;draw() }
    override fun onSaveInstanceState(out:Bundle){super.onSaveInstanceState(out);out.putString("documentGame",documentGame);if(updateDialog?.isShowing!=true)out.putString("dismissedOffer",lastOffered);out.putString("openAfterInstall",gameToOpen);out.putString("installation",installKind);out.putBoolean("awaiting",resultPending)}
    override fun onStart(){super.onStart();opening=true;updatePrefs.registerOnSharedPreferenceChangeListener(updateListener)}
    override fun onPostResume(){
        super.onPostResume();active=true;leavingForAction=false
        if(opening){opening=false;if(Updates.automatic(this))checkUpdate(false)}
        checkMods();draw();launchInstalledGame();afterAllow?.let{afterAllow=null;requestInstall(it)}
    }
    override fun onWindowFocusChanged(hasFocus:Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus && gameToOpen != null) window.decorView.post { launchInstalledGame() }
    }
    override fun startActivityForResult(intent:Intent, requestCode:Int, options:Bundle?){
        leavingForAction=true
        try{super.startActivityForResult(intent,requestCode,options)}catch(e:RuntimeException){leavingForAction=false;throw e}
    }
    override fun onUserLeaveHint(){super.onUserLeaveHint();if(!leavingForAction)lastOffered=null}
    override fun onPause(){active=false;super.onPause()}
    override fun onStop(){updatePrefs.unregisterOnSharedPreferenceChangeListener(updateListener);super.onStop()}
    private var modConfirmation:AlertDialog?=null
    override fun onDestroy() { modConfirmation?.dismiss();updateDialog?.dismiss();if (live.render === renderer) live.render = null; super.onDestroy() }

    private fun installed(): File? = runCatching {
        File(packageManager.getApplicationInfo(STOCK, 0).sourceDir).takeIf { it.isFile && it.canRead() }
    }.getOrNull()
    // Android retains Unity PlayerPrefs (including FOV) on an in-place package update. A change
    // of pack/priority/branding must not silently move the player into a fresh data sandbox.
    private val global get()=prefs.getBoolean("globalSettings",true)
    private fun freshId()="app.buffer.n1989.mods.local.p"+UUID.randomUUID().toString().replace("-","").take(24)
    private fun target(s:Stack):String {
        if(global)return prefs.getString("lastInstalledGame",null) ?: prefs.getString("separate:${s.branding.id}",null) ?: STUDIO_GAME
        return prefs.getString("isolatedTarget",null) ?: freshId().also { prefs.edit().putString("isolatedTarget",it).apply() }
    }
    private fun visibleGames():List<String> {
        val intent=Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        return packageManager.queryIntentActivities(intent,0).map{it.activityInfo.packageName}.distinct().filter(::studioPackage).sorted()
    }
    private fun canPreserve(id:String,conflict:Boolean=BuildCopy.otherGameSigner(this,id))=
        safeGlobalTarget(prefs.getString("lastInstalledGame",null),id,visibleGames(),BuildCopy.localGame(this,id)!=null,conflict)
    private fun copies(){runCatching{
        val ids=visibleGames();if(ids.isEmpty()){detail("No installed 1989 game copy was found. Nothing was changed. The original game has separate storage.");return}
        val owned=ids.filter{BuildCopy.localGame(this,it)!=null}.toSet()
        val labels=ids.map{id->val label=packageManager.getApplicationLabel(packageManager.getApplicationInfo(id,0));"$label\n$id"+when{ id !in owned->"  ·  different signer";id==prefs.getString("lastInstalledGame",null)->"  ·  selected";else->"" }}
        AlertDialog.Builder(this).setTitle("Installed game copies").setItems(labels.toTypedArray()){_,i->inspectCopy(ids[i])}
            .setNegativeButton("Close",null).show()
    }.onFailure{detail("Could not identify your installed copies. No game was changed.")}}

    /** Android package metadata only. Opening details must never launch a game,
     * read a save or choose a new target (including when only one row matches). */
    private fun inspectCopy(id:String){runCatching{
        require(studioPackage(id))
        val info=packageManager.getPackageInfo(id,0)
        val owned=BuildCopy.localGame(this,id)!=null
        val selected=global && id==prefs.getString("lastInstalledGame",null)
        val dates=java.text.DateFormat.getDateTimeInstance(java.text.DateFormat.MEDIUM,java.text.DateFormat.SHORT)
        fun time(value:Long)=if(value>0) dates.format(java.util.Date(value)) else "Unknown"
        val state=when {
            !owned -> "Different signer. Keep this copy installed. This player cannot select, update or export from it."
            selected -> "Selected for Global settings. No change is needed to keep this target."
            else -> "Signed by this player. Select this copy only if it is the one you played. This changes the target for future updates and supported exports; it does not move saves."
        }
        val dialog=AlertDialog.Builder(this).setTitle("Game copy details")
            .setMessage("Game copy ID: $id\nFirst installed: ${time(info.firstInstallTime)}\nLast app update: ${time(info.lastUpdateTime)}\n\nThese are Android install dates, not save dates.\n\n$state")
            .setNegativeButton("Close",null)
        if(owned && !selected)dialog.setPositiveButton("Select copy"){_,_->
            if(runCatching{BuildCopy.localGame(this,id)!=null}.getOrDefault(false)){
                prefs.edit().putString("lastInstalledGame",id).putBoolean("globalSettings",true).remove("sessionTarget").remove("builtFor").apply();live.say("Existing game selected: $id")
            }else detail("The installed game changed. No copy was selected.")
        }
        dialog.show()
    }.onFailure{detail("This copy could not be identified. No game was selected or opened.")}}
    private fun checkMods(manual:Boolean=false){
        if (manual) live.manualCatalogueResult = true // A check on entry may already be in flight.
        if (live.catalogueBusy) return
        live.catalogueBusy = true
        live.catalogueWorker.execute {
            val result = runCatching { ModUpdates.check(version) }
            Handler(Looper.getMainLooper()).post {
                live.catalogueBusy = false
                val cards = result.getOrNull()?.cards.orEmpty()
                val audit = ModDirectory.compare(cards,lib.items())
                val report = live.manualCatalogueResult
                live.manualCatalogueResult = false
                // Positive results have exactly one count, on the library action. Don't
                // cache another count in the footer: imports and removals can change it.
                val hint = when {
                    !report -> null
                    result.isFailure -> "Mod catalogue unavailable. Your library hasn't changed."
                    audit.any { it.canUpdate } -> null
                    result.getOrNull()?.complete != true -> "Could not check all website listings. Try again online."
                    audit.any { it.different } -> "Website versions differ. See the marked library entries."
                    audit.any { it.website==null } -> "Checked ${audit.size} installed mods. No website version for: "+audit.filter { it.website==null }.joinToString { it.row.manifest.getString("title") }
                    else -> "No newer catalogue versions for your mods."
                }
                val redraw = report || cards != live.cards || hint != live.catalogueHint
                live.cards = cards
                live.catalogueHint = hint
                if (redraw) live.render?.invoke()
            }
        }
    }
    private fun updateMods(id:String?=null){
        val offers=ModUpdates.match(live.catalogue,lib.items()).filter{id==null || it.first.id==id};if(offers.isEmpty()){live.say("That update is no longer available.");return}
        modConfirmation=confirmModUpdates(this,offers.map { (row,r)-> "${row.manifest.getString("title")}: v${row.manifest.getString("version")} → v${r.version}" }) {
            applyOffers(offers)
        }
    }
    private fun applyOffers(offers:List<Pair<Library.Item,ModUpdates.Release>>){
        val c=applicationContext
        work("Updating mods…") { status ->
            val changed=mutableListOf<String>();val failed=mutableListOf<String>()
            for((index,pair) in offers.withIndex()){
                status("Updating mod ${index+1} of ${offers.size}…")
                val (row,next)=pair
                runCatching { ModUpdates.apply(c,lib,pair) }.onSuccess {
                    changed += "${row.manifest.getString("title")}: v${row.manifest.getString("version")} → v${next.version}"
                }.onFailure { failed += row.manifest.getString("title") }
            }
            reportChanges(changed,emptyList(),failed)
        }
    }
    /** Set only after the replacement directory and library order are committed, never on discovery. */
    private fun reportChanges(changed:List<String>,added:List<String>,failed:List<String>):String {
        val other=listOfNotNull(
            added.takeIf { it.isNotEmpty() }?.joinToString(prefix="Added: ",postfix="."),
            failed.takeIf { it.isNotEmpty() }?.joinToString(prefix="Not changed: ",postfix=".")
        ).joinToString("\n")
        if(changed.isEmpty())return other.ifEmpty { "No mods changed." }
        val title=if(changed.size==1) "1 mod updated" else "${changed.size} mods updated"
        val body=listOf(changed.joinToString("\n"),other,"Sign and install the game again to use updated mods.").filter(String::isNotBlank).joinToString("\n\n")
        prefs.edit().remove("builtFor").putString("modReceipt",title).putString("modReceiptDetails",body).apply()
        return if(failed.isEmpty()) "Sign and install the game again to use updated mods." else other
    }
    private fun controlScope(s:Stack)=if(global) "global" else s.branding.id
    private fun stamp(s: Stack) = hash(buildString {
        // Never hand off a staged game from before a player update, including a
        // same-version repair. This invalidates only our cache, not an installed game.
        append("runtime/2/${GameChanges.runtimeRevision(this@ModStudio)}/$version/${installedPlayer.lastUpdateTime}/global:$global\n");append(GameChanges.library(s));append(uriString ?: "installed"); append("\n"); append(target(s))
        val options=BuildOptions(this@ModStudio,controlScope(s));if(s.intro)append("/intro:"+options.intro().stageKey);if(s.optimized)append("/budget:"+options.use("budget"))
        if(MUSIC in s.winners)append(MusicProfile(this@ModStudio,controlScope(s)).stamp())
        if(s.textures)append("\nvisual:").append(SkinProfile.current(this@ModStudio,controlScope(s))?:"original")
        // The six live rows belong to the installed game, not a pending APK edit.
        append("\nlabel:").append(s.branding.name);append("\nicon:").append(s.icon?.let(::hash))
        for ((path, id) in s.winners) {
            val files = s.rows.single { it.id == id }.manifest.getJSONArray("files")
            val row = (0 until files.length()).map { files.getJSONObject(it) }.single { it.getString("path") == path }
            append("\n$path,$id,").append(row.getString("sha256"))
        }
    }.toByteArray())
    // Browsing/updating a library does not require a game source or signing
    // payload. Never open a host asset just to discover there is no staged APK.
    private fun ready(s:Stack):Boolean {
        val built=prefs.getString("builtFor",null)?:return false
        return GameFiles.apk(this).isFile && runCatching { built==stamp(s) }.getOrDefault(false)
    }
    private fun draw() {
        if (isDestroyed || isFinishing) return
        val s = stack()
        val hasInstalled = installed() != null
        val source = when { uriString != null -> "Game APK selected"; hasInstalled -> "Granny found on this phone"; else -> "Original game needed" }
        val receipt=if(global && !live.busy)installedProps(this,target(s)) else null
        // A source URI, cache time or manager draft is not evidence of installation.
        // Check the actual signed copy, using the same diff as the in-game list.
        val unchanged=receipt!=null && receipt.getProperty("profile")=="global" &&
            runCatching { GameChanges.pending(this,receipt,s).isEmpty() }.getOrDefault(false)
        val next = when {
            live.busy -> Next.WORKING
            unchanged -> Next.PLAY
            ready(s) -> Next.INSTALL
            uriString == null && !hasInstalled -> Next.CHOOSE_GAME
            else -> Next.SIGN
        }
        val audit=ModDirectory.compare(live.cards,s.rows)
        val differences=audit.filter { it.different && !it.canUpdate }.associate { it.row.id to "Website v${it.website} · ${it.reason}" }
        val installedId=prefs.getString("lastInstalledGame",null)
        val updateHint=if(global && installedId!=null && installedId==target(s) &&
            prefs.getString("signedBy:$installedId",null)!=version) "To use the new game features, tap Sign Granny and confirm Android’s Update. Keep your existing game installed." else ""
        home.show(s, source, next, live.catalogueHint ?: live.note.ifBlank { updateHint }, prefs.getString("modReceipt",null),
            { detail(prefs.getString("modReceiptDetails",null).orEmpty()) },
            { prefs.edit().remove("modReceipt").remove("modReceiptDetails").apply(); draw() },global,installedId,{ on->prefs.edit().putBoolean("globalSettings",on).remove("builtFor").apply();live.say() },audit.filter { it.canUpdate }.map { it.row.id }.toSet(),differences,{updateMods()},{row->updateMods(row.id)}, ::addMod, { manage(it, s) }, { menu(it, s) }, version, originalIcon.drawable(s.icon,uriString!=null), ::advanced, ::browseMods, { open(PLAYER_REPO) }, ::detail) {
            when (next) { Next.PLAY -> {gameToOpen=target(s);launchInstalledGame()}; Next.CHOOSE_GAME -> pick(SOURCE); Next.SIGN -> sign(s); Next.INSTALL -> requestInstall("game"); Next.WORKING -> Unit }
        }
        if(active && !live.busy && !resultPending) window.decorView.post {
            if(!active || live.busy || resultPending || isDestroyed || isFinishing)return@post
            if(live.nextGame && ready(stack())){live.nextGame=false;requestInstall("game")} else offerUpdate()
        }
    }
    private fun detail(message: String) { AlertDialog.Builder(this).setMessage(message).setPositiveButton("OK", null).show() }
    private fun menu(anchor: View, s: Stack) {
        PopupMenu(this,anchor).apply {
            fun action(title:String,run:()->Unit){menu.add(title).setOnMenuItemClickListener { run();true }}
            action("Installed game copies",::copies);action("Game file"){gameFile(s)};action("Global settings file",::settingsFile);action("Reset game renderer",::resetRenderer);action("Appearance",::appearance)
            action("Updates",::updates);action("Check mod updates"){checkMods(true)};action("Links and help",::links)
        }.show()
    }
    private fun open(url:String){runCatching{startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE))}.onFailure{live.say("No browser is available.")}}
    private fun links(){
        val sites=linkedMapOf("Community mods" to MOD_SITE,"View on GitHub" to PLAYER_REPO, "Website on GitHub" to "https://github.com/bufferclick/1989roto", "Releases" to "https://github.com/bufferclick/1989/releases", "1989 guide" to SITE+"guide/", "Original game on Game Jolt" to "https://gamejolt.com/games/grannylegacy/1011593")
        AlertDialog.Builder(this).setTitle("Links and help").setItems((sites.keys+"How to use 1989").toTypedArray()){_,i->
            sites.values.elementAtOrNull(i)?.let(::open) ?: detail("Add .roto files, tap a mod to reorder it, then sign. Android asks before installing the separate copy. Keep this 1989 installation and its data: it holds your game update key.")
        }.setNegativeButton("Close",null).show()
    }
    private fun settingsGame():String {
        require(global){"Turn Global settings on to access the global game."}
        val id=requireNotNull(prefs.getString("lastInstalledGame",null)){"No global game is selected. Check Installed game copies before signing or importing anything."}
        require(studioPackage(id) && BuildCopy.localGame(this,id)!=null){"The selected same-key game was not found. Nothing was changed."}
        require(runCatching { packageManager.getActivityInfo(android.content.ComponentName(id,SETTINGS_ACTIVITY),0).exported }.getOrDefault(false)){"This installed copy does not offer document transfer. Keep it installed; check Installed game copies rather than creating a new one."};return id
    }
    // The GAME interprets the file, not the player. A new player must not promise
    // merge semantics when the installed host still treats absent entries as defaults.
    private fun supports(id:String,feature:String,value:String)=runCatching {
        val info=requireNotNull(BuildCopy.localGame(this,id)?.applicationInfo)
        packageManager.getResourcesForApplication(info).assets.open("1989-game.properties").use { stream ->
            java.util.Properties().apply { load(stream) }.getProperty(feature)==value
        }
    }.getOrDefault(false)
    private fun supportsMerge(id:String)=supports(id,"settingsTransfer","merge/1")
    private fun supportsReset(id:String)=supports(id,"rendererReset","auto/1")
    private fun resetRenderer(){runCatching{
        val id=settingsGame()
        require(supportsReset(id)){"This installed game cannot reset its renderer from 1989. Keep it installed. Nothing was opened or changed."}
        AlertDialog.Builder(this).setTitle("Reset renderer to Auto?").setMessage("Only the renderer choice in $id will change. This does not open Unity, import a document or change your saves.")
            .setPositiveButton("Reset renderer"){_,_->runCatching{
                require(settingsGame()==id && supportsReset(id)){"The selected game changed. Nothing was reset."}
                startActivityForResult(Intent("app.buffer.n1989.RESET_RENDERER").setClassName(id,SETTINGS_ACTIVITY),GRAPHICS_RESET)
            }.onFailure{detail(it.localizedMessage?:"Could not open the selected game’s repair screen.")}}.setNegativeButton("Cancel",null).show()
    }.onFailure{detail(it.localizedMessage?:"No global game selected.")}}
    private fun settingsFile(){
        val id=runCatching{settingsGame()}.getOrElse{detail(it.localizedMessage?:"Global game unavailable.");return}
        val merge=supportsMerge(id)
        val dialog=AlertDialog.Builder(this).setTitle("Global settings file").setMessage("Selected game: $id\n\nExport supported settings and local progress, including controls and Shop balance. This does not open Unity or change the game. Use a new filename to keep older exports. It is not a full backup.\n\n"+if(merge)"Import changes entries present in your document at the next cold launch. Other settings are kept." else "Export only: this older game can erase settings missing from an imported document.")
            .setPositiveButton("Export"){_,_->documentGame=id;runCatching{startActivityForResult(Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE,"global.settings"),SETTINGS_SAVE)}.onFailure{live.say("Android Files is unavailable.")}}
            .setNegativeButton("Cancel",null)
        if(merge)dialog.setNeutralButton("Import"){_,_->documentGame=id;pick(SETTINGS_LOAD)};dialog.show()
    }
    private fun transferSettings(uri:Uri,save:Boolean){
        runCatching{
            val expected=documentGame;documentGame=null;val id=settingsGame()
            require(id==expected && (save || supportsMerge(id))){"The selected game changed or cannot safely merge this file. Nothing was transferred."}
            val i=Intent(if(save)"app.buffer.n1989.EXPORT_GLOBAL" else "app.buffer.n1989.IMPORT_GLOBAL").setClassName(id,SETTINGS_ACTIVITY).setData(uri)
            i.putExtra("supportsBetterControls",true);if(save)BetterLayout.savedGlobal(this)?.let{ i.putExtra("betterControls",it) }
            i.clipData=android.content.ClipData.newRawUri("global.settings",uri);i.addFlags(if(save) Intent.FLAG_GRANT_WRITE_URI_PERMISSION else Intent.FLAG_GRANT_READ_URI_PERMISSION)
            startActivityForResult(i,SETTINGS_TRANSFER)
        }.onFailure{live.say(it.localizedMessage?:"Cannot open the global game's settings.")}
    }
    private fun appearance(){
        val choices=arrayOf("System","Light","Dark"); val idx=choices.indexOf(prefs.getString("theme","System"))
        AlertDialog.Builder(this).setTitle("Appearance").setSingleChoiceItems(choices,idx){d,i->d.dismiss();prefs.edit().putString("theme",choices[i]).apply();recreate()}.setNegativeButton("Cancel",null).show()
    }
    private fun advanced(){
        val icon=when(identity.iconMode){"stock"->"Original game";"custom"->"Your image";else->if(stack().icon==null)"Original game" else "Mod artwork"}
        AlertDialog.Builder(this).setTitle("Advanced settings").setItems(arrayOf("App name: ${stack().branding.name}", "App icon: $icon")){_,i->
            if(i==0){
                val edit=EditText(this).apply {setSingleLine();hint="Blank: use mod or original name";setText(identity.name)}
                val d=AlertDialog.Builder(this).setTitle("Game app name").setView(edit).setPositiveButton("Apply",null).setNeutralButton("Original game"){_,_->identity.useName("Granny: Legacy");live.say()}.setNegativeButton("Cancel",null).show()
                d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {runCatching {identity.useName(edit.text.toString().trim())}.onSuccess{d.dismiss();live.say()}.onFailure{edit.error=it.message}}
            }else AlertDialog.Builder(this).setTitle("Game app icon").setItems(arrayOf("Use mod icon", "Use original game icon", "Choose image")){_,k->if(k==2)pick(ICON_PICK) else {identity.useIcon(if(k==0)"mod" else "stock");live.say()}}.setNegativeButton("Cancel",null).show()
        }.setNegativeButton("Close",null).show()
    }
    private fun updates(){
        val auto=Updates.automatic(this);val ready=Updates.pending(this)!=null
        val dlg=AlertDialog.Builder(this).setTitle("1989 updates").setMessage("Installed: $version\n${Updates.message(this)}")
            .setPositiveButton(if(ready)"Update" else "Check now"){_,_->if(ready)requestInstall("update")else checkUpdate(true)}
            .setNeutralButton(if(auto)"Turn auto-check off" else "Turn auto-check on"){_,_->
                val saved=Updates.toggle(this,false)
                live.say(if(!saved)"Could not save the automatic check setting." else if(auto)"Automatic checks off." else "Automatic checks on.")
            }.setNegativeButton("Close",null);dlg.show()
    }
    private fun checkUpdate(manual:Boolean){
        if(manual){
            manualOffer=true;lastOffered=null
            Updates.enqueue(this,true){runOnUiThread{
                if(active && !isDestroyed && !isFinishing && Updates.available(this)==null)detail(Updates.message(this))
                offerUpdate();manualOffer=false
            }}
        }else Updates.enqueue(this,false)
        offerUpdate()
    }
    private fun offerUpdate(){
        if(!active || resultPending || live.busy || live.nextGame || afterAllow!=null || gameToOpen!=null || isFinishing || isDestroyed)return
        val offer=Updates.available(this)
        if(offer==null){updateDialog?.dismiss();return}
        if(!manualOffer && !Updates.automatic(this) && updateDialog==null)return
        val showing=updateDialog
        if(showing==null && offer.digest==lastOffered)return
        val dialog=showing ?: AlertDialog.Builder(this).setTitle(R.string.player_update_available)
            .setMessage("Checking update…").setPositiveButton("Update",null).setNegativeButton("Later",null).create().also { d ->
                updateDialog=d;d.setOnDismissListener { if(updateDialog===d)updateDialog=null;manualOffer=false };d.show()
            }
        lastOffered=offer.digest
        val ready=Updates.pending(this)==offer
        val retry=!ready && Updates.retryable(this,offer)
        dialog.setMessage(when {
            ready -> "Version ${offer.version} is downloaded and verified. Android will ask before updating this app."
            retry -> "Version ${offer.version} is available. ${Updates.message(this)}"
            else -> "Downloading and verifying 1989 v${offer.version}… You can keep using the app."
        })
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).apply {
            text=if(retry)"Retry" else "Update";isEnabled=ready || retry
            setOnClickListener {
                if(Updates.available(this@ModStudio)!=offer){offerUpdate();return@setOnClickListener}
                if(Updates.pending(this@ModStudio)==offer){dialog.dismiss();requestInstall("update")}
                else if(retry){isEnabled=false;checkUpdate(true)}
            }
        }
    }
    private fun requestInstall(kind:String){
        if(resultPending || !active || live.busy)return
        installKind=kind
        try {
            if(!packageManager.canRequestPackageInstalls()){
                val settings=Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:$packageName"))
                try {resultPending=true;startActivityForResult(settings,ALLOW)}
                catch(_:android.content.ActivityNotFoundException){
                    resultPending=false;installKind=null
                    live.say("APK verified. Open your phone’s Settings → Install unknown apps, allow 1989 if you choose, then return here to install. No game or player was replaced.")
                };return
            }
            if(kind=="update"){installKind=null;Updates.install(this){live.say(it)};return}
            require(ready(stack())){"Your selection changed. Sign the game again."}
            val id=target(stack());require(!global || canPreserve(id)){"The selected game or signer changed. Keep it installed and check Installed game copies. Nothing was installed."}
            prefs.edit().putString("installTarget",id).putBoolean("installGlobal",global).apply()
            resultPending=true;startActivityForResult(GameFiles.intent(this),INSTALL_GAME)
        }catch(e:Exception){resultPending=false;installKind=null;live.say(e.localizedMessage?:"The Android installer could not open.")}
    }
    private fun launchInstalledGame() {
        val id=gameToOpen ?: return
        // An installer result and even onPostResume can precede return of window focus.
        // Hand off to the game once, after both events, rather than racing the installer.
        if(!active || !hasWindowFocus() || isFinishing || isDestroyed)return
        gameToOpen=null
        val fresh=justInstalled==id;justInstalled=null
        runCatching {
            require(studioPackage(id) && BuildCopy.localGame(this,id)!=null)
            val launch=requireNotNull(packageManager.getLaunchIntentForPackage(id))
            val component=requireNotNull(launch.component);require(component.packageName==id)
            // Package replacement kills the old process, but a launcher intent
            // can restore its old task, including a suspended Unity activity.
            // Only reset the activity stack of THIS confirmed, privately signed
            // game, and only when its affinity is its own package. No app data,
            // saved preferences, installed package or other task is removed.
            if(fresh && packageManager.getActivityInfo(component,0).taskAffinity==id)
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
            startActivity(launch)
        }.onFailure { live.say("Game installed. Open the signed game from your launcher.") }
    }
    private fun gameFile(s: Stack) {
        val original = when { uriString != null -> "Using the APK you chose in Files."; installed() != null -> "Using the installed Granny: Legacy."; else -> "No original APK selected." }
        val device=android.os.Build.SUPPORTED_ABIS.orEmpty()
        val platform="Android ${android.os.Build.VERSION.RELEASE} (API ${android.os.Build.VERSION.SDK_INT}); ${cacheDir.usableSpace/1_000_000} MB free internally."
        val abi=if(device.any{it=="arm64-v8a" || it=="armeabi-v7a"}) "Android reports a matching ARM CPU type." else "Android does not report an ARM CPU type for this game."
        val dialog = AlertDialog.Builder(this).setTitle("Game file").setMessage("$original\n\nSupported game: Mobile 1.3.3. Your original and its saves stay separate.\n\n$platform $abi Signing verifies an APK; playing it also requires the game’s OpenGL ES 3 renderer.\n\nGame copy ID: ${target(s)}. ${if(global) "Global settings targets this package. Only an in-place Android Update retains its private data." else "This sign uses an isolated game with new saves."}")
            .setPositiveButton("Choose original APK") { _, _ -> pick(SOURCE) }.setNegativeButton("Close", null)
        if (uriString != null && installed() != null) dialog.setNeutralButton("Use installed game") { _, _ -> remember(null); live.say() }
        dialog.show()
    }

    private fun browseMods()=startActivity(Intent(this,ModBrowserActivity::class.java))
    private fun addMod() {
        AlertDialog.Builder(this).setTitle("Add mod").setItems(arrayOf("Choose .roto files", "Published mods")){_,i->
            when(i){0->pick(MODS);1->browseMods()}
        }.setNegativeButton("Cancel",null).show()
    }
    private fun manage(row: Library.Item, s: Stack) {
        val reference=ReferencePacks.contains(row.manifest)
        val options = mutableListOf<String>()
        if(!reference) options.add(if (row.on) "Turn off" else "Turn on")
        if (s.rows.first().id != row.id) options.add("Move up")
        if (s.rows.last().id != row.id) options.add("Move down")
        if(s.winners[TEXTURES]==row.id)options.add("Choose Granny visual")
        if(s.winners[MUSIC]==row.id)options.add("Edit music tracks")
        if(s.winners[BETTER]==row.id)options.add("Edit controls in game")
        options.add("Mod details"); options.add("Remove mod")
        AlertDialog.Builder(this).setTitle(row.manifest.getString("title")).setItems(options.toTypedArray()) { _, i ->
            when (options[i]) {
                "Remove mod" -> AlertDialog.Builder(this).setMessage("Remove this mod from 1989? Any original file you selected stays untouched.")
                    .setPositiveButton("Remove") { _, _ -> lib.edit(row.id, "remove"); live.say() }.setNegativeButton("Cancel", null).show()
                "Move up", "Move down" -> { lib.edit(row.id,if(options[i]=="Move up")"up" else "down");live.say() }
                "Edit music tracks" ->startActivity(Intent(this,MusicActivity::class.java).putExtra("profile",controlScope(s)).putExtra("game",target(s)))
                "Choose Granny visual" ->startActivity(Intent(this,TexturesActivity::class.java).putExtra("profile",controlScope(s)))
                "Edit controls in game" -> {
                    val id=target(s);val props=installedProps(this,id)
                    if(props?.getProperty("format")=="runtime/2" && props.getProperty("better")=="true"){gameToOpen=id;launchInstalledGame()}
                    else detail("Update this game once with Better Controls enabled. Then use Mod Menu → Better Controls → Settings, or Pause → Controls Positioning. Later layout saves do not need signing.")
                }
                "Mod details" -> {
                    val files = row.manifest.getJSONArray("files")
                    val lines = (0 until files.length()).map { files.getJSONObject(it).getString("path") }.map { path ->
                        if (reference) return@map "$path: for the separate reader, not applied to Granny"
                        if (path == "overlay/start/credits.json") return@map "Quiet startup is now built in."
                        if (path == LIBRARY_ICON) return@map "Library icon (display only)"
                        val state = when { !row.on -> "Off"; s.winners[path] == row.id -> "In use"; else -> "Skipped — a higher mod sets this" }
                        "${slots.getValue(path)}: $state"
                    }
                    detail("By ${row.manifest.getString("creator")}\n" + lines.joinToString("\n") + "\n\nMod ID: ${row.id} · v${row.manifest.getString("version")}\nBundle ID: ${row.bundle ?: "legacy-"+Library.legacyKey(row.manifest)}")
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
    private fun reviewFiles(files:List<Uri>){
        if(live.busy)return
        live.busy=true;live.say("Checking mods…")
        val c=applicationContext
        live.worker.execute {
            val ready=mutableListOf<Pair<File,Library.FileOffer>>();val failed=mutableListOf<String>()
            for(u in files)runCatching {
                require(u.scheme=="content");val f=File.createTempFile("picked-",".roto",c.cacheDir)
                try {
                    requireNotNull(c.contentResolver.openInputStream(u)).use{src->f.outputStream().use{out->PackageFormat.transfer(src,out,PackageFormat.MAX_ARCHIVE)}}
                    ready+=f to lib.review(f,Packs::validate)
                }catch(e:Exception){f.delete();throw e}
            }.onFailure { failed+=it.localizedMessage ?: "Invalid pack" }
            runOnUiThread {
                live.busy=false
                fun discard(){ready.forEach{it.first.delete()}}
                if(isDestroyed || isFinishing){discard();live.say("Import cancelled.");return@runOnUiThread}
                fun apply(){work("Importing mods…") {
                    val added=mutableListOf<String>();val changed=mutableListOf<String>()
                    try {for((file,offer) in ready)runCatching {
                        val old=offer.current
                        if(old==null){lib.install(file,Packs::validate);added+="${offer.title} v${offer.version}"}
                        else{lib.update(file,old,requireNotNull(offer.bundle),offer.version,Packs::validate);changed+=revision(offer.title,old,offer.version)}
                    }.onFailure{failed+=it.localizedMessage ?: "Invalid pack"};reportChanges(changed,added,failed)} finally{discard()}
                }}
                val replacing=ready.mapNotNull{(_,o)->o.current?.let {revision(o.title,it,o.version)}}
                if(replacing.isEmpty())apply() else {
                    live.say("Review the selected updates.")
                    modConfirmation=confirmModUpdates(this,replacing,onDecline={discard();live.say("Import cancelled. Your library hasn't changed.")},accepted=::apply)
                }
            }
        }
    }
    private fun sign(s: Stack) {
        fun start() {
            val c = applicationContext; val uri = uriString?.let(Uri::parse); val file = if (uri == null) installed() else null
            val id = target(s); val mark = stamp(s); val shared=global;val scope=controlScope(s);val cards=live.cards.toList()
            work("Preparing game copy…") { status ->
                prefs.edit().remove("builtFor").remove("savedFor").apply()
                val source: () -> InputStream = { if (uri != null) requireNotNull(c.contentResolver.openInputStream(uri)) else requireNotNull(file).inputStream() }
                var stage="Reading the selected mods…"
                fun step(text:String){stage=text;prefs.edit().putString("signStage",text).commit();status(text)}
                try {
                    step(stage)
                    BuildCopy.build(c, source, StudioPlan(c, s.copy(branding = s.branding.copy(id = id)),shared,scope,cards), ::step)
                    step("Preparing the verified installer…")
                    Files.move(BuildCopy.output(c).toPath(),GameFiles.apk(c).toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING)
                    prefs.edit().putString("builtFor",mark).apply();live.nextGame=true;""
                } catch(e:Exception){throw IllegalStateException(signingFailure(stage,e),e)}
                catch(e:OutOfMemoryError){throw IllegalStateException(signingFailure(stage,e),e)}
                catch(e:LinkageError){throw IllegalStateException(signingFailure(stage,e),e)}
                finally{prefs.edit().remove("signStage").commit()}
            }
        }
        fun keepOldCopy() {
            // An earlier manager may still own an installed game with this ID. Do not uninstall it,
            // borrow its key, or silently rewrite the author's ID. Remember an explicitly chosen alternate.
            val conflict = runCatching { BuildCopy.otherGameSigner(this, target(s)) }.getOrElse {
                live.say("Couldn't check the installed game copy. No APK was changed."); return
            }
            if(global){
                val id=target(s);val safe=runCatching{canPreserve(id,conflict)}.getOrElse{detail("Could not check the installed games. Nothing was signed.");return}
                if(!safe){
                    AlertDialog.Builder(this).setTitle("Check your game copy first").setMessage("Global settings must update the copy that holds your progress. Cannot confirm that copy: $id. No new copy was made. Choose an existing same-key copy, or cancel and keep the installed games.")
                        .setPositiveButton("Installed game copies"){_,_->copies()}.setNegativeButton("Cancel",null).show();return
                }
            }
            if (!conflict) { start(); return }
            AlertDialog.Builder(this).setTitle("Keep your existing game?")
                .setMessage("Another installation signed the game with this ID. Make a separate copy with new saves instead? Your existing game and its saves stay as they are.")
                .setPositiveButton("Make separate copy") { _, _ ->
                    val fresh = "app.buffer.n1989.mods.local.p" + UUID.randomUUID().toString().replace("-", "").take(20)
                    prefs.edit().putString("isolatedTarget",fresh).apply();start()
                }.setNegativeButton("Cancel", null).show()
        }
        if (s.count == 0) AlertDialog.Builder(this).setTitle("Sign without mods?").setMessage("This signs the game with built-in menus and quiet startup. Global settings updates the selected copy in place; the original game stays separate.")
            .setPositiveButton("Sign plain copy") { _, _ -> keepOldCopy() }.setNegativeButton("Cancel", null).show()
        else keepOldCopy()
    }
    private fun remember(uri: Uri?) {
        val old = uriString; prefs.edit().putString("uri", uri?.toString()).apply()
        if (old != null && old != uri?.toString()) runCatching { contentResolver.releasePersistableUriPermission(Uri.parse(old), Intent.FLAG_GRANT_READ_URI_PERMISSION) }
    }
    private fun pick(code: Int) {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(if(code==ICON_PICK)"image/*" else "*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, code == MODS)
        runCatching { startActivityForResult(i, code) }.onFailure { live.say("Android Files is unavailable.") }
    }
    @Deprecated("System document picker") override fun onActivityResult(code: Int, result: Int, data: Intent?) {
        super.onActivityResult(code, result, data)
        if(code==GRAPHICS_RESET){detail(if(result==RESULT_OK)"Renderer reset to Auto. Saves were not changed." else "This game did not confirm a reset. Older signed games do not have the repair action. Nothing was cleared.");return}
        if(code==SETTINGS_TRANSFER){
            val message=data?.getStringExtra("message")?:"Settings transfer cancelled."
            val profile=data?.getStringExtra("betterControls")
            if(result==RESULT_OK && profile!=null){
                val saved=runCatching{require(profile.length<=2048);BetterLayout.read(this,"global",profile).save(this)}.getOrDefault(false)
                live.say(if(saved) if(data?.getBooleanExtra("liveLayout",false)==true) "$message Better Controls will load without signing." else "$message Better Controls preset restored for the next game update." else "$message The Better Controls layout could not be saved.")
            }else if(result==RESULT_OK && message.startsWith("Saved global.settings.") && data?.getBooleanExtra("exportedBetterControls",false)!=true && BetterLayout.savedGlobal(this)!=null){
                live.say("Supported game settings were exported. This file does not include the separate Better Controls build preset. Keep your earlier exports.")
            }else live.say(message)
            return
        }
        if(code==ALLOW){
            resultPending=false;val kind=installKind;installKind=null
            if(kind!=null && packageManager.canRequestPackageInstalls()){afterAllow=kind;window.decorView.post {if(active && afterAllow==kind){afterAllow=null;requestInstall(kind)}}} else live.say("Installation not allowed. You can try again when ready.");return
        }
        if(code==INSTALL_GAME){resultPending=false;installKind=null
            val id=prefs.getString("installTarget",null);val shared=prefs.getBoolean("installGlobal",global && id!=prefs.getString("isolatedTarget",null));prefs.edit().remove("installTarget").remove("installGlobal").apply()
            if(result==RESULT_OK && id!=null && studioPackage(id) && runCatching{BuildCopy.localGame(this,id)!=null}.getOrDefault(false)){if(shared)prefs.edit().putString("lastInstalledGame",id).putString("signedBy:$id",version).remove("sessionTarget").apply() else if(id==prefs.getString("isolatedTarget",null))prefs.edit().remove("isolatedTarget").apply();GameFiles.apk(this).delete();prefs.edit().remove("builtFor").apply();justInstalled=id;gameToOpen=id;live.say("Game copy installed.");window.decorView.post {launchInstalledGame()}}
            else {
                val reason=when(val code=data?.getIntExtra("android.intent.extra.INSTALL_RESULT",0) ?: 0){
                    -4 -> "Android reported insufficient install space."
                    -7 -> "Android reported a different installed signer. Keep the installed game."
                    -113 -> "Android reported no matching CPU architecture for this ARM game."
                    0 -> "Android did not confirm installation."
                    else -> "Android installer result: $code."
                }
                live.say("Game signed. $reason Tap Install game to try again.")
            };return
        }
        if (result != RESULT_OK || data == null) return
        val c = applicationContext
        if (code == MODS) {
            val clip = data.clipData; val count = clip?.itemCount ?: 1
            if (count !in 1..16) { live.say("Choose up to 16 mods at once."); return }
            val files = (clip?.let { a -> (0 until count).mapNotNull { a.getItemAt(it).uri } } ?: listOfNotNull(data.data)).distinct()
            reviewFiles(files); return
        }
        val uri = data.data?.takeIf { it.scheme == "content" } ?: return
        when (code) {
            SETTINGS_SAVE,SETTINGS_LOAD ->transferSettings(uri,code==SETTINGS_SAVE)
            SOURCE -> runCatching { contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION); work("Checking original game…") { try { originalIcon.fromDocument(uri);remember(uri);"" } catch(e:Exception){if(uriString!=uri.toString())runCatching { c.contentResolver.releasePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) };throw e} } }
                .onFailure { live.say("Choose a local APK in Android Files.") }
            ICON_PICK -> work("Preparing app icon…"){identity.readIcon(uri);"Game icon changed. Sign again to use it."}
        }
    }
}
