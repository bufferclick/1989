package app.buffer.n1989.studio

import android.app.Activity
import android.os.Build
import android.text.TextUtils
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.widget.*
import app.buffer.n1989.DeskUi
import app.buffer.n1989.Library
import app.buffer.n1989.R

internal enum class Next { CHOOSE_GAME, SIGN, WORKING, INSTALL, PLAY }

/** The player sees a library and one next step. Pickers and advanced actions live off this screen. */
internal class PlayerHome(private val activity: Activity, private val artwork: ModArtwork) {
    private val ui = DeskUi(activity)

    fun show(stack: Stack, source: String, next: Next, message: String,
             receipt:String?, receiptDetails:()->Unit, dismissReceipt:()->Unit,
             global:Boolean, selectedGame:String?, toggleGlobal:(Boolean)->Unit, updatableIds:Set<String>, differences:Map<String,String>, applyUpdates:()->Unit, updateOne:(Library.Item)->Unit,
             add: () -> Unit, manage: (Library.Item) -> Unit, more: (View) -> Unit,
             version: String, preview: android.graphics.drawable.Drawable?, editBrand: () -> Unit, browse: () -> Unit, viewRepo: () -> Unit, details: (String) -> Unit, proceed: () -> Unit) {
        val previousY = activity.findViewById<ScrollView>(android.R.id.list)?.scrollY ?: 0
        val busy = next == Next.WORKING
        val page = ui.col().apply { setBackgroundColor(ui.white) }
        if (Build.VERSION.SDK_INT >= 35) page.setOnApplyWindowInsetsListener { v, insets ->
            val edges = insets.getInsets(android.view.WindowInsets.Type.systemBars() or android.view.WindowInsets.Type.displayCutout())
            v.setPadding(edges.left, edges.top, edges.right, edges.bottom); insets
        }
        val bar = ui.row().apply { setBackgroundColor(0xff111111.toInt()); ui.pad(this, 16, 4) }
        page.addView(bar, MATCH_PARENT, ui.dp(56))
        bar.addView(ui.glyph(R.drawable.wordmark, -1).apply {
            contentDescription = "1989"; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_YES
        }, ui.dp(70), ui.dp(34))
        ui.gap(bar, 8); bar.addView(ui.text(version, 16, -1, ui.bold)); ui.gap(bar, 8)
        bar.addView(ui.text("made by Buffer", 13, 0xffcccccc.toInt()))
        bar.addView(View(activity), LinearLayout.LayoutParams(0, 1, 1f))
        val menu = ImageButton(activity).apply {
            setImageResource(R.drawable.ic_more_horiz); setColorFilter(-1)
            background = ui.face(0xff111111.toInt(), dark = true); contentDescription = "More options"
            isEnabled = !busy; setOnClickListener { more(it) }
        }
        bar.addView(menu, ui.dp(48), ui.dp(48))

        val scroll = ScrollView(activity).apply { id = android.R.id.list; isFillViewport = true }
        page.addView(scroll, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
        val body = ui.col().apply { ui.pad(this, 20, 18, 12) }; scroll.addView(body)
        val sourceLine = ui.row(); body.addView(sourceLine)
        sourceLine.addView(ui.glyph(R.drawable.ic_sports_esports, ui.muted), ui.dp(20), ui.dp(20))
        ui.gap(sourceLine, 8); sourceLine.addView(ui.text(source, 14, ui.muted))
        ui.gap(body, 20)
        androidx.core.view.ViewCompat.setAccessibilityHeading(ui.body(body,"Advanced settings",13,ui.muted),true)
        body.addView(Switch(activity).apply {
            text="Global settings"; isChecked=global; isEnabled=!busy; minimumHeight=ui.dp(48)
            setOnCheckedChangeListener { _,on -> toggleGlobal(on) }
        },MATCH_PARENT,-2)
        ui.body(body,when {
            !global -> "Next sign makes an isolated game. Your global game stays untouched."
            selectedGame == null -> "No signed game is selected. A first Install starts with separate saves; it cannot copy progress from the original game. This switch is not a backup."
            else -> "Selected: $selectedGame\nTo keep this copy’s progress, Android must say Update. If it says Install, cancel. This switch is not a backup."
        },13,ui.muted)
        val identity=ui.row().apply { ui.pad(this,0,6); minimumHeight=ui.dp(62) };body.addView(identity)
        identity.addView(ImageView(activity).apply {
            scaleType=ImageView.ScaleType.FIT_CENTER
            if(preview!=null)setImageDrawable(preview) else {setImageResource(R.drawable.ic_sports_esports);setColorFilter(ui.muted)}
            contentDescription=if(preview!=null) "Signed game icon" else "Original icon available after selecting the game"
        },ui.dp(46),ui.dp(46));ui.gap(identity,12)
        val gameName=ui.col();identity.addView(gameName,ui.stretch())
        gameName.addView(ui.text(stack.branding.name,18,ui.ink,ui.bold).apply { maxLines=2;ellipsize=TextUtils.TruncateAt.END })
        ui.body(gameName,"Signed game name and icon",13,ui.muted);ui.gap(identity,6)
        ui.button(identity,"Edit",compact=true,enabled=!busy,onClick=editBrand).contentDescription="Edit game name and icon"
        ui.rule(body);ui.gap(body,16)
        val heading = ui.row(); body.addView(heading)
        val count = stack.rows.size
        heading.addView(ui.text(if (count == 1) "1 mod loaded" else "$count mods loaded", 23, ui.ink, ui.bold)
            .apply { androidx.core.view.ViewCompat.setAccessibilityHeading(this,true) }, ui.stretch())
        ui.gap(heading, 8)
        ui.button(heading, "Add mod", compact = true, iconRes = R.drawable.ic_add, enabled = !busy, onClick = add)
        ui.gap(body, 10)
        val updates = updatableIds.size
        if (updates > 0) {
            val label = activity.resources.getQuantityString(R.plurals.mods_can_be_updated, updates, updates)
            val offers=ui.row();body.addView(offers)
            offers.addView(ui.text(label,16,ui.ink).apply { accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE },ui.stretch())
            ui.button(offers,"Update all",compact=true,enabled=!busy,onClick=applyUpdates)
            ui.gap(body, 8)
        }
        if(differences.isNotEmpty())ui.body(body,"Website version differs for ${differences.size} installed ${if(differences.size==1) "mod" else "mods"}. No automatic replacement.").accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE
        if (count == 0) {
            ui.body(body, "Browse the catalogue or choose a .roto file to get started.")
        } else {
            for (row in stack.rows) {
                val used = row.id in stack.winners.values
                val state = when { ReferencePacks.contains(row.manifest) -> "Reference only"; !row.on -> "Off"; used -> "In use"; else -> "Skipped" }
                val title = row.manifest.getString("title")
                val byline = "By ${row.manifest.getString("creator")}"
                val duplicate = stack.rows.count { it.manifest.getString("title") == title } > 1
                val notice = if (row.id in updatableIds) activity.getString(R.string.mod_update_available) else differences[row.id]
                ui.rule(body)
                val item = ui.row().apply {
                    minimumHeight = ui.dp(62); background = ui.face(ui.white); ui.pad(this, 1, 8)
                    contentDescription = listOfNotNull(title, row.id.takeIf { duplicate }, byline, state, notice).joinToString(", ")
                    isFocusable = true; isEnabled = !busy; setOnClickListener { manage(row) }
                }
                item.addView(artwork.badge(row, ui), ui.dp(40), ui.dp(40)); ui.gap(item, 10)
                val name = ui.col(); item.addView(name, ui.stretch())
                name.addView(ui.text(title, 17, if (used) ui.ink else ui.muted, if (used) ui.bold else ui.normal))
                name.addView(ui.text(byline, 13, ui.muted).apply { maxLines = 1; ellipsize = TextUtils.TruncateAt.END })
                if (duplicate) ui.body(name, row.id, 12)
                if (notice != null && row.id !in updatableIds) {
                    ui.gap(name, 3)
                    val badge = ui.text(notice, 11, activity.getColor(R.color.player_update_ink), ui.bold)
                    badge.background = ui.shape(activity.getColor(R.color.player_update_paper), 3)
                    ui.pad(badge, 6, 2)
                    // Status, not an action. TalkBack hears it once in the row description.
                    name.addView(badge, LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT)
                }
                ui.gap(item, 8); item.addView(ui.text(state, 13, ui.muted))
                ui.gap(item, 8); item.addView(ui.glyph(R.drawable.ic_arrow_forward, ui.muted), ui.dp(16), ui.dp(16))
                for (i in 0 until item.childCount) item.getChildAt(i).importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
                body.addView(item)
                if(row.id in updatableIds){
                    val offer=ui.button(body,activity.getString(R.string.mod_update_available),compact=true,enabled=!busy){updateOne(row)}
                    offer.contentDescription="Review update: $title";offer.setTextColor(activity.getColor(R.color.player_update_ink));offer.background=ui.shape(activity.getColor(R.color.player_update_paper),3)
                    (offer.layoutParams as LinearLayout.LayoutParams).apply{marginStart=ui.dp(51);bottomMargin=ui.dp(5)}
                }
            }
            ui.rule(body)
        }

        ui.gap(body, 12)
        ui.button(body, "View on GitHub", enabled = !busy, onClick = viewRepo)

        ui.rule(page)
        val footer = ui.col().apply { ui.pad(this, 20, 12, 16) }; page.addView(footer)
        // Fixed above the sign action, not buried at the end of a long library.
        // It survives catalogue refreshes, rotation and even a process restart.
        if(receipt!=null){
            val row=ui.row();footer.addView(row)
            val text=ui.text(receipt,16,ui.ink,ui.bold).apply {
                accessibilityLiveRegion=View.ACCESSIBILITY_LIVE_REGION_POLITE
            }
            row.addView(text,ui.stretch());ui.button(row,"Details",compact=true,onClick=receiptDetails)
            ui.button(row,"Dismiss",compact=true,onClick=dismissReceipt)
        }
        val hint = message.ifBlank { when (next) {
            Next.CHOOSE_GAME -> "Select the original Granny: Legacy 1.3.3 APK to continue."
            Next.INSTALL -> "Your signed game is ready."
            else -> ""
        } }
        if (hint.isNotBlank()) {
            ui.body(footer, hint, 14, ui.ink).apply {
                accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
                maxLines = 3; ellipsize = TextUtils.TruncateAt.END
                if (!busy) setOnClickListener { details(hint) }
            }
            ui.gap(footer, 8)
        }
        if (busy) {
            footer.addView(ProgressBar(activity, null, android.R.attr.progressBarStyleHorizontal).apply {
                isIndeterminate = true; contentDescription = "Working"
            }, MATCH_PARENT, ui.dp(6))
        } else {
            val label = when (next) {
                Next.CHOOSE_GAME -> "Choose original APK"
                Next.PLAY -> "Play installed game"
                Next.INSTALL -> "Install game"
                Next.SIGN -> "Sign Granny with ${stack.countText}"
                Next.WORKING -> error("No action while working")
            }
            if (next == Next.SIGN) {
                ui.text("Don't have any ROTO mods? Browse: 1989 mods", 14, ui.ink).apply {
                    val t=android.text.SpannableString(text);val start=t.toString().lastIndexOf("1989 mods")
                    t.setSpan(android.text.style.UnderlineSpan(),start,t.length,0);text=t
                    minimumHeight=ui.dp(48);isFocusable=true;setOnClickListener{browse()};footer.addView(this)
                }
            }
            ui.button(footer, label, primary = true, onClick = proceed)
        }
        activity.setContentView(page)
        scroll.post { scroll.scrollTo(0, previousY) }
    }
}
