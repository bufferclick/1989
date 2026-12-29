package app.buffer.n1989.studio

import app.buffer.n1989.ManagerOffer

/** Display copy is local. Only the issued, compatible batch authorizes a file;
 * there are no built-in archives, draft URLs or automatic first installs. */
internal object EditionMods {
    private data class Info(val family:String,val title:String,val category:String,val description:String)
    private val known=mapOf(
        "buffer.custom-music" to Info("5ad68a54-02c9-4141-ad86-cec58771c4dd", "Custom Music", "Gameplay",
            "Choose separate song files for the title, ordinary gameplay and chase in Mod Menu. Optionally include spider encounters. Sign again to apply your tracks."),
        "buffer.unlock-all" to Info("8875e11d-5a4b-4656-aa0a-7b8d7c1f12e4", "Unlock All", "Gameplay",
            "Unlock missing inventory colours and local coin-shop items in this signed game. Open Mod Menu → Unlock All. Your coins and equipped colours stay unchanged.")
    )
    fun join(site:List<ModDirectory.Card>, issued:List<ModUpdates.Release>, player:String):List<ModDirectory.Card> {
        val extra=issued.mapNotNull { r->
            val info=known[r.id] ?: return@mapNotNull null
            if(r.bundle!=info.family || r.listing!=null || ManagerOffer.editionCode(r.minimum)<26020 ||
                site.any{it.key==r.id || it.family?.bundle==r.bundle})return@mapNotNull null
            val ok=ManagerOffer.editionCode(player)>=ManagerOffer.editionCode(r.minimum)
            ModDirectory.Card(r.id,info.title,"bufferclick",info.category,info.description,r.version,
                r.takeIf{ok},if(ok)null else "Needs player ${r.minimum}",r)
        }
        val cards=site+extra
        // The public catalogue also serves older players. Its 26.18 build-preset
        // directions must not tell an installed runtime/2 user to sign a live save.
        // Presentation only, for the two reviewed families/revisions. Never change
        // a release, a missing-file decision or a community author's description.
        val current=if(ManagerOffer.editionCode(player)<26022)cards else cards.map { card ->
            val family=card.family
            if(family==null || family.listing!=null || family.version!="1.0" || card.version!=family.version || card.key!=family.id)card
            else when(family.id to family.bundle){
                "buffer.better-controls" to "bb038577-0a46-4b75-baa8-6a6459fca4dd" -> card.copy(description="Move the six gameplay controls and adjust scale and opacity. In the updated game, open Pause → Controls Positioning, drag a face, then Test or Save. Apply to all copies appearance only. Saving a layout does not need another game update.")
                "buffer.custom-music" to "5ad68a54-02c9-4141-ad86-cec58771c4dd" -> card.copy(description="Choose separate files for title, gameplay and chase. Compare Selected with Original without installing anything. One game Update applies the pending songs together. Spider encounters can use the chase selection too.")
                else -> card
            }
        }
        return current.sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER){it.title})
    }
}
