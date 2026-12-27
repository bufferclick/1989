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
        return (site+extra).sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER){it.title})
    }
}
