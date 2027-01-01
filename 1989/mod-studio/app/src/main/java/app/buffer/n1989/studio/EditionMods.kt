package app.buffer.n1989.studio

import app.buffer.n1989.PackageFormat
import app.buffer.n1989.ManagerOffer

/** Display copy is local. Only the issued, compatible batch authorizes a file;
 * there are no built-in archives, draft URLs or automatic first installs. */
internal object EditionMods {
    private data class Info(val family:String,val title:String,val category:String,val description:String)
    private const val BETTER="buffer.better-controls"
    private const val BETTER_FAMILY="bb038577-0a46-4b75-baa8-6a6459fca4dd"
    private val known=mapOf(
        BETTER to Info(BETTER_FAMILY,"Better Controls","Gameplay","Place the six controls at gameplay size. Tap a face for size and opacity, or reset to the defaults."),
        "buffer.dynamic-joystick" to Info("2940ff72-0ee1-4a08-a46a-703f5d164ef6", "Dynamic Joystick", "Gameplay", "Touch the ordinary stick to walk, or place it under your finger by starting a movement drag in your zone. The default is the bottom-left quarter of the game."),
        "buffer.no-annoying-controls" to Info("9b82ea7b-fa3b-46e0-80de-9ad77fe12ec2", "No Annoying Controls", "Gameplay", "Hold and drag a gameplay button without steering the camera. The first look finger keeps camera control; other fingers can walk and press buttons."),
        "buffer.custom-music" to Info("5ad68a54-02c9-4141-ad86-cec58771c4dd", "Custom Music", "Gameplay",
            "Choose separate song files for the title, ordinary gameplay and chase in Mod Menu. Optionally include spider encounters. Sign again to apply your tracks."),
        "buffer.unlock-all" to Info("8875e11d-5a4b-4656-aa0a-7b8d7c1f12e4", "Unlock All", "Gameplay",
            "Unlock missing inventory colours and local coin-shop items in this signed game. Open Mod Menu → Unlock All. Your coins and equipped colours stay unchanged.")
    )
    fun join(site:List<ModDirectory.Card>, issued:List<ModUpdates.Release>, player:String):List<ModDirectory.Card> {
        // Pages can still offer 1.0 while the authenticated official release
        // register has 1.1. Only supersede a verified older card in this exact
        // family. Never turn an unavailable or conflicting listing into an install.
        val cards=site.map { card ->
            val old=card.release
            val next=issued.singleOrNull { it.id==BETTER && it.bundle==BETTER_FAMILY && it.listing==null }
            if(card.key==BETTER && old?.id==BETTER && old.bundle==BETTER_FAMILY && old.listing==null &&
                card.version==old.version && next!=null && ManagerOffer.editionCode(next.minimum)>=26023 &&
                ManagerOffer.editionCode(player)>=ManagerOffer.editionCode(next.minimum) &&
                PackageFormat.versionCode(next.version)>PackageFormat.versionCode(old.version))
                card.copy(description=known.getValue(BETTER).description,version=next.version,release=next,family=next) else card
        }
        val extra=issued.mapNotNull { r->
            val info=known[r.id] ?: return@mapNotNull null
            if(r.bundle!=info.family || r.listing!=null || ManagerOffer.editionCode(r.minimum)<26020 ||
                site.any{it.key==r.id || it.family?.bundle==r.bundle})return@mapNotNull null
            val ok=ManagerOffer.editionCode(player)>=ManagerOffer.editionCode(r.minimum)
            ModDirectory.Card(r.id,info.title,"bufferclick",info.category,info.description,r.version,
                r.takeIf{ok},if(ok)null else "Needs player ${r.minimum}",r)
        }
        // The published catalogue is the publisher's description, even when a
        // reviewed file also has edition-specific in-game instructions.
        return (cards+extra).sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER){it.title})
    }

    /** Only the two issued revisions have special directions for a runtime/2 game.
     * Never grant an install, change the library, or relabel a community listing here. */
    fun gameDirections(card:ModDirectory.Card,player:String):String? {
        val family=card.family ?: return null
        if(ManagerOffer.editionCode(player)<26022 || family.listing!=null || (family.version!="1.0" && !(family.id==BETTER && family.version=="1.1" && ManagerOffer.editionCode(player)>=26023)) ||
            card.version!=family.version || card.key!=family.id)return null
        return when(family.id to family.bundle){
            "buffer.better-controls" to "bb038577-0a46-4b75-baa8-6a6459fca4dd" -> if(ManagerOffer.editionCode(player)>=26023) "Drag controls on the full game viewport. Tap one for size and opacity. Save keeps your layout; Reset controls asks before restoring defaults." else "Move the six gameplay controls and adjust scale and opacity. In the updated game, open Pause → Controls Positioning, drag a face, then Test or Save. Apply to all copies appearance only. Saving a layout does not need another game update."
            "buffer.custom-music" to "5ad68a54-02c9-4141-ad86-cec58771c4dd" -> "Choose separate files for title, gameplay and chase. Compare Selected with Original without installing anything. One game Update applies the pending songs together. Spider encounters can use the chase selection too."
            else -> null
        }
    }
}
